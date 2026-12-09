"""One guarded launch of the currently-authorized batched experiment."""
from pathlib import Path
import json,hashlib,ast,subprocess,time
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'qwen_oracle_single_20261207'
config={'plan':json.loads((HERE/'plan.json').read_text()),'retention':json.loads((HERE/'retention_audit.json').read_text()),'driver':(HERE/'batch_driver.py').read_text(),'controller':(HERE/'controller.py').read_text(),'hashes':{n:hashlib.sha256((OLD/n).read_bytes()).hexdigest() for n in ['run_model.py','workload.json','32B_cpu_counts.json','pilot_ids.json','reuse_audit.json']}}
SCRIPT=r'''from pathlib import Path
import json,hashlib,subprocess,fcntl,shutil,os,time
c=CONFIG;r=Path('/home/nyu-data/qwen32_smallfirst_20261209');old=Path('/home/nyu-data/qwen_oracle_single_20261207');r.mkdir(exist_ok=True);lock=(r/'launch.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX)
if (r/'job.json').exists():print(json.dumps({'state':'already_started',**json.loads((r/'job.json').read_text())}));raise SystemExit
assert not (r/'launch_started.json').exists(),'Uncertain launch; refuse duplicate'
if shutil.disk_usage(r).free<30000000000:print(json.dumps({'state':'disk_below30GB','free_bytes':shutil.disk_usage(r).free}));raise SystemExit
rows=[list(map(int,l.split(','))) for l in subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True).splitlines()];compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip()
if compute or len(rows)!=4 or any(u!=0 or m!=0 for _,u,m in rows):print(json.dumps({'state':'waiting_gpu','gpus':rows,'compute':compute}));raise SystemExit
for n,digest in c['hashes'].items():assert hashlib.sha256((old/n).read_bytes()).hexdigest()==digest,n
for record in c['retention']['retained']:
 for n,digest in record['sha256'].items():assert hashlib.sha256((Path(record['remote_dir'])/n).read_bytes()).hexdigest()==digest,(record['report_id'],n)
ids={x['request']['report_id'] for x in json.loads((old/'workload.json').read_text())};kept={x['report_id'] for x in c['retention']['retained']};todo=[rid for name in c['plan']['order'] for rid in c['plan']['batches'][name]]
assert len(kept)==203 and len(todo)==len(set(todo))==748 and not kept&set(todo) and kept|set(todo)==ids and c['plan']['order'][-2:]==c['plan']['final_retry_batches']
assert not os.environ.get('PYTORCH_ALLOC_CONF') and not os.environ.get('PYTORCH_CUDA_ALLOC_CONF'),'Unexpected allocator override'
files={'plan.json':json.dumps(c['plan'],indent=2)+'\n','retention_audit.json':json.dumps(c['retention'],indent=2)+'\n','batch_driver.py':c['driver'],'controller.py':c['controller']}
for n,data in files.items():
 p=r/n
 if p.exists():assert p.read_text()==data,'Existing control differs'
 else:p.write_text(data)
audit={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'source_hashes':c['hashes'],'retained_count':203,'remaining_count':748,'main_unrun':746,'known_oom_retry_last':True,'batch_limit':50,'gpus_before':rows,'free_bytes':shutil.disk_usage(r).free,'inference_flags_changed':False};(r/'launch_audit.json').write_text(json.dumps(audit,indent=2));(r/'launch_started.json').write_text(json.dumps(audit));log=(r/'supervisor.log').open('xb');p=subprocess.Popen(['/home/nyu-data/envs/vllm-cc4d/bin/python',str(r/'controller.py')],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
job={'pid':p.pid,'output':str(r),'started_utc':audit['utc'],'small_calls':739,'large_calls':7,'final_single_calls':c['plan']['final_retry_batches'],'batches':24};(r/'job.json').write_text(json.dumps(job,indent=2));print(json.dumps({'state':'started',**job}))
'''.replace('CONFIG',repr(config))
ast.parse(SCRIPT)
def emit(event,**kw):
 r={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'event':event,**kw}
 with (HERE/'launch_events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)
try:
 last=None
 for connection_attempt in range(80):
  p=subprocess.run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=SCRIPT,text=True,capture_output=True,timeout=60)
  if p.returncode==255 and 'Permission denied' not in p.stderr and 'HOST IDENTIFICATION' not in p.stderr:
   if last!=p.stderr:emit('waiting_connection',error=p.stderr);last=p.stderr
   time.sleep(45);continue
  if p.returncode:raise RuntimeError(p.stderr)
  state=json.loads(p.stdout);emit(state['state'],details=state)
  if state['state'] in ['started','already_started']:
   (HERE/'job.json').write_text(json.dumps(state,indent=2)+'\n');break
  if state['state']!='waiting_gpu':raise RuntimeError(json.dumps(state))
  time.sleep(45)
 else:raise RuntimeError('SSH unavailable after80 checks; no GPU retry')
except BaseException as e:
 (HERE/'launch_stopped.json').write_text(json.dumps({'error':repr(e)},indent=2)+'\n');emit('stopped_before_launch',error=repr(e));raise
