import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError


class DriverTest(unittest.TestCase):
    def execute(self, fault=None):
        spec = importlib.util.spec_from_file_location('skip_driver', Path(__file__).with_name('batch_driver.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        root = Path(tempfile.mkdtemp(prefix='qwen_SYNTHETIC_driver_'))
        inputs, outputs, audit = root / 'inputs', root / 'outputs', root / 'audit'
        for p in [inputs, outputs / 'selections', audit / 'F_32B']:
            p.mkdir(parents=True)
        media = root / 'synthetic_clip'
        media.write_bytes(b'SYNTHETIC test-only; never a formal clip')
        work = [{'request': {'report_id': f'rid{i}', 'call_id': f'call{i}',
                            'system': 'synthetic', 'user': 'synthetic',
                            'field_ids': ['step_correct', 'step_error_types']},
                 'media': {'path': str(media), 'sha256': hashlib.sha256(media.read_bytes()).hexdigest()}}
                for i in range(951)]
        files = {'workload.json': work, 'pilot_ids.json': [f'rid{i}' for i in range(10)],
                 '32B_cpu_counts.json': [{'call_id': f'call{i}', 'input_tokens': 42} for i in range(951)],
                 'reuse_audit.json': {'passed': True, 'report_ids': []}}
        for name, value in files.items():
            (inputs / name).write_text(json.dumps(value))
        launch = {'argv': ['synthetic-model-server', '--port', '8023']}
        (audit / 'F_32B/launch.json').write_text(json.dumps(launch))
        (outputs / 'reference_launch.json').write_text(json.dumps(launch))
        (outputs / 'selections/attempt_0001.json').write_text(json.dumps({'batches': {'attempt_0001': ['rid10', 'rid11', 'rid12']}}))
        count = 0
        log = None

        def popen(argv, **kw):
            nonlocal log
            log = kw['stdout']
            return SimpleNamespace(pid=99999999, poll=lambda: None, wait=lambda **kw: 0)

        def urlopen(request, **kw):
            nonlocal count
            if isinstance(request, str):
                return io.BytesIO(json.dumps({'data': [{'id': 'qwen3-vl-32b'}]}).encode())
            count += 1
            if count == 2 and fault:
                log.write(b'allocator OOM while allocating\n')
                log.flush()
                if fault == 'http_oom':
                    raise HTTPError('synthetic', 500, 'OOM', None, io.BytesIO(b'synthetic OOM'))
            data = {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({'step_correct': True, 'step_error_types': []})}}],
                    'usage': {'prompt_tokens': 43 if count == 2 and fault == 'tokens_and_oom' else 42, 'completion_tokens': 18}}
            return io.BytesIO(json.dumps(data).encode())

        def check_output(argv, **kw):
            return '0,0,0\n1,0,0\n2,0,0\n3,0,0\n' if '--query-gpu=index,utilization.gpu,memory.used' in argv else ''

        with patch.object(module, 'ROOT', inputs), patch.object(module, 'RUNROOT', outputs), patch.object(module, 'AUD', audit), patch.object(module.sys, 'argv', ['driver', '32B', 'full', 'attempt_0001']), patch.object(module.subprocess, 'check_output', side_effect=check_output), patch.object(module.subprocess, 'Popen', side_effect=popen), patch.object(module.urllib.request, 'urlopen', side_effect=urlopen), patch.object(module.os, 'killpg'), patch.object(module.time, 'sleep'), patch('builtins.print'):
            if fault:
                with self.assertRaises((RuntimeError, HTTPError)):
                    module.main('32B', 'full')
            else:
                module.main('32B', 'full')
        return json.loads((outputs / 'attempt_0001/summary.json').read_text()), count

    def test_oom_response_is_preserved_but_not_adopted(self):
        summary, calls = self.execute('oom')
        self.assertEqual(calls, 2)
        self.assertEqual(summary['clean_report_ids'], ['rid10'])
        self.assertEqual(summary['failed_report_id'], 'rid11')
        self.assertEqual(summary['failure_kind'], 'oom')

    def test_token_mismatch_overrides_skip_policy_even_with_oom(self):
        summary, _ = self.execute('tokens_and_oom')
        self.assertEqual(summary['failure_kind'], 'token_mismatch')

    def test_http_oom_is_attributed_without_losing_prior_success(self):
        summary, _ = self.execute('http_oom')
        self.assertEqual(summary['failure_kind'], 'oom')
        self.assertEqual(summary['clean_report_ids'], ['rid10'])
        self.assertEqual(summary['failed_report_id'], 'rid11')

    def test_successful_run_adopts_exact_requested_ids(self):
        summary, calls = self.execute()
        self.assertEqual(calls, 3)
        self.assertEqual(summary['status'], 'completed')
        self.assertEqual(summary['clean_report_ids'], ['rid10', 'rid11', 'rid12'])


if __name__ == '__main__':
    unittest.main()
