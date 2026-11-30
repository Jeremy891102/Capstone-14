"""Gate3 authorized by user after clean Gate2. Waits for successful attention queue completion and idle GPUs.
Runs frozen forward k8 then kall only; never deletes or stops other jobs.
"""
import os
os.environ.update(PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
import pathlib,json,subprocess,time,hashlib,base64,urllib.request,urllib.error,threading,signal,sys,fcntl,shutil
if sys.flags.optimize:raise RuntimeError('Optimized Python disables guard asserts; refusing launch')
ROOT=pathlib.Path('/home/nyu-data/open_model_gates_20261125');MODEL=pathlib.Path('/home/nyu-data/models/Qwen3.5-122B-A10B-GPTQ-Int4');ENV=pathlib.Path('/home/nyu-data/envs/qwen35-122b-gate');OUT=ROOT/'qwen35_gate3_20261128';QUEUE=pathlib.Path('/home/nyu-data/attn_pred_queue_20261125.log');PORT=8012;BASE=f'http://127.0.0.1:{PORT}/v1';SERVED='qwen35-122b-int4-gate';OUT.mkdir(exist_ok=True,parents=True)

def emit(event,**kw):
 r=dict(event=event,time_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw)
 with (OUT/'events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)

def reject_constant(value):raise ValueError("Nonstandard JSON constant: "+value)

def valid_response(data,ids):
 choices=data.get('choices');choice=choices[0] if isinstance(choices,list) and choices and isinstance(choices[0],dict) else {};msg=choice.get('message');msg=msg if isinstance(msg,dict) else {};text=msg.get('content');text=text if isinstance(text,str) else '';reasons=[msg.get(k) for k in ['reasoning','reasoning_content'] if msg.get(k)]
 try:value=json.loads(text,parse_constant=reject_constant)
 except (ValueError,TypeError):value=None
 return dict(finish_reason=choice.get('finish_reason'),no_thinking=not reasons and '<think' not in text.lower() and '</think' not in text.lower(),valid_json=isinstance(value,dict),missing_ids=sorted(set(ids)-set(value)) if isinstance(value,dict) else list(ids),extra_ids=sorted(set(value)-set(ids)) if isinstance(value,dict) else [])
assert valid_response({'choices':[{'finish_reason':'stop','message':{'content':'{"x":true}'}}]},['x'])['no_thinking']
assert not valid_response({'choices':[{'finish_reason':'stop','message':{'content':'<think>bad</think>{"x":true}'}}]},['x'])['no_thinking']
assert valid_response({'choices':[{'finish_reason':'stop','message':{'content':'{}'}}]},['x'])['missing_ids']==['x']

lock=(OUT/'supervisor.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
if (OUT/'summary.json').exists():
 prior=json.loads((OUT/'summary.json').read_text());emit('already_finished',summary=prior);sys.exit(0 if prior['status']=='completed' else 1)
STAGES=['fwd_kall','rev_kall','fwd_kall_B','rev_kall_B','fwd_k8']
def queue_complete(log):
 lines=log.splitlines();starts=[i for i,l in enumerate(lines) if l.split()[1:]==['START','fwd_kall']]
 if not starts:return False
 events=[l.split()[1:] for l in lines[starts[-1]:]]
 expected=[]
 for stage in STAGES:expected.extend([['START',stage],['END',stage,'exit','0']])
 return events==expected
assert queue_complete('\n'.join('t '+e for stage in STAGES for e in ['START '+stage,'END '+stage+' exit 0']))
assert not queue_complete('t START fwd_kall\nt END fwd_k8 exit 0')
def queue_busy():
 ps=subprocess.check_output(['ps','-eo','pid,args'],text=True)
 return any(('attn_pred_queue_20261125.sh' in l or '/tmp/qwen_attention_pred.py ' in l) and 'gate2_122b.py' not in l for l in ps.splitlines())
def idle_gpus():
 raw=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True)
 gpus=[list(map(int,l.split(','))) for l in raw.splitlines()]
 compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip()
 return not compute and len(gpus)==4 and all(u<=1 and mem<=1024 for i,u,mem in gpus),gpus
last=None;idle=0
while True:
 marker=MODEL/'.download_progress.jsonl';downloaded=False
 if marker.exists():
  try:downloaded=any(json.loads(l).get('event')=='download_complete' for l in marker.open())
  except (ValueError,OSError):pass
 busy=queue_busy()
 log=QUEUE.read_text() if QUEUE.exists() else ''
 completed=queue_complete(log)
 if not downloaded:state='waiting_download'
 elif busy:state='waiting_attention_queue'
 elif not completed:emit('queue_not_successfully_completed',last_lines=log.splitlines()[-8:]);sys.exit(20)
 else:
  # Only readiness queries; no CUDA model work before both checks pass.
  is_idle,gpus=idle_gpus()
  if not is_idle:state='waiting_idle_gpus';idle=0
  else:
   idle+=1;state='confirming_idle_gpus'
   if idle>=2:emit('readiness_passed',gpus=gpus);break
 if state!=last:emit(state);last=state
 time.sleep(30)
if shutil.disk_usage(ROOT).free<17_000_000_000:emit('insufficient_runtime_disk',free=shutil.disk_usage(ROOT).free);sys.exit(21)
import cv2,imageio_ffmpeg,pynvml,re,torch
from transformers import AutoProcessor
from transformers.video_utils import VideoMetadata
torch.set_num_threads(1)
manifest=json.loads((ROOT/'gate3_workload_manifest.json').read_text())
assert all(x['execution_authorized'] for x in manifest['planned_runs'])
sys.path.insert(0,'/home/nyu-data/cc4d_run/src')
from video_report.providers.media import LocalMedia
from video_report.providers.base import ModelRequest
from video_report.providers.vllm import choose_height
from video_report.config import VLLMProviderConfig
helper=pathlib.Path('/home/nyu-data/cc4d_run/src/video_report/providers/media.py')
pinned=json.loads((ROOT/'production_media_identity.json').read_text())
assert hashlib.sha256(helper.read_bytes()).hexdigest()==pinned['helper_sha256']
assert hashlib.sha256(pathlib.Path(imageio_ffmpeg.get_ffmpeg_exe()).read_bytes()).hexdigest()==pinned['ffmpeg_sha256']
processor=AutoProcessor.from_pretrained(MODEL,local_files_only=True)
media=LocalMedia(352,600); prepared={};work=[]
for plan in manifest['planned_runs']:
 source=pathlib.Path('/home/nyu-data/cc4d_run/runs_qwen32')/plan['source_run']
 raw=(source/'snapshot/requests.jsonl').read_bytes()
 qs=[json.loads(l) for l in raw.splitlines()]
 assert hashlib.sha256(json.dumps(qs,sort_keys=True).encode()).hexdigest()==plan['requests_sha256'];assert len(qs)==plan['calls']
 cfg=json.loads((source/'snapshot/config.json').read_text());opts=VLLMProviderConfig(**cfg['provider']['vllm'])
 assert (opts.frame_fps,opts.max_height,opts.min_height,opts.video_token_budget)==(2,352,64,230000)
 snap=OUT/plan['source_run']/'snapshot';snap.mkdir(parents=True,exist_ok=True)
 for name in ['requests.jsonl','config.json','reports.jsonl']:
  target=snap/name
  if target.exists():assert target.read_bytes()==(source/'snapshot'/name).read_bytes()
  else:shutil.copyfile(source/'snapshot'/name,target)
 for q in qs:
  req=ModelRequest.from_json(q);assert req.fps==2 and len(req.videos)==1
  height=choose_height(req,opts);v=req.videos[0]
  key=json.dumps([v.location,v.start_s,v.end_s,2,height])
  if key not in prepared:
   assert shutil.disk_usage(ROOT).free>=17_000_000_000
   clip=media.clip(v,2,height);cap=cv2.VideoCapture(str(clip))
   assert cap.isOpened();n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));fps=cap.get(cv2.CAP_PROP_FPS);cap.release();assert fps==2 and h==height and n>0
   prepared[key]=dict(path=str(clip),frames=n,height=h,width=w,sha256=hashlib.sha256(clip.read_bytes()).hexdigest())
  c=prepared[key];n,h,w=c['frames'],c['height'],c['width']
  meta=VideoMetadata(total_num_frames=n,fps=2,width=w,height=h,duration=n/2,video_backend='pyav',frames_indices=list(range(n)))
  msg=[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video'},{'type':'text','text':q['user']}]}]
  text=processor.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,enable_thinking=False)
  enc=processor(text=[text],videos=[torch.empty((n,3,h,w),dtype=torch.uint8,device='meta')],video_metadata=[meta],do_sample_frames=False,do_resize=True,cap_pixels_per_frame=False,size={'longest_edge':600000000,'shortest_edge':4096},input_data_format='channels_first',return_tensors='pt')
  count=len(enc['input_ids'][0]);assert count+q['generation']['max_output_tokens']<=262144
  work.append(dict(run=plan['source_run'],request=q,media=c,expected_input_tokens=count))
 emit('preflight_run_complete',run=plan['source_run'],calls=len(qs),unique_media=len(prepared))
(OUT/'prepared_workload.json').write_text(json.dumps(work,indent=2));emit('preflight_complete',calls=len(work),unique_media=len(prepared))
# All clips are retained: intentionally do not call LocalMedia.close().
for confirmation in range(2):
 assert not queue_busy() and queue_complete(QUEUE.read_text())
 is_idle,gpus=idle_gpus();assert is_idle, gpus
 if confirmation==0:time.sleep(5)
pynvml.nvmlInit();handles=[pynvml.nvmlDeviceGetHandleByIndex(i) for i in range(4)];peak=[0]*4;stop=threading.Event();sampling_errors=[]
def sample():
 while not stop.is_set():
  try:
   for i,h in enumerate(handles):peak[i]=max(peak[i],pynvml.nvmlDeviceGetMemoryInfo(h).used)
  except Exception as e:sampling_errors.append(str(e));stop.set();return
  stop.wait(.1)
sampler=threading.Thread(target=sample,daemon=True);sampler.start()
pkw={'max_frames':100000,'do_sample_frames':False,'cap_pixels_per_frame':False,'size':{'longest_edge':600000000,'shortest_edge':4096}}
cmd=[str(ENV/'bin/python'),'-m','vllm.entrypoints.openai.api_server','--model',str(MODEL),'--served-model-name',SERVED,'--host','127.0.0.1','--port',str(PORT),'--tensor-parallel-size','4','--max-model-len','262144','--gpu-memory-utilization','0.60','--max-num-seqs','1','--max-num-batched-tokens','8192','--enforce-eager','--skip-mm-profiling','--trust-request-mm-kwargs','--quantization','moe_wna16','--seed','20261103','--limit-mm-per-prompt',json.dumps({'image':0,'video':1}),'--media-io-kwargs',json.dumps({'video':{'video_backend':'opencv','fps':2,'num_frames':-1}}),'--mm-processor-kwargs',json.dumps(pkw)]
env=dict(os.environ,PYTORCH_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75',CUDA_VISIBLE_DEVICES='0,1,2,3',VLLM_USE_FLASHINFER_SAMPLER='0',VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES='4294967296',VLLM_CACHE_ROOT=str(OUT/'vllm_cache'),TRITON_CACHE_DIR=str(OUT/'triton_cache'),HF_HOME=str(OUT/'hf_cache'))
(OUT/'launch.json').write_text(json.dumps({'allocator_config':'expandable_segments:True,garbage_collection_threshold:0.75','argv':cmd,'chat_template_kwargs':{'enable_thinking':False},'kv_dtype':'auto/BF16','torch_threads':1,'peak_memory_method':'NVML device used memory sampled100ms; includes weights/KV/workspaces; excludes CPU memory'},indent=2));serverlog=(OUT/'server.log').open('ab');start=time.monotonic();server=subprocess.Popen(cmd,env=env,stdout=serverlog,stderr=subprocess.STDOUT,start_new_session=True);emit('server_started',pid=server.pid,argv=cmd);results=[];summary={}
try:
 while True:
  if server.poll() is not None:raise RuntimeError('Server exited during startup')
  if time.monotonic()-start>1200:raise TimeoutError('Startup timeout')
  try:
   with urllib.request.urlopen(BASE+'/models',timeout=5) as r:data=json.load(r)
   if any(m['id']==SERVED for m in data['data']):break
  except (OSError,urllib.error.URLError):pass
  time.sleep(5)
 emit('server_ready',load_s=time.monotonic()-start)
 for index,item in enumerate(work):
  assert not re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback',(OUT/'server.log').read_text(errors='replace')),'Server failure before call'
  q=item['request'];clip=pathlib.Path(item['media']['path']);runroot=OUT/item['run'];folder=runroot/'responses'/hashlib.sha256(q['call_id'].encode()).hexdigest()[:20];folder.mkdir(parents=True,exist_ok=True)
  if (folder/'result.json').exists():
   old=json.loads((folder/'result.json').read_text());assert old['passed'] and old['call_id']==q['call_id'];results.append(old);continue
  assert not (folder/'response.raw.txt').exists(),'Unvalidated response exists; refuse duplicate call'
  assert shutil.disk_usage(ROOT).free>=15_500_000_000
  raw=clip.read_bytes();assert hashlib.sha256(raw).hexdigest()==item['media']['sha256']
  body={'model':SERVED,'messages':[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video_url','video_url':{'url':'data:video/mp4;base64,'+base64.b64encode(raw).decode()}},{'type':'text','text':q['user']}]}],'chat_template_kwargs':{'enable_thinking':False},'mm_processor_kwargs':dict(pkw,do_resize=True),'temperature':q['generation']['temperature'],'max_tokens':q['generation']['max_output_tokens'],'response_format':{'type':'json_object'}}
  (folder/'request_audit.json').write_text(json.dumps(dict(source_request=q,media=item['media'],expected_input_tokens=item['expected_input_tokens'],chat_template_kwargs=body['chat_template_kwargs'],mm_processor_kwargs=body['mm_processor_kwargs']),indent=2))
  peak[:]=[pynvml.nvmlDeviceGetMemoryInfo(h).used for h in handles];t=time.monotonic();emit('call_started',index=index+1,total=len(work),run=item['run'],call_id=q['call_id'])
  req=urllib.request.Request(BASE+'/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=1200) as r:response=r.read()
  except urllib.error.HTTPError as e:
   (folder/'http_error.txt').write_bytes(e.read());raise
  (folder/'response.raw.txt').write_bytes(response);data=json.loads(response);(folder/'response.json').write_text(json.dumps(data,indent=2))
  checks=valid_response(data,q['field_ids']);usage=data.get('usage',{});passed=checks['finish_reason']=='stop' and checks['no_thinking'] and checks['valid_json'] and not checks['missing_ids'] and not checks['extra_ids'] and usage.get('prompt_tokens')==item['expected_input_tokens'] and not sampling_errors
  record=dict(run=item['run'],call_id=q['call_id'],report_id=q['report_id'],passed=passed,checks=checks,usage=usage,latency_s=time.monotonic()-t,peak_gpu_bytes=list(peak),index=index+1)
  (folder/'result.json').write_text(json.dumps(record,indent=2));results.append(record);emit('call_finished',**record)
  assert passed,('Call validation failed',record)
  log=(OUT/'server.log').read_text(errors='replace')
  assert not re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback',log),'Server memory/runtime failure; see log'
 summary=dict(status='completed',calls=len(results),results=results)
except BaseException as e:
 summary=dict(status='failed',error_type=type(e).__name__,error=str(e),calls=len(results),results=results);emit('gate3_failed',error=str(e),calls=len(results))
finally:
 # The new session/process group belongs exclusively to this supervisor.
 try:os.killpg(server.pid,signal.SIGTERM)
 except ProcessLookupError:pass
 try:server.wait(timeout=60)
 except subprocess.TimeoutExpired:pass
 try:os.killpg(server.pid,signal.SIGKILL)
 except ProcessLookupError:pass
 stop.set();sampler.join(timeout=2);serverlog.close();pynvml.nvmlShutdown();(OUT/'summary.json').write_text(json.dumps(summary,indent=2));emit('gate3_complete',status=summary['status'],calls=len(results))
sys.exit(0 if summary['status']=='completed' else 1)
