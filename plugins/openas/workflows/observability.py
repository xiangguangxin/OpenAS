"""Observed activity, deliberately incomplete audit coverage, and local HTML.

This is telemetry, not an authorization boundary or recovery authority. Never
copy command text, tool arguments/results, model messages or reasoning here.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from html import escape
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading


def atomic(path, text):
    fd, name = tempfile.mkstemp(prefix='.activity-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(text)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def identifier(value):
    # Metadata only; arbitrary values are never interpolated into reports.
    return value if isinstance(value, str) and re.fullmatch(r'[\w./:-]{1,160}', value) else '[withheld]'


def path_metadata(value):
    return value if (isinstance(value, str) and 0 < len(value) <= 1024
                     and not any(ord(c) < 32 or ord(c) == 127 for c in value)) else '[withheld]'


class Activity:
    def __init__(self, output, workspace):
        self.output, self.workspace = Path(output), Path(workspace)
        self.events = []
        self.data = {'version': 1, 'status': 'not_started', 'phase': None,
                     'operations': {}, 'invocations': {}, 'skills': [], 'plan': None,
                     'completed_stages': 0, 'reused_stages': 0, 'diagnostics': 0}
        path = self.output/'activity-events.jsonl'
        if path.is_symlink():
            raise ValueError('Activity journal must not be a symlink')
        if path.exists():
            # Preserve the exact terminator: universal-newline translation would
            # turn a truncated CRLF ending in bare CR into an apparently valid LF.
            for raw_line in path.read_bytes().splitlines(keepends=True):
                line = raw_line.decode('utf-8')
                event = json.loads(line)
                if (not line.endswith('\n') or not isinstance(event, dict)
                        or set(event) != {'version', 'seq', 'time', 'type', 'source', 'data'}
                        or event['version'] != 1 or type(event['seq']) is not int
                        or event['seq'] != len(self.events) + 1
                        or not isinstance(event['data'], dict)):
                    raise ValueError('Invalid activity journal; preserve it and use a new run directory')
                self.events.append(event)
                self.reduce(event)

    def record(self, kind, source='host', **data):
        event = {'version': 1, 'seq': len(self.events) + 1,
                 'time': datetime.now(timezone.utc).isoformat(),
                 'type': kind, 'source': source, 'data': data}
        with (self.output/'activity-events.jsonl').open('a', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        self.events.append(event)
        self.reduce(event)
        self.publish()

    def reduce(self, event):
        kind, data = event['type'], event['data']
        state = self.data
        state['updated_at'] = event['time']
        if kind in ('run.started', 'run.resumed'):
            state.update(status='running', phase=None, role=None, plan=None)
            for operation in state['operations'].values():
                if operation['status'] == 'in_progress':
                    operation['status'] = 'unknown_after_interruption'
        elif kind in ('run.completed', 'run.stopped'):
            state['status'] = 'completed' if kind == 'run.completed' else 'stopped'
            for operation in state['operations'].values():
                if operation['status'] == 'in_progress':
                    operation['status'] = 'unknown_after_interruption'
        elif kind == 'stage.started':
            state.update(phase=data['phase'], role=data.get('role'), plan=None)
        elif kind == 'stage.completed':
            state['completed_stages'] += 1
        elif kind == 'stage.reused':
            state['reused_stages'] += 1
        elif kind == 'invocation.started':
            state['invocations'][data['id']] = {**data, 'status': 'running', 'usage': []}
        elif kind == 'invocation.finished':
            state['invocations'][data['id']]['status'] = 'finished'
            for operation in state['operations'].values():
                if operation.get('invocation') == data['id'] and operation['status'] == 'in_progress':
                    operation['status'] = 'unknown_after_invocation'
        elif kind == 'skill.loaded':
            state['skills'].append(data)
        elif kind == 'operation':
            if data['category'] == 'host_check' and data['status'] == 'in_progress':
                state.update(phase=data['phase'], role='host')
            previous = state['operations'].get(data['id'], {})
            operation = {**previous, **data}
            operation.setdefault('first_observed_at', event['time'])
            if data['status'] != 'in_progress':
                operation['last_observed_at'] = event['time']
                if previous.get('status') == 'in_progress':
                    operation['observed_duration_ms'] = max(0, round(1000 * (
                        datetime.fromisoformat(event['time']) -
                        datetime.fromisoformat(previous['first_observed_at'])).total_seconds()))
            state['operations'][data['id']] = operation
        elif kind == 'usage.reported':
            rows = state['invocations'][data['invocation']]['usage']
            if not any(row['turn'] == data['turn'] for row in rows):
                rows.append(data)
        elif kind == 'plan.reported':
            state['plan'] = data
        elif kind == 'stream.unparsed':
            state['diagnostics'] += 1

    def host(self, kind, data):
        # Project only a small allowlist from the existing host event journal.
        if kind.startswith('run.') or kind.startswith('stage.'):
            self.record(kind, **{k: identifier(data[k]) for k in ('role', 'phase') if k in data})
        elif kind.startswith('check.'):
            key = f"check:{data['attempt']}:{data['check']}"
            status = ('in_progress' if kind.endswith('.started') else
                      'failed' if kind.endswith('.failed') or data.get('exit_code', 0) != 0 else 'completed')
            self.record('operation', id=key, category='host_check', status=status,
                        phase='checks/'+identifier(data['label']), check=data['check'],
                        exit_code=data.get('exit_code'))

    def summary(self):
        state = self.data
        invocations = list(state['invocations'].values())
        rows = [row for item in invocations for row in item['usage']]
        fields = ('input_tokens', 'cached_input_tokens', 'output_tokens',
                  'cache_write_input_tokens', 'reasoning_output_tokens')
        totals = {key: sum(row[key] for row in rows if row.get(key) is not None)
                  if any(row.get(key) is not None for row in rows) else None for key in fields}
        totals['total_tokens'] = (totals['input_tokens'] + totals['output_tokens']
                                  if totals['input_tokens'] is not None and totals['output_tokens'] is not None else None)
        covered = sum(bool(item['usage']) and item['status'] == 'finished' for item in invocations)
        operations = list(state['operations'].values())
        calls = {}
        for operation in operations:
            if operation['category'] == 'mcp_tool_call':
                key = (operation['server'], operation['tool'])
                row = calls.setdefault(key, {'server': key[0], 'tool': key[1], 'observed': 0,
                                             'completed': 0, 'failed': 0, 'unfinished': 0})
                row['observed'] += 1
                row[operation['status'] if operation['status'] in ('completed', 'failed') else 'unfinished'] += 1
        return {**state, 'operations': operations,
                'coverage': {'file_reads': 'not_observed', 'file_writes': 'client_patch_events_only',
                             'mcp_calls': 'client_events_only', 'skills': 'host_prompt_injection_only',
                             'sensitive_access': 'not_evaluated', 'policy_enforcement': 'not_implemented',
                             'external_processes_and_learning': 'not_observed'},
                'tokens': {**totals, 'coverage': 'partial' if rows else 'unavailable',
                           'invocations_with_usage': covered, 'invocations_observed': len(invocations),
                           'cost': None, 'cost_status': 'not_calculated'},
                'mcp_calls': list(calls.values()),
                'active_operations': [x for x in operations if x['status'] == 'in_progress'],
                'authority': 'Host and client telemetry only; not OS access auditing or a safety certificate.'}

    def publish(self):
        state = self.summary()
        atomic(self.output/'audit.json', json.dumps(state, ensure_ascii=False, indent=2))
        refresh = '<meta http-equiv="refresh" content="2">' if state['status'] == 'running' else ''
        def cell(value):
            return escape(str(value if value is not None else 'unknown'))
        rows = ''.join('<tr>'+''.join('<td>'+cell(x.get(key))+'</td>' for key in
                       ('category', 'server', 'tool', 'phase', 'status', 'paths', 'first_observed_at', 'last_observed_at'))+'</tr>'
                       for x in state['operations'][-100:])
        timeline = ''.join('<tr><td>'+cell(x['time'])+'</td><td>'+cell(x['source'])+'</td><td>'+cell(x['type'])+'</td></tr>'
                           for x in self.events[-60:])
        active = ', '.join((x.get('server', '') + '/' + x.get('tool', '')).strip('/') or x['category']
                           for x in state['active_operations']) or 'No active tool observed; waiting for the next event'
        current = ('Run finished / 运行已结束' if state['status'] in ('completed', 'stopped') else active)
        since = min((x['first_observed_at'] for x in state['active_operations']), default='')
        page = f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">{refresh}
<title>OpenAS activity and audit</title>
<style>body{{font:16px system-ui;max-width:1180px;margin:32px auto;padding:0 20px;color:#172033}}
table{{border-collapse:collapse;width:100%;display:block;overflow:auto}}td,th{{padding:10px;border:1px solid #d7dce5;text-align:left}}
.card{{background:#eef2ff;border-radius:10px;padding:18px;margin:16px 0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}</style>
<h1>Agent activity / 实时活动与审计</h1>
<div class="card"><strong>{cell(state['status'])} · {cell(state.get('role'))} · {cell(state['phase'])}</strong>
<p>Last observed action / 最近观测到的操作: {cell(current)}</p>
<p>Active operation elapsed / 当前操作持续: <span id="elapsed" data-since="{cell(since)}">unknown</span></p>
<p>Updated: {cell(state.get('updated_at'))}. Refreshes every 2 seconds while running.
No new event does not prove the process is still alive.</p></div>
<p>Completed stage executions: {state['completed_stages']}; reused: {state['reused_stages']}.
Counts are not an overall completion percentage. Model-reported plan counts: {cell(state['plan'])}.</p>
<h2>Tokens / 用量</h2><pre>{cell(json.dumps(state['tokens'], ensure_ascii=False, indent=2))}</pre>
<p>Input + output form the total; cached input and reasoning output are subsets, not additional tokens.
Usage covers reported completed turns only; live, failed or unsupported calls may be missing.</p>
<h2>Operations / 操作</h2><p>Latest 100 observed operations. Commands, arguments, results and reasoning are withheld.</p>
<table><tr><th>Category</th><th>MCP server</th><th>Tool</th><th>Phase</th><th>Status</th><th>Patch paths</th><th>First observed</th><th>Last observed</th></tr>{rows}</table>
<h2>MCP calls / 调用统计</h2><pre>{cell(json.dumps(state['mcp_calls'], ensure_ascii=False, indent=2))}</pre>
<h2>Loaded skills / 已注入技能</h2><pre>{cell(json.dumps(state['skills'], ensure_ascii=False, indent=2))}</pre>
<h2>Coverage / 采集范围</h2><pre>{cell(json.dumps(state['coverage'], ensure_ascii=False, indent=2))}</pre>
<p>Unobserved is not zero. Sensitive access is not evaluated; no safe-access conclusion is made.
File changes do not reveal reads. Raw process logs and prompts remain sensitive and are not redacted by this page.</p>
<h2>Timeline / 事件时间线</h2><table><tr><th>Time</th><th>Source</th><th>Event</th></tr>{timeline}</table>
<p>Unparsed stream records: {state['diagnostics']}. <a href="audit.json">Full audit JSON</a> ·
<a href="activity-events.jsonl">Activity journal</a> · <a href="report.html">Delivery receipt</a></p>
<p>{cell(state['authority'])}</p>
<script>const elapsed=document.getElementById('elapsed');
function tick(){{const since=Date.parse(elapsed.dataset.since);if(Number.isFinite(since))
elapsed.textContent=Math.max(0,Math.floor((Date.now()-since)/1000))+' s';}}
tick();setInterval(tick,1000);</script></html>'''
        atomic(self.output/'activity.html', page)

    @contextmanager
    def follow(self, stdout, invocation, phase, enabled):
        self.record('invocation.started', id=invocation, phase=phase, native_events=enabled)
        observer = CodexEvents(self, invocation, phase)
        stop, errors = threading.Event(), []
        def tail():
            stream = None
            pending = b''
            discarding = False
            try:
                while True:
                    if stream is None and stdout.exists():
                        if stdout.is_symlink() or not stdout.is_file():
                            raise ValueError('Expected a regular client stdout log')
                        stream = stdout.open('rb')
                    chunk = stream.read(65536) if stream else b''
                    if chunk:
                        for part in chunk.splitlines(keepends=True):
                            pending += part
                            if len(pending) > 1048576:
                                pending = b''
                                discarding = True
                            if part.endswith(b'\n'):
                                if discarding:
                                    observer.unparsed()
                                else:
                                    observer.feed(pending.decode('utf-8', errors='replace'))
                                pending, discarding = b'', False
                    elif stop.is_set():
                        if pending or discarding:
                            observer.unparsed()
                        break
                    else:
                        stop.wait(0.05)
            except BaseException as exc:
                errors.append(exc)
            finally:
                if stream:
                    stream.close()
        thread = threading.Thread(target=tail, daemon=True) if enabled else None
        if thread:
            thread.start()
        try:
            yield
        finally:
            stop.set()
            if thread:
                thread.join()
            self.record('invocation.finished', id=invocation)
            if errors:
                raise OSError('Activity collection failed; inspect the preserved run logs') from errors[0]


class CodexEvents:
    """Projection of documented codex exec --json items, never arbitrary text."""
    def __init__(self, activity, invocation, phase):
        self.activity, self.invocation, self.phase = activity, invocation, phase
        self.turn = 0
        self.seen = set()

    def unparsed(self):
        self.activity.record('stream.unparsed', source='client', invocation=self.invocation)

    def feed(self, line):
        try:
            event = json.loads(line)
        except ValueError:
            self.unparsed()
            return
        if not isinstance(event, dict) or not isinstance(event.get('type'), str):
            self.unparsed()
            return
        kind = event['type']
        if kind == 'turn.started':
            self.turn += 1
        elif kind == 'turn.completed':
            usage = event.get('usage')
            if (not isinstance(usage, dict) or any(type(usage.get(k)) is not int or usage[k] < 0
                                                  for k in ('input_tokens', 'output_tokens'))):
                self.unparsed()
                return
            values = {k: usage[k] if type(usage.get(k)) is int and usage[k] >= 0 else None for k in
                      ('input_tokens', 'output_tokens', 'cached_input_tokens',
                       'cache_write_input_tokens', 'reasoning_output_tokens')}
            self.activity.record('usage.reported', source='client', invocation=self.invocation,
                                 phase=self.phase, turn=self.turn, **values)
        elif kind in ('item.started', 'item.updated', 'item.completed'):
            item = event.get('item')
            if not isinstance(item, dict) or not isinstance(item.get('type'), str):
                self.unparsed()
                return
            category = item['type']
            if category == 'todo_list':
                items = item.get('items')
                if isinstance(items, list) and all(isinstance(x, dict) and type(x.get('completed')) is bool for x in items):
                    self.activity.record('plan.reported', source='model_reported', phase=self.phase,
                                         completed=sum(x['completed'] for x in items), total=len(items))
                return
            if category not in ('command_execution', 'mcp_tool_call', 'web_search', 'file_change'):
                # Reasoning and assistant messages are intentionally not collected.
                return
            if not isinstance(item.get('id'), str):
                self.unparsed()
                return
            status = item.get('status', 'completed' if kind == 'item.completed' else 'in_progress')
            if status not in ('in_progress', 'completed', 'failed'):
                self.unparsed()
                return
            data = {'id': self.invocation+':'+hashlib.sha256(item['id'].encode('utf-8')).hexdigest(), 'category': category,
                    'status': status, 'phase': self.phase, 'invocation': self.invocation}
            if category == 'mcp_tool_call':
                data.update(server=identifier(item.get('server')), tool=identifier(item.get('tool')))
            elif category == 'command_execution':
                code = item.get('exit_code')
                if type(code) is int:
                    data['exit_code'] = code
                    if code != 0:
                        data['status'] = 'failed'
            elif category == 'file_change':
                changes = item.get('changes', [])
                data['paths'] = [path_metadata(x.get('path')) for x in changes if isinstance(x, dict)] if isinstance(changes, list) else []
            signature = json.dumps(data, sort_keys=True)
            if signature not in self.seen:
                self.seen.add(signature)
                self.activity.record('operation', source='client', **data)
