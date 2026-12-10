"""Observe one authorized controller, collect evidence, analyze complete951, commit/push."""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BRANCH = 'codex/qwen-oracle-single-20261207'
SSH = ['ssh', '-i', '/Users/jeremy/.ssh/nyu_data_key', '-o', 'BatchMode=yes',
       '-o', 'ConnectTimeout=10', 'nyu-data@132.196.14.114', 'python3 -']


def emit(event, **kw):
    row = dict(event=event, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **kw)
    with (HERE / 'finish_events.jsonl').open('a') as f:
        f.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def run(argv, **kw):
    return subprocess.run(argv, check=True, **kw)


def main():
    for check in range(700):
        if (HERE / 'job.json').exists():
            break
        if (HERE / 'launch_stopped.json').exists():
            raise RuntimeError((HERE / 'launch_stopped.json').read_text())
        time.sleep(30)
    else:
        raise RuntimeError('No launch receipt; inference not restarted')
    job = json.loads((HERE / 'job.json').read_text())
    emit('monitoring_authorized_controller', pid=job['pid'])
    script = "from pathlib import Path;import json;r=Path('/home/nyu-data/qwen32_skipretry_20261210');p=Path('/proc/PID/cmdline');alive=p.exists() and b'qwen32_skipretry_20261210/controller.py' in p.read_bytes();print(json.dumps({'alive':alive,'summary':json.loads((r/'summary.json').read_text()) if (r/'summary.json').exists() else None}))".replace('PID', str(int(job['pid'])))
    missing = 0
    last = None
    for check in range(3840):
        try:
            p = run(SSH, input=script, capture_output=True, text=True, timeout=30)
            state = json.loads(p.stdout)
        except (subprocess.SubprocessError, ValueError) as e:
            error = getattr(e, 'stderr', None) or str(e)
            if error != last:
                emit('waiting_connection', error=error)
                last = error
            time.sleep(45)
            continue
        if state['summary'] is not None:
            break
        missing = 0 if state['alive'] else missing + 1
        if missing >= 3:
            raise RuntimeError('Controller absent3 checks without summary; no GPU restart')
        time.sleep(45)
    else:
        raise RuntimeError('Monitor checks exhausted; no GPU restart')
    summary = state['summary']
    emit('terminal', status=summary['status'], clean_total=summary['clean_total'])
    run([sys.executable, str(HERE / 'collect_assemble.py')])
    if summary['status'] == 'completed':
        run([sys.executable, str(HERE / 'analyze.py')])
        analysis = json.loads((HERE / 'results/analysis.json').read_text())
        assert analysis['Q1_n'] == 951 and analysis['Q2_n'] == 950
        assert len(json.loads((HERE / 'results/raw_index.json').read_text())) == 1902
        old = json.loads((HERE.parent / 'qwen122_oracle_formal_20261207/results/analysis.json').read_text())
        current = {(r['condition'], r['metric']): r for r in analysis['metrics']}
        for r in old['metrics']:
            if r['condition'] in ['122B_oracle', '122B_k8', '122B_kall', 'Argon_oracle'] and r['metric'] in ['balanced_accuracy_all951', 'balanced_accuracy_no_order753', 'says_correct', 'Q2_exact_match']:
                for field in ['value_percent', 'ci_low', 'ci_high']:
                    assert abs(current[r['condition'], r['metric']][field] - r[field]) < 1e-10
    for name in ['transfer_manifest.json', 'assembly_manifest.json']:
        if not (HERE / name).exists():
            continue
        for r in json.loads((HERE / name).read_text()):
            assert hashlib.sha256((HERE / r.get('path', r.get('target'))).read_bytes()).hexdigest() == r['sha256']
    with (HERE / 'progress.md').open('a') as f:
        f.write('\n'+time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())+': Controller terminal '+summary['status']+'; clean'+str(summary['clean_total'])+'/951; evidence SHA verified. All original results preserved.\n')
    execution = json.loads((HERE / 'execution.json').read_text())
    execution.update(state=summary['status'], clean_total=summary['clean_total'],
                     unresolved=summary['unresolved'], terminal_summary_path='controller/summary.json')
    (HERE / 'execution.json').write_text(json.dumps(execution, indent=2)+'\n')
    assert run(['git', 'branch', '--show-current'], cwd=REPO, capture_output=True, text=True).stdout.strip() == BRANCH
    run(['git', 'add', '--', 'experiments/qwen_oracle_skipretry_20261210',
         ':!experiments/qwen_oracle_skipretry_20261210/*.tar.gz', ':!**/__pycache__/**'], cwd=REPO)
    run(['git', 'diff', '--cached', '--check', '--', '.', ':!**/*.log'], cwd=REPO)
    run(['git', 'commit', '-m', 'results: deliver32B skip-and-retry oracle evidence'], cwd=REPO)
    commit = run(['git', 'rev-parse', 'HEAD'], cwd=REPO, capture_output=True, text=True).stdout.strip()
    run(['git', 'push', 'origin', BRANCH], cwd=REPO)
    assert run(['git', 'ls-remote', 'origin', 'refs/heads/'+BRANCH], cwd=REPO, capture_output=True, text=True).stdout.split()[0] == commit
    with (HERE / 'finish_status.json').open('x') as f:
        json.dump({'status': summary['status'], 'commit': commit, 'remote_head_verified': True,
                   'clean_total': summary['clean_total'], 'unresolved': summary['unresolved']}, f, indent=2)
    emit('delivered', commit=commit, clean_total=summary['clean_total'])


if __name__ == '__main__':
    try:
        main()
    except BaseException as e:
        with (HERE / 'finish_status.json').open('x') as f:
            json.dump({'status': 'stopped_in_delivery', 'error': repr(e)}, f)
        emit('delivery_stopped', error=repr(e))
        raise
