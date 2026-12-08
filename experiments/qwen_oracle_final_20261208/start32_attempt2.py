"""Launch the authorized857-step continuation once, after connection and guards pass."""
import json,subprocess,time,hashlib,sys,ast
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'qwen_oracle_single_20261207'
config={'driver':(HERE/'run_32b_resume.py').read_text(),'retention':json.loads((HERE/'retention_audit.json').read_text()),'source_hashes':{n:hashlib.sha256((OLD/n).read_bytes()).hexdigest() for n in ['run_model.py','workload.json','32B_cpu_counts.json','pilot_ids.json','reuse_audit.json']}}
SCRIPT=r'''from pathlib import Path
import json,hashlib,subprocess,shutil,fcntl,os,time,socket
c=CONFIG;control=Path('/home/nyu-data/qwen32_oracle_resume_20261208');root=Path('/home/nyu-data/qwen_oracle_single_20261207');out=root/'32B_resume_20261208'
control.mkdir(exist_ok=True);lock=(control/'launch.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX)
if (control/'job.json').exists():print(json.dumps({'state':'already_started',**json.loads((control/'job.json').read_text())}));raise SystemExit
assert not (control/'launch_started.json').exists(),'Uncertain previous launch; refuse duplicate'
assert not out.exists(),'Existing output; refuse duplicate'
if shutil.disk_usage(root).free<30000000000:print(json.dumps({'state':'disk_below30GB','free_bytes':shutil.disk_usage(root).free}));raise SystemExit
rows=[list(map(int,l.split(','))) for l in subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True).splitlines()];compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip()
if compute or len(rows)!=4 or any(u>1 or m>1024 for _,u,m in rows):print(json.dumps({'state':'waiting_gpu','gpus':rows}));raise SystemExit
for n,digest in c['source_hashes'].items():assert hashlib.sha256((root/n).read_bytes()).hexdigest()==digest,n
for r in c['retention']['retained']:
 for n,digest in r['sha256'].items():assert hashlib.sha256((Path(r['remote_dir'])/n).read_bytes()).hexdigest()==digest,(r['report_id'],n)
ids={x['request']['report_id'] for x in json.loads((root/'workload.json').read_text())};kept={r['report_id'] for r in c['retention']['retained']};assert len(ids)==951 and len(kept)==94 and sorted(ids-kept)==c['retention']['remaining_ids']
assert not os.environ.get('PYTORCH_ALLOC_CONF') and not os.environ.get('PYTORCH_CUDA_ALLOC_CONF'),'Unexpected allocator override'
sock=socket.socket();assert sock.connect_ex(('127.0.0.1',8023))!=0,'Port8023 occupied';sock.close()
for name,data in [('run_32b_resume.py',c['driver']),('retention_audit.json',json.dumps(c['retention'],indent=2)+'\n')]:
 p=control/name
 if p.exists():assert p.read_text()==data,'Existing control file differs'
 else:p.write_text(data)
audit={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'remaining_count':857,'retained_count':94,'source_hashes':c['source_hashes'],'driver_sha256':hashlib.sha256(c['driver'].encode()).hexdigest(),'free_bytes':shutil.disk_usage(root).free,'gpus_before_launch':rows,'settings':'same32B TP4/0.85; no allocator override; new output/cache only'}
(control/'launch_audit.json').write_text(json.dumps(audit,indent=2));(control/'launch_started.json').write_text(json.dumps(audit));log=(control/'supervisor.log').open('xb');p=subprocess.Popen(['/home/nyu-data/envs/vllm-cc4d/bin/python',str(control/'run_32b_resume.py'),'32B','full'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
job={'pid':p.pid,'output':str(out),'control':str(control),'remaining_count':857,'started_utc':audit['utc']};(control/'job.json').write_text(json.dumps(job,indent=2));print(json.dumps({'state':'started',**job}))
'''.replace('CONFIG',repr(config))
ast.parse(SCRIPT)
def emit(event,**kw):
 r={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'event':event,**kw}
 with (HERE/'start_events_attempt2.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)
try:
 last=None
 while True:
  p=subprocess.run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=SCRIPT,text=True,capture_output=True,timeout=60)
  if p.returncode==255 and 'Permission denied' not in p.stderr and 'HOST IDENTIFICATION' not in p.stderr:
   if p.stderr!=last:emit('waiting_connection',error=p.stderr);last=p.stderr
   time.sleep(45);continue
  if p.returncode:raise RuntimeError(p.stderr)
  s=json.loads(p.stdout);emit(s['state'],details=s)
  if s['state'] in ['started','already_started']:
   (HERE/'job.json').write_text(json.dumps(s,indent=2)+'\n');break
  if s['state']!='waiting_gpu':raise RuntimeError(json.dumps(s))
  time.sleep(45)
except BaseException as e:
 (HERE/'start_stopped_attempt2.json').write_text(json.dumps({'error':repr(e)},indent=2)+'\n');emit('stopped_before_launch',error=repr(e));raise
