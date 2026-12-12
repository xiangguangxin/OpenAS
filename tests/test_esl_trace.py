"""Contract for the read-only, single-clock ESL event comparator."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = (Path(__file__).resolve().parents[1] / 'plugins/openas/skills'
          / 'esl/esl-rtl-correlation/scripts/compare_trace.py')
HEADER = 'cycle,txn,event,value\n'


class TraceTests(unittest.TestCase):
    def compare(self, rtl, model, code):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ('rtl.csv', 'model.csv')]
            for path, data in zip(paths, (rtl, model)):
                path.write_text(data, encoding='utf-8')
            run = subprocess.run([sys.executable, str(SCRIPT), *map(str, paths)],
                                 capture_output=True, text=True, timeout=10)
            self.assertEqual(run.returncode, code, run.stderr)
            self.assertEqual([p.read_text(encoding='utf-8') for p in paths], [rtl, model])
            return run

    def test_packaged_arbitration_example(self):
        examples = SCRIPT.parents[1] / 'examples'
        run = self.compare((examples / 'rtl.csv').read_text(encoding='utf-8'),
                           (examples / 'model.csv').read_text(encoding='utf-8'), 1)
        report = json.loads(run.stdout)
        self.assertEqual(report['matched'], 4)
        self.assertEqual(report['cycle_mismatches'], 2)
        first = report['first_difference']
        self.assertEqual((first['txn'], first['event'], first['delta_cycles']), ('B.0', 'grant', 1))

    def test_order_independent_same_cycle(self):
        rows = ['0,A,req,0x10\n', '0,B,req,0x20\n', '9,A,rsp,0\n']
        report = json.loads(self.compare(HEADER + ''.join(rows),
                                         HEADER + ''.join(reversed(rows)), 0).stdout)
        self.assertEqual(report['matched'], 3)
        self.assertIsNone(report['first_difference'])

    def test_first_difference_is_earliest_on_either_side(self):
        rtl = HEADER + '4,A,req,1\n7,A,rsp,0\n8,B,req,2\n'
        model = HEADER + '4,A,req,1\n2,C,req,1\n9,A,rsp,1\n'
        report = json.loads(self.compare(rtl, model, 1).stdout)
        self.assertEqual(report['first_difference']['txn'], 'C')
        self.assertEqual(report['matched'], 1)
        self.assertEqual(report['missing'], 1)
        self.assertEqual(report['extra'], 1)
        self.assertEqual(report['cycle_mismatches'], 1)
        self.assertEqual(report['value_mismatches'], 1)

    def test_early_late_and_value_only(self):
        for cycle in (3, 5, 8):
            with self.subTest(cycle=cycle):
                run = self.compare(HEADER + '5,A,rsp,0\n', HEADER + f'{cycle},A,rsp,1\n', 1)
                diff = json.loads(run.stdout)['first_difference']
                self.assertEqual(diff['delta_cycles'], cycle - 5)
                self.assertEqual(diff['rtl']['value'], '0')
                self.assertEqual(diff['model']['value'], '1')

    def test_reject_ambiguous_or_empty_evidence(self):
        valid = HEADER + '1,A,req,0\n'
        for bad in ('', HEADER, 'wrong\n1\n', valid + '2,A,req,0\n',
                    HEADER + '-1,A,req,0\n', HEADER + '3,,req,1\n',
                    HEADER + '0,A,req\n', HEADER + '1,A,req,0,extra\n',
                    HEADER + '1,A,req,"bad\n'):
            with self.subTest(bad=bad):
                self.assertTrue(self.compare(valid, bad, 2).stderr)
