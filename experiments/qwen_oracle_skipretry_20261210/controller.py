"""Finish unrun work first, then retry each quarantined call once, cold."""
import os
os.environ.update(PYTHONDONTWRITEBYTECODE='1', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
import fcntl
import json
import shutil
import subprocess
import time
from pathlib import Path
from policy import split_attempt

ROOT = Path('/home/nyu-data/qwen32_skipretry_20261210')
PY = '/home/nyu-data/envs/vllm-cc4d/bin/python'


def save(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2)


def emit(event, **kw):
    row = dict(event=event, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **kw)
    with (ROOT / 'controller_events.jsonl').open('a') as f:
        f.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def gpu_state():
    rows = [list(map(int, line.split(','))) for line in subprocess.check_output([
        'nvidia-smi', '--query-gpu=index,utilization.gpu,memory.used',
        '--format=csv,noheader,nounits'], text=True).splitlines()]
    compute = subprocess.check_output(['nvidia-smi', '--query-compute-apps=pid',
                                      '--format=csv,noheader,nounits'], text=True).strip()
    return len(rows) == 4 and not compute and all(u == m == 0 for _, u, m in rows), rows, compute


def main():
    lock = (ROOT / 'controller.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    assert not (ROOT / 'summary.json').exists()
    plan = json.loads((ROOT / 'plan.json').read_text())
    tokens = plan['input_tokens']
    pending = list(plan['unrun_ids'])
    retry = set(plan['known_oom_ids'])
    adopted = {}
    attempts = []
    skipped = []
    unresolved = []
    active = None
    summary = {}
    (ROOT / 'selections').mkdir()

    def run_attempt(ids, stage):
        nonlocal active
        active = f'attempt_{len(attempts) + 1:04d}'
        name = active
        confirm = 0
        for check in range(720):
            if shutil.disk_usage(ROOT).free < 30_000_000_000:
                raise RuntimeError('disk below30GB')
            idle, rows, compute = gpu_state()
            confirm = confirm + 1 if idle else 0
            if confirm == 2:
                break
            if check == 0 or check % 60 == 0:
                emit('waiting_clean_gpu', attempt=name, gpus=rows, compute=compute)
            time.sleep(5)
        else:
            raise RuntimeError('GPU not fully released within1hour; other processes untouched')
        save(ROOT / 'selections' / (name + '.json'), {'batches': {name: ids}, 'stage': stage})
        emit('attempt_started', attempt=name, stage=stage, report_ids=ids, gpus_before=rows)
        result = subprocess.run([PY, str(ROOT / 'batch_driver.py'), '32B', 'full', name])
        path = ROOT / name / 'summary.json'
        if not path.exists():
            raise RuntimeError('Driver exited without summary; refuse untracked continuation')
        s = json.loads(path.read_text())
        clean = s['clean_report_ids']
        assert clean == ids[:len(clean)] and not set(clean) & set(adopted)
        for rid in clean:
            folder = ROOT / name / 'responses' / rid
            d = json.loads((folder / 'result.json').read_text())
            assert d['usage']['prompt_tokens'] == d['expected_input_tokens']
            adopted[rid] = {'attempt': name, 'stage': stage}
        attempts.append({'name': name, 'stage': stage, 'report_ids': ids,
                         'clean_ids': clean, 'summary': s, 'exit_code': result.returncode})
        save(ROOT / ('ledger_' + name + '.json'), {'adopted': adopted, 'attempts': attempts,
                                                  'skipped': skipped, 'unresolved': unresolved})
        clean, failed, suffix = split_attempt(ids, s)
        assert (result.returncode == 0) == (s['status'] == 'completed')
        if failed:
            skipped.append({'report_id': failed, 'attempt': name, 'stage': stage,
                            'failure_kind': s['failure_kind']})
            emit('call_quarantined', report_id=failed, attempt=name, stage=stage,
                 reason=s['failure_kind'], new_clean=len(adopted))
        else:
            emit('attempt_completed', attempt=name, stage=stage, new_clean=len(adopted))
        return failed, suffix

    try:
        while pending:
            # Large clips get fresh servers; only scheduling changes, no input changes.
            ids = pending[:1] if tokens[pending[0]] > 97485 else [
                rid for rid in pending[:50] if tokens[rid] <= 97485]
            failed, suffix = run_attempt(ids, 'first_pass')
            pending = suffix + pending[len(ids):]
            if failed:
                retry.add(failed)
        emit('first_pass_finished', new_clean=len(adopted), retry_ids=sorted(retry))
        for rid in sorted(retry, key=lambda rid: (tokens[rid], rid)):
            failed, suffix = run_attempt([rid], 'isolated_retry')
            assert not suffix
            if failed:
                unresolved.append(failed)
        assert set(adopted) | set(unresolved) == set(plan['unrun_ids']) | set(plan['known_oom_ids'])
        assert not set(adopted) & set(unresolved)
        summary = {'status': 'completed' if not unresolved else 'completed_with_unresolved',
                   'new_clean': len(adopted), 'clean_total': 650 + len(adopted),
                   'retained_clean': 650, 'unresolved': unresolved,
                   'all_unrun_attempted': True, 'isolated_retry_pass_finished': True}
    except BaseException as e:
        summary = {'status': 'stopped', 'error': repr(e), 'active_attempt': active,
                   'new_clean': len(adopted), 'clean_total': 650 + len(adopted),
                   'pending_first_pass': pending, 'queued_retry': sorted(retry),
                   'unresolved': unresolved, 'isolated_retry_pass_finished': False}
        emit('stopped', **summary)
    finally:
        # Wait for our server teardown; never kill unrelated jobs.
        for check in range(13):
            idle, rows, compute = gpu_state()
            if idle:
                break
            time.sleep(5)
        summary.update(all_gpu_idle_after=idle, gpus_after=rows, compute_after=compute,
                       adopted=adopted, attempts=attempts, skipped=skipped,
                       inference_flags_changed=False)
        save(ROOT / 'summary.json', summary)
        emit('finished', status=summary['status'], clean_total=summary['clean_total'],
             unresolved=summary['unresolved'], all_gpu_idle_after=idle)
        lock.close()


if __name__ == '__main__':
    main()
