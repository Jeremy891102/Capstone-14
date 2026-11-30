"""Authorized E/F inference. New outputs only. Does not delete files or alter envs."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
import sys,json,pathlib,subprocess,time,signal,urllib.request,urllib.error,base64,hashlib,re,fcntl,shutil
ROOT=pathlib.Path('/home/nyu-data/open_model_gates_20261125');AUD=ROOT/'reliability_audit_20261129';mode=sys.argv[1];model=sys.argv[2];out=AUD/f'{mode}_{model}';out.mkdir(exist_ok=True);lock=(out/'supervisor.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
if (out/'summary.json').exists():raise RuntimeError('Summary already exists; refusing overwrite')
assert mode in ('E','F') and model in ('122B','32B');assert mode!='E' or model=='122B'
ENV=pathlib.Path('/home/nyu-data/envs')/('qwen35-122b-gate' if model=='122B' else 'vllm-cc4d');PORT=8012 if model=='122B' else 8013;SERVED='qwen35-122b-int4-gate' if model=='122B' else 'qwen3-vl-32b';BASE=f'http://127.0.0.1:{PORT}/v1'
def emit(event,**kw):
 r={'event':event,'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw}
 with (out/'events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)
def idle():
 raw=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True);compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip();rows=[list(map(int,l.split(','))) for l in raw.splitlines()];return not compute and len(rows)==4 and all(u<=1 and m<=1024 for i,u,m in rows)
def badlog():return re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback',(out/'server.log').read_text(errors='replace'))
assert idle(),'GPU busy; no server started';assert shutil.disk_usage(AUD).free>16_000_000_000
work=json.loads((AUD/('E_workload.json' if mode=='E' else 'F_workload.json')).read_text());assert len(work)==(37 if mode=='E' else 100)
expected_counts={r['call_id']:r['input_tokens'] for r in json.loads((AUD/f'F_{model}_cpu_counts.json').read_text())} if mode=='F' else {}
if model=='122B':
 launch=json.loads((ROOT/'qwen35_gate2_attempt6_20261128/launch.json').read_text());cmd=launch['argv'][:]
 # Preserve all model/runtime flags; isolated cache paths supplied below.
else:
 cmd=[str(ENV/'bin/vllm'),'serve','/home/nyu-data/models/Qwen3-VL-32B-Instruct','--served-model-name',SERVED,'--host','127.0.0.1','--port',str(PORT),'--tensor-parallel-size','4','--max-model-len','262144','--gpu-memory-utilization','0.85','--limit-mm-per-prompt',json.dumps({'image':0,'video':4}),'--media-io-kwargs',json.dumps({'video':{'video_backend':'opencv','fps':2,'num_frames':-1}}),'--mm-processor-kwargs',json.dumps({'max_frames':100000,'size':{'longest_edge':600000000,'shortest_edge':4096}})]
pkw={'max_frames':100000,'do_sample_frames':False,'cap_pixels_per_frame':False,'size':{'longest_edge':600000000,'shortest_edge':4096},'do_resize':True}
env=dict(os.environ,CUDA_VISIBLE_DEVICES='0,1,2,3',VLLM_USE_FLASHINFER_SAMPLER='0',VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES='4294967296',VLLM_CACHE_ROOT=str(out/'vllm_cache'),TRITON_CACHE_DIR=str(out/'triton_cache'),HF_HOME=str(out/'hf_cache'))
if model=='122B':env.update(PYTORCH_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75')
(out/'launch.json').write_text(json.dumps({'argv':cmd,'mode':mode,'model':model,'env':{k:env[k] for k in ['VLLM_CACHE_ROOT','TRITON_CACHE_DIR','HF_HOME']},'input_workload_sha256':hashlib.sha256((AUD/('E_workload.json' if mode=='E' else 'F_workload.json')).read_bytes()).hexdigest()},indent=2))
assert idle();log=(out/'server.log').open('ab');server=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);emit('server_started',pid=server.pid);start=time.monotonic();records=[];summary={}
try:
 while True:
  if server.poll() is not None:raise RuntimeError('server exited during startup')
  if badlog():raise RuntimeError('server error/OOM during startup')
  if time.monotonic()-start>1500:raise TimeoutError('startup timeout')
  try:
   with urllib.request.urlopen(BASE+'/models',timeout=5) as r:data=json.load(r)
   if any(m['id']==SERVED for m in data['data']):break
  except (OSError,urllib.error.URLError):pass
  time.sleep(5)
 emit('server_ready',seconds=time.monotonic()-start)
 for index,item in enumerate(work):
  if badlog():raise RuntimeError('server error/OOM before call')
  q=item['request'];folder=out/'responses'/hashlib.sha256(q['call_id'].encode()).hexdigest()[:20];folder.mkdir(parents=True,exist_ok=True)
  assert not (folder/'response.json').exists(),'Refuse to regenerate existing response'
  content=[]
  if mode=='F':
   clip=pathlib.Path(item['media']['path']);raw=clip.read_bytes();assert hashlib.sha256(raw).hexdigest()==item['media']['sha256'];content.append({'type':'video_url','video_url':{'url':'data:video/mp4;base64,'+base64.b64encode(raw).decode()}})
  content.append({'type':'text','text':q['user']});body={'model':SERVED,'messages':[{'role':'system','content':q['system']},{'role':'user','content':content}],'temperature':q['generation']['temperature'],'max_tokens':q['generation']['max_output_tokens'],'response_format':{'type':'json_object'}}
  if model=='122B':body.update(chat_template_kwargs={'enable_thinking':False},mm_processor_kwargs=pkw)
  audit={**body,'messages':[body['messages'][0],{'role':'user','content':([{'type':'video_url','video_url':{'url':'[VIDEO omitted from audit; exact sha256 below]'}}] if mode=='F' else [])+[{'type':'text','text':q['user']}]}],'source_request':q,'media':item.get('media') if mode=='F' else None};(folder/'request_audit.json').write_text(json.dumps(audit,indent=2));emit('call_started',index=index+1,total=len(work),call_id=q['call_id']);t=time.monotonic()
  req=urllib.request.Request(BASE+'/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=1200) as r:rawresponse=r.read()
  except urllib.error.HTTPError as e:
   (folder/'http_error.txt').write_bytes(e.read());raise
  (folder/'response.raw.txt').write_bytes(rawresponse);data=json.loads(rawresponse);(folder/'response.json').write_text(json.dumps(data,indent=2));choice=data['choices'][0];msg=choice['message'];txt=msg.get('content','');value=None
  try:value=json.loads(txt,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
  except (ValueError,TypeError):pass
  errors=[]
  if choice.get('finish_reason')!='stop':errors.append('finish_reason')
  if not isinstance(value,dict):errors.append('invalid_json')
  else:
   if set(value)!=set(q['field_ids']):errors.append('field_keys')
   if mode=='F':
    for fid,v in value.items():
     if fid.endswith('_correct') and not (isinstance(v,bool) or v=='not_visible'):errors.append('bool_type')
     if fid.endswith('_error_types') and not (v=='not_visible' or isinstance(v,list) and len(v)==len(set(v)) and all(x in 'ABCDE' and len(x)==1 for x in v)):errors.append('multi_choice_type')
  if model=='122B' and (msg.get('reasoning') or msg.get('reasoning_content') or '<think' in txt):errors.append('thinking')
  record={'call_id':q['call_id'],'report_id':q['report_id'],'format_errors':errors,'usage':data.get('usage'),'latency_s':time.monotonic()-t};(folder/'result.json').write_text(json.dumps(record,indent=2));records.append(record);emit('call_finished',index=index+1,**record)
  if badlog():raise RuntimeError('server error/OOM after call')
  if mode=='F' and data.get('usage',{}).get('prompt_tokens')!=expected_counts[q['call_id']]:raise RuntimeError('Actual F prompt token count differs from CPU full-frame preflight')
  # Predetermined denominator, no tolerance from previous runs. A single error in 37 E calls exceeds 2%.
  if sum(bool(r['format_errors']) for r in records)/len(work)>.02:raise RuntimeError('format error rate over 2% of planned calls')
 summary={'status':'completed','mode':mode,'model':model,'calls':len(records),'format_error_calls':sum(bool(r['format_errors']) for r in records)}
except BaseException as e:
 summary={'status':'stopped','mode':mode,'model':model,'calls':len(records),'error':repr(e)};emit('stopped',**summary);raise
finally:
 if server.poll() is None:
  os.killpg(server.pid,signal.SIGTERM)
  try:server.wait(timeout=45)
  except subprocess.TimeoutExpired:os.killpg(server.pid,signal.SIGKILL);server.wait(timeout=15)
 log.close();(out/'summary.json').write_text(json.dumps(summary,indent=2));emit('finished',**summary)
