"""Synthetic client events plus a real local process; no model or MCP calls."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('activity_harness', Path(__file__).parents[1]/'codex-team.py')
h = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(h)
m = h.ACTIVITY_MODULE


class ActivityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root/'run'
        self.output.mkdir()
        self.activity = m.Activity(self.output, self.root)
        self.activity.host('run.started', {})

    def observer(self, invocation='1'):
        self.activity.record('invocation.started', id=invocation, phase='implementation', native_events=True)
        return m.CodexEvents(self.activity, invocation, 'implementation')

    def send(self, observer, kind, **fields):
        observer.feed(json.dumps({'type': kind, **fields}))

    def audit(self):
        return json.loads((self.output/'audit.json').read_text())

    def test_mcp_lifecycle_deduplicates_and_never_copies_payload_or_reasoning(self):
        observer = self.observer()
        secret = 'DO_NOT_PUBLISH_TEST_SECRET'
        item = {'id': 'tool-1', 'type': 'mcp_tool_call', 'server': 'github', 'tool': 'get_file',
                'status': 'in_progress', 'arguments': {'token': secret},
                'result': {'content': secret}, 'error': {'message': secret}}
        self.send(observer, 'item.started', item=item)
        self.send(observer, 'item.updated', item=item)
        self.assertEqual(len(self.audit()['active_operations']), 1)
        self.send(observer, 'item.completed', item={**item, 'status': 'completed'})
        self.send(observer, 'item.completed', item={**item, 'status': 'completed'})
        for category in ('reasoning', 'agent_message'):
            self.send(observer, 'item.completed', item={'type': category, 'text': secret})
        data = self.audit()
        self.assertEqual(len(data['operations']), 1)
        self.assertFalse(data['active_operations'])
        self.assertEqual(data['mcp_calls'][0]['observed'], 1)
        self.assertEqual(data['mcp_calls'][0]['completed'], 1)
        for name in ('audit.json', 'activity.html', 'activity-events.jsonl'):
            self.assertNotIn(secret, (self.output/name).read_text())

    def test_usage_counts_completed_turns_and_cache_only_once_across_resume(self):
        observer = self.observer()
        usage = {'input_tokens': 100, 'cached_input_tokens': 60, 'output_tokens': 20}
        self.send(observer, 'turn.started')
        self.send(observer, 'turn.completed', usage=usage)
        self.send(observer, 'turn.completed', usage=usage)
        self.send(observer, 'turn.started')
        self.send(observer, 'turn.completed', usage={**usage, 'input_tokens': 10, 'cached_input_tokens': 0})
        self.activity.record('invocation.finished', id='1')
        restored = m.Activity(self.output, self.root)
        restored.host('run.resumed', {})
        data = self.audit()
        self.assertEqual(data['tokens']['total_tokens'], 150)
        self.assertEqual(data['tokens']['cached_input_tokens'], 60)
        self.assertIsNone(data['tokens']['reasoning_output_tokens'])
        self.assertEqual(data['tokens']['invocations_with_usage'], 1)
        self.assertEqual(data['tokens']['coverage'], 'partial')
        self.assertIsNone(data['tokens']['cost'])

    def test_unknown_usage_and_access_are_never_reported_as_zero_or_safe(self):
        observer = self.observer()
        for value in (None, {}, {'input_tokens': True, 'output_tokens': -1}):
            self.send(observer, 'turn.completed', usage=value)
        observer.feed('{broken')
        observer.feed('[]')
        self.assertIsNone(self.audit()['tokens']['total_tokens'])
        self.assertEqual(self.audit()['coverage']['file_reads'], 'not_observed')
        self.assertEqual(self.audit()['coverage']['sensitive_access'], 'not_evaluated')
        self.assertEqual(self.audit()['diagnostics'], 5)

    def test_no_new_event_does_not_complete_or_clear_running_operation(self):
        observer = self.observer()
        self.send(observer, 'item.started', item={'id': 'shell', 'type': 'command_execution',
                                                'command': 'SECRET_COMMAND', 'status': 'in_progress'})
        self.assertEqual(self.audit()['active_operations'][0]['status'], 'in_progress')
        self.activity.host('run.stopped', {'failure': 'SECRET_ERROR'})
        self.assertFalse(self.audit()['active_operations'])
        self.assertEqual(self.audit()['operations'][0]['status'], 'unknown_after_interruption')
        page = (self.output/'activity.html').read_text()
        self.assertNotIn('http-equiv="refresh"', page)
        self.assertNotIn('SECRET_', page)

    def test_unpaired_call_is_unknown_after_invocation_and_failed_exit_is_failed(self):
        observer = self.observer()
        self.send(observer, 'item.started', item={'id': 'pending', 'type': 'mcp_tool_call',
                                                'server': 'test', 'tool': 'read'})
        self.send(observer, 'item.completed', item={'id': 'shell', 'type': 'command_execution',
                                                  'status': 'completed', 'exit_code': 3})
        self.activity.record('invocation.finished', id='1')
        self.assertFalse(self.audit()['active_operations'])
        self.assertEqual(self.audit()['operations'][0]['status'], 'unknown_after_invocation')
        self.assertEqual(self.audit()['operations'][1]['status'], 'failed')

    def test_plan_is_model_reported_and_patch_does_not_imply_read(self):
        observer = self.observer()
        self.send(observer, 'item.updated', item={'type': 'todo_list', 'items': [
            {'text': 'SECRET_PLAN', 'completed': True}, {'text': 'next', 'completed': False}]})
        self.send(observer, 'item.completed', item={'id': 'patch', 'type': 'file_change',
                                                  'changes': [{'path': 'src/a.cpp', 'kind': 'update'}],
                                                  'status': 'completed'})
        self.assertEqual(self.audit()['plan']['completed'], 1)
        self.assertEqual(self.audit()['operations'][0]['paths'], ['src/a.cpp'])
        self.assertEqual(self.audit()['coverage']['file_reads'], 'not_observed')
        self.assertIn('model_reported', (self.output/'activity-events.jsonl').read_text())
        self.assertNotIn('SECRET_PLAN', (self.output/'audit.json').read_text())

    def test_corrupt_or_truncated_journal_is_preserved_and_rejected(self):
        path = self.output/'activity-events.jsonl'
        before = path.read_bytes()
        for bad in (before.rstrip(b'\n'), before+b'{bad}\n'):
            path.write_bytes(bad)
            with self.assertRaises(ValueError):
                m.Activity(self.output, self.root)
            self.assertEqual(path.read_bytes(), bad)

    def test_windows_paths_and_html_metadata_are_preserved_but_escaped(self):
        observer = self.observer()
        path = 'C:\\Work Files\\<script>alert(1)</script>.cpp'
        self.send(observer, 'item.completed', item={'id': 'patch', 'type': 'file_change',
                                                  'changes': [{'path': path}], 'status': 'completed'})
        self.assertEqual(self.audit()['operations'][0]['paths'], [path])
        page = (self.output/'activity.html').read_text()
        self.assertNotIn('<script>alert(1)</script>', page)
        self.assertIn('&lt;script&gt;', page)

    def test_crlf_journal_requires_complete_terminator_on_every_platform(self):
        path = self.output/'activity-events.jsonl'
        crlf = path.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        path.write_bytes(crlf)
        self.assertEqual(m.Activity(self.output, self.root).summary()['status'], 'running')
        for truncated in (crlf[:-1], crlf[:-2]):
            path.write_bytes(truncated)
            with self.assertRaises(ValueError):
                m.Activity(self.output, self.root)
            self.assertEqual(path.read_bytes(), truncated)

    def test_unsupported_backend_does_not_parse_or_invent_client_usage(self):
        stdout = self.root/'unsupported'
        with self.activity.follow(stdout, 'other', 'review', False):
            stdout.write_text(json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 10, 'output_tokens': 1}})+'\n')
        self.assertIsNone(self.audit()['tokens']['total_tokens'])
        self.assertFalse(self.audit()['invocations']['other']['native_events'])

    def test_unicode_path_separators_do_not_split_jsonl_records(self):
        observer = self.observer()
        path = 'src/unicode\u2028separator\u0085.cpp'
        self.send(observer, 'item.completed', item={'id': 'patch', 'type': 'file_change',
                                                  'changes': [{'path': path}], 'status': 'completed'})
        restored = m.Activity(self.output, self.root)
        self.assertEqual(restored.summary()['operations'][0]['paths'], [path])

    def test_interruption_drains_final_stream_and_preserves_incomplete_usage(self):
        stdout = self.root/'interrupted'
        with self.assertRaises(h.HarnessError):
            with self.activity.follow(stdout, 'interrupted', 'implementation', True):
                stdout.write_text(json.dumps({'type': 'item.started', 'item': {
                    'id': 'pending', 'type': 'command_execution'}})+'\n')
                raise h.HarnessError('fixture interruption', 'interrupted')
        self.activity.host('run.stopped', {})
        self.assertEqual(self.audit()['operations'][0]['status'], 'unknown_after_invocation')
        self.assertIsNone(self.audit()['tokens']['total_tokens'])

    def test_live_projection_is_visible_before_actual_child_process_finishes(self):
        stdout, stderr, release = self.root/'stdout', self.root/'stderr', self.root/'release'
        started = {'type': 'item.started', 'item': {'id': 'mcp', 'type': 'mcp_tool_call',
                   'server': 'fixture', 'tool': 'wait', 'status': 'in_progress'}}
        completed = {**started, 'type': 'item.completed', 'item': {**started['item'], 'status': 'completed'}}
        script = self.root/'client.py'
        script.write_text('import json,time\nfrom pathlib import Path\n'
                          f'print({json.dumps(started)!r}, flush=True)\n'
                          f'while not Path({str(release)!r}).exists(): time.sleep(.01)\n'
                          f'print({json.dumps(completed)!r}, flush=True)\n')
        failures = []
        def execute():
            try:
                with self.activity.follow(stdout, 'live', 'implementation', True):
                    h.execute([sys.executable, str(script)], self.root, 5, stdout, stderr)
            except BaseException as exc:
                failures.append(exc)
        worker = threading.Thread(target=execute)
        worker.start()
        try:
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline and not self.audit()['active_operations']:
                threading.Event().wait(.01)
            self.assertTrue(worker.is_alive())
            self.assertEqual(self.audit()['active_operations'][0]['tool'], 'wait')
        finally:
            release.touch()
            worker.join(timeout=6)
        self.assertFalse(worker.is_alive())
        self.assertFalse(failures, failures)
        self.assertEqual(self.audit()['mcp_calls'][0]['completed'], 1)

    def test_split_utf8_oversize_and_truncated_records_are_bounded(self):
        stdout = self.root/'stdout'
        with self.activity.follow(stdout, 'chunks', 'implementation', True):
            with stdout.open('wb') as stream:
                event = json.dumps({'type': 'item.started', 'item': {'id': '1', 'type': 'mcp_tool_call',
                                   'server': '测试', 'tool': 'read'}}, ensure_ascii=False).encode()+b'\n'
                split = event.index('测'.encode())+1
                stream.write(event[:split]); stream.flush()
                threading.Event().wait(.06)
                stream.write(event[split:])
                stream.write(b'x'*1100000+b'\n')
                stream.write(b'{unfinished')
        self.assertEqual(self.audit()['mcp_calls'][0]['server'], '测试')
        self.assertEqual(self.audit()['diagnostics'], 2)

    def test_runner_keeps_host_acceptance_and_projects_mock_client_events(self):
        workspace = self.root/'work'
        workspace.mkdir()
        (workspace/'a.txt').write_text('old')
        output = self.root/'integration'
        task = {'workflow': 'direct', 'requirement': 'Repair a.txt', 'scope': ['a.txt'],
                'acceptance': ['good'], 'checks': [[sys.executable, '-c',
                "from pathlib import Path; assert Path('a.txt').read_text() == 'good'"]]}
        execute = h.execute
        def client(argv, cwd, timeout, stdout, stderr, stdin=None):
            if '--output-schema' not in argv:
                return execute(argv, cwd, timeout, stdout, stderr, stdin)
            self.assertIn('--json', argv)
            role = 'verifier' if '--sandbox' in argv and argv[argv.index('--sandbox')+1] == 'read-only' else 'developer'
            if role == 'developer':
                (workspace/'a.txt').write_text('good')
            Path(argv[argv.index('-o')+1]).write_text(json.dumps({
                'verdict': 'pass' if role == 'verifier' else 'complete',
                'summary': 'fixture', 'findings': [], 'evidence': ['fixture only']}))
            stdout.write_text(json.dumps({'type': 'turn.completed', 'usage': {
                'input_tokens': 10, 'cached_input_tokens': 5, 'output_tokens': 2}})+'\n')
            stderr.write_text('')
            return 0
        runner = h.Runner(task, workspace, output, 'fixture', rounds=1)
        with patch.object(h, 'execute', side_effect=client):
            self.assertTrue(runner.run())
        audit = json.loads((output/'audit.json').read_text())
        self.assertEqual(audit['status'], 'completed')
        self.assertEqual(audit['tokens']['total_tokens'], 24)
        self.assertIn('activity.html', (output/'report.html').read_text())
        self.assertEqual(runner.state['final_checks'][0]['exit_code'], 0)


if __name__ == '__main__':
    unittest.main()
