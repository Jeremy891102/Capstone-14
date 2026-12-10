"""One idempotent guarded launch; reconnecting never restarts a GPU job."""
import ast
import hashlib
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'qwen_oracle_single_20261207'
SSH = ['ssh', '-i', '/Users/jeremy/.ssh/nyu_data_key', '-o', 'BatchMode=yes',
       '-o', 'ConnectTimeout=10', 'nyu-data@132.196.14.114', 'python3 -']


def remote_script():
    config = {'plan': json.loads((HERE / 'plan.json').read_text()),
              'retention': json.loads((HERE / 'retention_audit.json').read_text()),
              'files': {name: (HERE / name).read_text() for name in
                        ['policy.py', 'controller.py', 'batch_driver.py', 'reference_launch.json']},
              'hashes': {name: hashlib.sha256((OLD / name).read_bytes()).hexdigest() for name in
                         ['run_model.py', 'workload.json', '32B_cpu_counts.json', 'pilot_ids.json', 'reuse_audit.json']},
              'source_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=HERE, text=True).strip()}
    script = r'''from pathlib import Path
import json,subprocess,hashlib,fcntl,shutil,os,time
c=CONFIG;r=Path('/home/nyu-data/qwen32_skipretry_20261210');old=Path('/home/nyu-data/qwen_oracle_single_20261207');r.mkdir(exist_ok=True)
lock=(r/'launch.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX)
if (r/'job.json').exists():print(json.dumps({'state':'already_started',**json.loads((r/'job.json').read_text())}));raise SystemExit
assert not (r/'launch_started.json').exists(),'Uncertain launch; refuse duplicate'
free=shutil.disk_usage(r).free
if free<30000000000:print(json.dumps({'state':'disk_below30GB','free_bytes':free}));raise SystemExit
rows=[list(map(int,line.split(','))) for line in subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True).splitlines()];compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip()
if len(rows)!=4 or compute or any(u or m for _,u,m in rows):print(json.dumps({'state':'waiting_gpu','gpus':rows,'compute':compute}));raise SystemExit
for name,digest in c['hashes'].items():assert hashlib.sha256((old/name).read_bytes()).hexdigest()==digest,name
for record in c['retention']['retained']:
 for name,digest in record['sha256'].items():assert hashlib.sha256((Path(record['remote_dir'])/name).read_bytes()).hexdigest()==digest,(record['report_id'],name)
kept={x['report_id'] for x in c['retention']['retained']};todo=c['plan']['unrun_ids']+c['plan']['known_oom_ids'];ids={x['request']['report_id'] for x in json.loads((old/'workload.json').read_text())}
assert len(kept)==650 and len(todo)==len(set(todo))==301 and not kept&set(todo) and kept|set(todo)==ids
assert not os.environ.get('PYTORCH_ALLOC_CONF') and not os.environ.get('PYTORCH_CUDA_ALLOC_CONF'),'Unexpected allocator override'
files=dict(c['files'],**{'plan.json':json.dumps(c['plan'],indent=2)+'\n','retention_audit.json':json.dumps(c['retention'],indent=2)+'\n'})
for name,data in files.items():
 p=r/name
 if p.exists():assert p.read_text()==data,'Existing control differs'
 else:
  with p.open('x') as f:f.write(data)
audit={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'source_revision':c['source_revision'],'source_hashes':c['hashes'],'control_hashes':{n:hashlib.sha256(v.encode()).hexdigest() for n,v in files.items()},'retained_count':650,'remaining_count':301,'unrun_count':298,'known_oom_count':3,'retained_evidence_verified':2600,'free_bytes':free,'gpus_before':rows,'inference_flags_changed':False,'oom_policy':'quarantine one call; continue suffix cold; final singleton retry once'}
for name in ['launch_audit.json','launch_started.json']:
 with (r/name).open('x') as f:json.dump(audit,f,indent=2)
log=(r/'supervisor.log').open('xb');p=subprocess.Popen(['/home/nyu-data/envs/vllm-cc4d/bin/python',str(r/'controller.py')],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
job={'pid':p.pid,'output':str(r),'started_utc':audit['utc'],'retained':650,'unrun':298,'known_oom':3}
with (r/'job.json').open('x') as f:json.dump(job,f,indent=2)
print(json.dumps({'state':'started',**job}))
'''.replace('CONFIG', repr(config))
    ast.parse(script)
    return script


def emit(event, **kw):
    row = dict(event=event, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **kw)
    with (HERE / 'launch_events.jsonl').open('a') as f:
        f.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def main():
    script = remote_script()
    last = None
    for check in range(320):
        try:
            p = subprocess.run(SSH, input=script, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            emit('connection_timeout_launch_state_uncertain')
            time.sleep(45)
            continue
        if p.returncode == 255 and not any(s in p.stderr for s in ['Permission denied', 'HOST IDENTIFICATION']):
            if p.stderr != last:
                emit('waiting_connection', error=p.stderr)
                last = p.stderr
            time.sleep(45)
            continue
        if p.returncode:
            raise RuntimeError(p.stderr)
        state = json.loads(p.stdout)
        emit(state['state'], details=state)
        if state['state'] in ['started', 'already_started']:
            with (HERE / 'job.json').open('x') as f:
                json.dump(state, f, indent=2)
            return
        if state['state'] != 'waiting_gpu':
            raise RuntimeError(json.dumps(state))
        time.sleep(45)
    raise RuntimeError('Connection checks exhausted; no duplicate GPU launch attempted')


if __name__ == '__main__':
    try:
        main()
    except BaseException as e:
        with (HERE / 'launch_stopped.json').open('x') as f:
            json.dump({'error': repr(e)}, f)
        emit('stopped_before_launch', error=repr(e))
        raise
