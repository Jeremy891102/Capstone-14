"""Authorized full sweep after <=48h pilot; immutable responses, no retries/deletion."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
import json,pathlib,subprocess,time,signal,urllib.request,urllib.error,base64,hashlib,re,fcntl,shutil,threading
from protocol import messages,parse_answer
ROOT=pathlib.Path(__file__).resolve().parent;OUT=ROOT/'full';OUT.mkdir(exist_ok=False)
BASE='http://127.0.0.1:8012';SERVED='qwen35-122b-int4-gate'
pre=json.loads((ROOT/'preflight.json').read_text());rid=pre['pilot_video'];media=pre['media'][rid]
estimate=json.loads((ROOT/'pilot_estimate_v2.json').read_text());assert estimate['decision']=='proceed'
pilot=json.loads((ROOT/'pilot/summary.json').read_text());assert pilot['status']=='completed' and len(pilot['records'])==37
reused={(r['k'],r['call_id']) for r in pilot['records']}
work=[]
for condition,ks in [('novideo',[1,4,8,16,32]),('video',[32,16,8,4,1])]:
 for k in ks:
  for line in (ROOT/f'k{k}.jsonl').open():
   row=json.loads(line)
   if condition=='video' and (k,row['call_id']) in reused:continue
   work.append({**row,'condition':condition})
assert len(work)==6825 and sum(r['condition']=='novideo' for r in work)==3431

def emit(event,**kw):
 r=dict(event=event,utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw)
 with (OUT/'events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)
def idle():
 raw=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True)
 compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip()
 gs=[list(map(int,l.split(','))) for l in raw.splitlines()]
 return not compute and len(gs)==4 and all(u<=1 and m<=1024 for i,u,m in gs)
def badlog():return re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback|\bERROR\b',(OUT/'server.log').read_text(errors='replace'))
def metrics():
 with urllib.request.urlopen(BASE+'/metrics',timeout=10) as r:return r.read().decode()
assert idle(),'GPU busy';assert shutil.disk_usage(ROOT).free>17_000_000_000
launch=json.loads(pathlib.Path('/home/nyu-data/open_model_gates_20261125/qwen35_gate2_attempt6_20261128/launch.json').read_text());cmd=launch['argv']
env=dict(os.environ,CUDA_VISIBLE_DEVICES='0,1,2,3',VLLM_USE_FLASHINFER_SAMPLER='0',VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES='4294967296',VLLM_CACHE_ROOT=str(OUT/'vllm_cache'),TRITON_CACHE_DIR=str(OUT/'triton_cache'),HF_HOME=str(OUT/'hf_cache'),PYTORCH_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75')
(OUT/'launch.json').write_text(json.dumps(dict(argv=cmd,env={k:env[k] for k in ['PYTORCH_ALLOC_CONF','PYTORCH_CUDA_ALLOC_CONF','VLLM_CACHE_ROOT','TRITON_CACHE_DIR','HF_HOME']},case_D_do_resize=False),indent=2))
log=(OUT/'server.log').open('ab');assert idle();server=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);emit('server_started',pid=server.pid)
stop=threading.Event();fatal=[]
def watchdog():
 while not stop.wait(2):
  if badlog():
   fatal.append('server OOM/error/traceback');emit('fatal_server_log');os.killpg(server.pid,signal.SIGTERM);return
thread=threading.Thread(target=watchdog,daemon=True);thread.start();records=[];summary={};t=time.monotonic()
try:
 while True:
  if fatal or server.poll() is not None:raise RuntimeError('server startup failed')
  if time.monotonic()-t>1200:raise TimeoutError('server startup >1200s')
  try:
   with urllib.request.urlopen(BASE+'/v1/models',timeout=5) as r:models=json.load(r)
   if any(m['id']==SERVED for m in models['data']):break
  except (OSError,urllib.error.URLError):pass
  time.sleep(3)
 emit('server_ready',load_s=time.monotonic()-t)
 url=None;loaded_video=None
 pkw={'max_frames':100000,'do_sample_frames':False,'cap_pixels_per_frame':False,'size':{'longest_edge':600000000,'shortest_edge':4096},'do_resize':False}
 for i,row in enumerate(work):
  if fatal or badlog():raise RuntimeError('server error')
  assert shutil.disk_usage(ROOT).free>16_000_000_000,'Disk reserve reached'
  rid=row['report_id'];media=pre['media'][rid]
  if row['condition']=='video' and loaded_video!=rid:
   path=pathlib.Path(media['path']);raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==media['sha256']
   url='data:video/mp4;base64,'+base64.b64encode(raw).decode();loaded_video=rid
  folder=OUT/'calls'/row['condition']/f"k{row['batch_size']}"/hashlib.sha256(row['call_id'].encode()).hexdigest()[:24];folder.mkdir(parents=True,exist_ok=False)
  body=dict(model=SERVED,messages=messages(row,url if row['condition']=='video' else None),temperature=0,max_tokens=2048,response_format={'type':'json_object'},chat_template_kwargs={'enable_thinking':False},mm_processor_kwargs=pkw)
  audit={k:v for k,v in body.items() if k!='messages'};audit.update(call_id=row['call_id'],report_id=rid,condition=row['condition'],field_ids=row['field_ids'],media=media,frozen_body_sha256=row['body_sha256'],messages_without_video=messages(row,None),payload_sha256=hashlib.sha256(json.dumps(body).encode()).hexdigest())
  (folder/'request_audit.json').write_text(json.dumps(audit,indent=2));(folder/'metrics_before.txt').write_text(metrics());emit('call_started',index=i+1,total=len(work),condition=row['condition'],k=row['batch_size'],call_id=row['call_id'])
  timeout=60 if row['condition']=='novideo' else max(300,estimate['cold_s']*media['frames']/pre['pilot_frames']*2+60)
  t=time.monotonic();req=urllib.request.Request(BASE+'/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=timeout) as r:response=r.read()
  except urllib.error.HTTPError as e:
   (folder/'http_error.txt').write_bytes(e.read());raise
  latency=time.monotonic()-t;(folder/'response.raw.json').write_bytes(response);data=json.loads(response);choice=data['choices'][0];msg=choice['message'];txt=msg.get('content','');parsed=parse_answer(txt,row['field_ids'])
  if choice.get('finish_reason')!='stop' or msg.get('reasoning') or msg.get('reasoning_content') or '<think' in txt:parsed['format_error']=True
  record=dict(index=i+1,condition=row['condition'],k=row['batch_size'],call_id=row['call_id'],report_id=rid,latency_s=latency,usage=data.get('usage'),**parsed)
  (folder/'record.json').write_text(json.dumps(record,indent=2));(folder/'metrics_after.txt').write_text(metrics());records.append(record);emit('call_finished',**record)
  if fatal or badlog():raise RuntimeError('server OOM/error')
  condition_records=[r for r in records if r['condition']==row['condition']]
  if sum(r['format_error'] for r in condition_records)/len(condition_records)>.02:raise RuntimeError('condition format error rate >2%')
  if latency>timeout:raise RuntimeError('latency far above pilot estimate')
 summary=dict(status='completed',reused_pilot_calls=37,records=records)
except Exception as e:
 summary=dict(status='stopped',error_type=type(e).__name__,error=str(e),records=records,fatal=fatal);emit('full_stopped',error=str(e))
finally:
 stop.set();thread.join(timeout=3)
 if server.poll() is None:
  os.killpg(server.pid,signal.SIGTERM)
  try:server.wait(timeout=45)
  except subprocess.TimeoutExpired:emit('own_shutdown_pending',pid=server.pid)
 log.close();(OUT/'summary.json').write_text(json.dumps(summary,indent=2));emit('full_ended',status=summary['status'],completed_calls=len(records))
