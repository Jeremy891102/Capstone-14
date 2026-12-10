"""Run the pilot then remaining calls, with immediate stop guards; new files only."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
import sys,json,time,signal,subprocess,urllib.request,urllib.error,base64,hashlib,re,fcntl,shutil
from pathlib import Path
RUNROOT=Path('/home/nyu-data/qwen32_skipretry_20261210')
ROOT=Path('/home/nyu-data/qwen_oracle_single_20261207');AUD=Path('/home/nyu-data/open_model_gates_20261125/reliability_audit_20261129')

def validate(data,ids):
 errors=[];value=None
 try:
  choice=data['choices'][0];msg=choice['message'];text=msg.get('content','')
  if choice.get('finish_reason')!='stop':errors.append('finish_reason')
  if msg.get('reasoning') or msg.get('reasoning_content') or '<think' in text.lower():errors.append('thinking')
  value=json.loads(text,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
 except (ValueError,TypeError,KeyError,IndexError,AttributeError):errors.append('invalid_json')
 if not isinstance(value,dict):return errors+['not_object']
 if set(value)!=set(ids):errors.append('field_keys')
 for key,v in value.items():
  if key.endswith('_correct') and not (type(v) is bool or v=='not_visible'):errors.append('bool_type')
  if key.endswith('_error_types') and not (v=='not_visible' or isinstance(v,list) and all(isinstance(x,str) and x in list('ABCDE') for x in v) and len(v)==len(set(v))):errors.append('multi_choice_type')
 return sorted(set(errors))

def scheduled_work(work, order):
 by_id={x['request']['report_id']:x for x in work}
 assert len(order)==len(set(order)) and set(order)<=set(by_id)
 return [by_id[rid] for rid in order]

def main(model,stage):
 assert model in ['32B','122B'] and stage in ['pilot','full'];batch=sys.argv[3];plan=json.loads(((RUNROOT/'selections')/(batch+'.json')).read_text());assert model=='32B' and stage=='full' and batch in plan['batches'];out=RUNROOT/batch;out.mkdir(exist_ok=False)
 lock=(out/'lock').open('x');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 def save(p,v):
  with p.open('x') as f:json.dump(v,f,indent=2)
 def emit(event,**kw):
  r=dict(event=event,utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw)
  with (out/'events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
  print(json.dumps(r),flush=True)
 def idle():
  raw=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True);rows=[list(map(int,l.split(','))) for l in raw.splitlines()];compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip()
  return len(rows)==4 and not compute and all(u<=1 and m<=1024 for i,u,m in rows)
 def oomlog():return re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory',(out/'server.log').read_text(errors='replace'))
 def badlog():return re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback|\bERROR\b',(out/'server.log').read_text(errors='replace'))
 assert idle(),'GPU busy; not starting';assert shutil.disk_usage(ROOT).free>=30_000_000_000
 work=json.loads((ROOT/'workload.json').read_text());pilot=json.loads((ROOT/'pilot_ids.json').read_text());counts={r['call_id']:r['input_tokens'] for r in json.loads((ROOT/f'{model}_cpu_counts.json').read_text())};assert len(work)==len(counts)==951
 reused=json.loads((ROOT/'reuse_audit.json').read_text());assert reused['passed']
 reuse=set(reused['report_ids']) if model=='122B' else set();work=[x for x in work if x['request']['report_id'] not in reuse];assert [x['request']['report_id'] for x in work[:10]]==pilot
 work=[x for x in work if (x['request']['report_id'] in pilot)==(stage=='pilot')]
 allowed=set(plan['batches'][batch]);work=scheduled_work(work,plan['batches'][batch]);assert len(work)==len(allowed) and {x['request']['report_id'] for x in work}==allowed
 launch=json.loads((AUD/f'F_{model}/launch.json').read_text());cmd=launch['argv'][:];served='qwen35-122b-int4-gate' if model=='122B' else 'qwen3-vl-32b';port=8022 if model=='122B' else 8023;cmd[cmd.index('--port')+1]=str(port)
 assert cmd==json.loads((RUNROOT/'reference_launch.json').read_text())['argv'],'Launch flags changed'
 env=dict(os.environ,CUDA_VISIBLE_DEVICES='0,1,2,3',VLLM_USE_FLASHINFER_SAMPLER='0',VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES='4294967296',VLLM_CACHE_ROOT=str(out/'vllm_cache'),TRITON_CACHE_DIR=str(out/'triton_cache'),HF_HOME=str(out/'hf_cache'))
 if model=='122B':env.update(PYTORCH_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75')
 save(out/'launch.json',dict(argv=cmd,env={k:env[k] for k in env if k in ['PYTORCH_ALLOC_CONF','PYTORCH_CUDA_ALLOC_CONF','CUDA_VISIBLE_DEVICES','VLLM_CACHE_ROOT','TRITON_CACHE_DIR','HF_HOME']},reused_reports=sorted(reuse)))
 base=f'http://127.0.0.1:{port}/v1';log=(out/'server.log').open('xb');server=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);emit('server_started',pid=server.pid);start=time.monotonic();records=[];summary={};clean=[];active_report=None;failure_kind='startup';(out/'responses').mkdir()
 try:
  while True:
   if server.poll() is not None:raise RuntimeError('server startup exited')
   if badlog():raise RuntimeError('server OOM/error during startup')
   if time.monotonic()-start>1500:raise TimeoutError('startup timeout')
   try:
    with urllib.request.urlopen(base+'/models',timeout=5) as r:models=json.load(r)
    if any(m['id']==served for m in models['data']):break
   except (OSError,urllib.error.URLError):pass
   time.sleep(5)
  emit('server_ready',seconds=time.monotonic()-start)
  failure_kind='unexpected'
  for index,item in enumerate(work):
   if badlog():
    failure_kind='oom' if oomlog() else 'unexpected';active_report=clean.pop() if clean else None;raise RuntimeError('server OOM/error before call')
   if shutil.disk_usage(ROOT).free<30_000_000_000:
    failure_kind='disk';raise RuntimeError('disk below30GB')
   q=item['request'];raw=Path(item['media']['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==item['media']['sha256']
   folder=out/'responses'/q['report_id'];folder.mkdir()
   content=[{'type':'video_url','video_url':{'url':'data:video/mp4;base64,'+base64.b64encode(raw).decode()}},{'type':'text','text':q['user']}]
   body={'model':served,'messages':[{'role':'system','content':q['system']},{'role':'user','content':content}],'temperature':0,'max_tokens':8192,'response_format':{'type':'json_object'}}
   if model=='122B':body.update(chat_template_kwargs={'enable_thinking':False},mm_processor_kwargs={'max_frames':100000,'do_sample_frames':False,'cap_pixels_per_frame':False,'size':{'longest_edge':600000000,'shortest_edge':4096},'do_resize':True})
   audit={k:v for k,v in body.items() if k!='messages'};audit.update(source_request=q,media=item['media'],expected_input_tokens=counts[q['call_id']]);save(folder/'request_audit.json',audit);emit('call_started',index=index+1,total=len(work),report_id=q['report_id']);t=time.monotonic();active_report=q['report_id']
   req=urllib.request.Request(base+'/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
   try:
    with urllib.request.urlopen(req,timeout=1200) as r:response=r.read()
   except (urllib.error.URLError,TimeoutError,OSError) as e:
    if isinstance(e,urllib.error.HTTPError):(folder/'http_error.txt').write_bytes(e.read())
    save(folder/'request_error.json',{'error':repr(e)});failure_kind='oom' if oomlog() else 'request_error';raise
   (folder/'response.raw.txt').write_bytes(response);data=json.loads(response);save(folder/'response.json',data)
   errors=validate(data,q['field_ids']);actual=data.get('usage',{}).get('prompt_tokens');record=dict(report_id=q['report_id'],call_id=q['call_id'],latency_s=time.monotonic()-t,usage=data.get('usage'),expected_input_tokens=counts[q['call_id']],format_errors=errors,pilot=stage=='pilot');save(folder/'result.json',record);records.append(record);emit('call_finished',index=index+1,total=len(work),**record)
   if actual!=counts[q['call_id']]:
    failure_kind='token_mismatch';raise RuntimeError('actual input tokens differ from CPU expected')
   if sum(bool(r['format_errors']) for r in records)/len(records)>.02:
    failure_kind='format_rate';raise RuntimeError('format error rate >2% of completed calls')
   if badlog():
    failure_kind='oom' if oomlog() else 'unexpected';raise RuntimeError('server OOM/error after call')
   clean.append(q['report_id']);active_report=None
   if stage=='pilot' and index==9:
    lat=sum(r['latency_s'] for r in records);tokens=[r['usage']['prompt_tokens'] for r in records];pilot_result=dict(calls=10,format_errors=0,latency_mean_s=lat/10,latency_min_s=min(r['latency_s'] for r in records),latency_max_s=max(r['latency_s'] for r in records),input_tokens_min=min(tokens),input_tokens_max=max(tokens),tokens_all_match=True,estimated_remaining_s=(951-len(reuse)-10)*lat/10,report_ids=pilot);save(out/'pilot.json',pilot_result);emit('pilot_passed',**pilot_result)
  summary=dict(clean_report_ids=clean,status='completed',model=model,stage=stage,new_calls=len(records),reused_calls=len(reuse),total_steps=len(records)+len(reuse),format_error_calls=sum(bool(r['format_errors']) for r in records),latency_s=sum(r['latency_s'] for r in records))
 except BaseException as e:
  summary=dict(clean_report_ids=clean,failed_report_id=active_report,failure_kind=failure_kind,status='stopped',model=model,calls=len(records),error=repr(e));emit('stopped',**summary);raise
 finally:
  if server.poll() is None:
   os.killpg(server.pid,signal.SIGTERM)
   try:server.wait(timeout=45)
   except subprocess.TimeoutExpired:os.killpg(server.pid,signal.SIGKILL);server.wait(timeout=15)
  log.close();save(out/'summary.json',summary);emit('finished',**summary);lock.close()
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
