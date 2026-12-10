import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


class ControllerTest(unittest.TestCase):
    def execute(self, fatal=False):
        spec = importlib.util.spec_from_file_location('skip_controller', Path(__file__).with_name('controller.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        root = Path(tempfile.mkdtemp(prefix='qwen_SYNTHETIC_controller_'))
        plan = {'unrun_ids': ['a', 'b', 'c', 'd'], 'known_oom_ids': ['x'],
                'input_tokens': {'a': 10, 'b': 20, 'c': 30, 'd': 100000, 'x': 25}}
        (root / 'plan.json').write_text(json.dumps(plan))
        observed = []

        def driver(argv):
            name = argv[-1]
            selection = json.loads((root / 'selections' / (name + '.json')).read_text())
            ids = selection['batches'][name]
            observed.append((selection['stage'], ids))
            out = root / name
            out.mkdir()
            if len(observed) == 1:
                s = {'status': 'stopped', 'failure_kind': 'token_mismatch' if fatal else 'oom',
                     'clean_report_ids': ['a'], 'failed_report_id': 'b'}
            elif ids == ['x']:
                s = {'status': 'stopped', 'failure_kind': 'oom',
                     'clean_report_ids': [], 'failed_report_id': 'x'}
            else:
                s = {'status': 'completed', 'clean_report_ids': ids}
            for rid in s['clean_report_ids']:
                folder = out / 'responses' / rid
                folder.mkdir(parents=True)
                (folder / 'result.json').write_text(json.dumps({'usage': {'prompt_tokens': 7},
                                                                'expected_input_tokens': 7}))
            (out / 'summary.json').write_text(json.dumps(s))
            return SimpleNamespace(returncode=int(s['status'] != 'completed'))

        with patch.object(module, 'ROOT', root), patch.object(module, 'gpu_state', return_value=(True, [[i, 0, 0] for i in range(4)], '')), patch.object(module.time, 'sleep'), patch.object(module.subprocess, 'run', side_effect=driver), patch.object(module, 'emit'):
            module.main()
        return json.loads((root / 'summary.json').read_text()), observed

    def test_continues_suffix_and_defers_only_failed_call_to_one_retry(self):
        summary, observed = self.execute()
        self.assertEqual(observed, [('first_pass', ['a', 'b', 'c']), ('first_pass', ['c']),
                                    ('first_pass', ['d']), ('isolated_retry', ['b']),
                                    ('isolated_retry', ['x'])])
        self.assertEqual(set(summary['adopted']), {'a', 'b', 'c', 'd'})
        self.assertEqual(summary['unresolved'], ['x'])
        self.assertEqual(summary['status'], 'completed_with_unresolved')

    def test_token_mismatch_stops_before_remaining_work_and_retries(self):
        summary, observed = self.execute(fatal=True)
        self.assertEqual(len(observed), 1)
        self.assertEqual(summary['status'], 'stopped')
        self.assertEqual(set(summary['adopted']), {'a'})
        self.assertFalse(summary['isolated_retry_pass_finished'])


if __name__ == '__main__':
    unittest.main()
