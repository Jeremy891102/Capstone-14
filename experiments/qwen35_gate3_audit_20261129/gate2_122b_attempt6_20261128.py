"""Gate2 only. Waits for successful attention queue completion and idle GPUs.
Never runs Gate3, changes video settings, deletes artifacts, or stops other jobs.
"""
import os
os.environ.update(PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
import pathlib,json,subprocess,time,hashlib,base64,urllib.request,urllib.error,threading,signal,sys,fcntl,shutil
if sys.flags.optimize:raise RuntimeError('Optimized Python disables guard asserts; refusing launch')
ROOT=pathlib.Path('/home/nyu-data/open_model_gates_20261125');MODEL=pathlib.Path('/home/nyu-data/models/Qwen3.5-122B-A10B-GPTQ-Int4');ENV=pathlib.Path('/home/nyu-data/envs/qwen35-122b-gate');OUT=ROOT/'qwen35_gate2_attempt6_20261128';QUEUE=pathlib.Path('/home/nyu-data/attn_pred_queue_20261125.log');PORT=8012;BASE=f'http://127.0.0.1:{PORT}/v1';SERVED='qwen35-122b-int4-gate';OUT.mkdir(exist_ok=True,parents=True)

def emit(event,**kw):
 r=dict(event=event,time_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw)
 with (OUT/'events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)

def valid_response(data,ids):
 choices=data.get('choices');choice=choices[0] if isinstance(choices,list) and choices and isinstance(choices[0],dict) else {};msg=choice.get('message');msg=msg if isinstance(msg,dict) else {};text=msg.get('content');text=text if isinstance(text,str) else '';reasons=[msg.get(k) for k in ['reasoning','reasoning_content'] if msg.get(k)]
 try:value=json.loads(text)
 except (ValueError,TypeError):value=None
 return dict(finish_reason=choice.get('finish_reason'),no_thinking=not reasons and '<think' not in text.lower() and '</think' not in text.lower(),valid_json=isinstance(value,dict),missing_ids=sorted(set(ids)-set(value)) if isinstance(value,dict) else list(ids),extra_ids=sorted(set(value)-set(ids)) if isinstance(value,dict) else [])
assert valid_response({'choices':[{'finish_reason':'stop','message':{'content':'{"x":true}'}}]},['x'])['no_thinking']
assert not valid_response({'choices':[{'finish_reason':'stop','message':{'content':'<think>bad</think>{"x":true}'}}]},['x'])['no_thinking']
assert valid_response({'choices':[{'finish_reason':'stop','message':{'content':'{}'}}]},['x'])['missing_ids']==['x']

lock=(OUT/'supervisor.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
if (OUT/'summary.json').exists():emit('already_finished',summary=json.loads((OUT/'summary.json').read_text()));sys.exit()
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
import cv2,imageio_ffmpeg,pynvml
pynvml.nvmlInit();handles=[pynvml.nvmlDeviceGetHandleByIndex(i) for i in range(4)];peak=[0]*4;stop=threading.Event();sampling_errors=[]
def sample():
 while not stop.is_set():
  try:
   for i,h in enumerate(handles):peak[i]=max(peak[i],pynvml.nvmlDeviceGetMemoryInfo(h).used)
  except Exception as error:
   sampling_errors.append(str(error));stop.set();return
  stop.wait(.1)
sampler=threading.Thread(target=sample,daemon=True);sampler.start()
cases=json.loads((ROOT/'cases.json').read_text());expected={r['case']:r['input_tokens'] for r in json.loads((ROOT/'cpu_gate1_counts.json').read_text()) if r['model']=='qwen35_int4'}
sys.path.insert(0,'/home/nyu-data/cc4d_run/src')
from video_report.providers.media import LocalMedia
from video_report.providers.base import VideoInput
media=ROOT/'qwen35_gate2'/'media';media.mkdir(exist_ok=True);prepared={};production_media=LocalMedia(352,600)
helper=pathlib.Path('/home/nyu-data/cc4d_run/src/video_report/providers/media.py');ffmpeg=pathlib.Path(imageio_ffmpeg.get_ffmpeg_exe());pinned=json.loads((ROOT/'production_media_identity.json').read_text())
assert hashlib.sha256(helper.read_bytes()).hexdigest()==pinned['helper_sha256'],'Production helper changed'
assert hashlib.sha256(ffmpeg.read_bytes()).hexdigest()==pinned['ffmpeg_sha256'],'Production ffmpeg changed'
for c in cases:
 label=c['case'].replace('/','_');q=c['request'];n=c['frames']
 if c['case']=='D':
  p=pathlib.Path('/home/nyu-data/Capstone-14/outputs/qwen32b_baseline_20261107/k1/media/a499d14758a82ea21ac42441e009b174c6b22cc23dfabf5a1123721d532872e1.mp4')
  assert hashlib.sha256(p.read_bytes()).hexdigest()=='835bb16cc1e43674e3fd37e23a19b17a104d12db366f7f6e07798f2f2f8eafd7'
 else:
  p=media/(label+'.mp4');receipt=p.with_suffix('.receipt.json');v=q['videos'][0];source=pathlib.Path(v['location'])
  source_sha=hashlib.sha256(source.read_bytes()).hexdigest();assert source_sha==pinned['sources'][str(source)],'Source dataset video changed'
  identity=dict(source_sha256=source_sha,video_input=v,fps=2,height=c['clip_height'],production_helper_sha256=hashlib.sha256(helper.read_bytes()).hexdigest(),ffmpeg_sha256=hashlib.sha256(ffmpeg.read_bytes()).hexdigest())
  if p.exists():
   assert receipt.exists(),'Unsealed clip; refuse reuse/overwrite'
   record=json.loads(receipt.read_text());assert record['identity']==identity and record['sha256']==hashlib.sha256(p.read_bytes()).hexdigest(),'Clip provenance mismatch'
  else:
   original=production_media.clip(VideoInput(**v),2,c['clip_height']);shutil.copyfile(original,p)
   receipt.write_text(json.dumps(dict(identity=identity,sha256=hashlib.sha256(p.read_bytes()).hexdigest()),indent=2))
 capture=cv2.VideoCapture(str(p));assert capture.isOpened(),str(p)
 shape=[int(capture.get(cv2.CAP_PROP_FRAME_COUNT)),int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))];fps=capture.get(cv2.CAP_PROP_FPS);capture.release()
 assert shape==[n,c['clip_height'],c['clip_width']] and fps==2,(label,shape,fps)
 prepared[c['case']]=p;emit('media_verified',case=c['case'],path=str(p),shape=shape,fps=fps,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
# No production_media.close(): user forbids deletion, including our retained temporary clips.
# Preparation can take time; repeat the entire queue/idle guard immediately before launch.
for confirmation in range(2):
 assert not queue_busy() and queue_complete(QUEUE.read_text()),'Queue restarted or not fully successful'
 is_idle,gpus=idle_gpus();assert is_idle,('GPUs became busy',gpus)
 if confirmation==0:time.sleep(5)
assert not sampling_errors, sampling_errors
pkw={'max_frames':100000,'do_sample_frames':False,'cap_pixels_per_frame':False,'size':{'longest_edge':600000000,'shortest_edge':4096}}
cmd=[str(ENV/'bin/python'),'-m','vllm.entrypoints.openai.api_server','--model',str(MODEL),'--served-model-name',SERVED,'--host','127.0.0.1','--port',str(PORT),'--tensor-parallel-size','4','--max-model-len','262144','--gpu-memory-utilization','0.60','--max-num-seqs','1','--max-num-batched-tokens','8192','--enforce-eager','--skip-mm-profiling','--trust-request-mm-kwargs','--quantization','moe_wna16','--seed','20261103','--limit-mm-per-prompt',json.dumps({'image':0,'video':1}),'--media-io-kwargs',json.dumps({'video':{'video_backend':'opencv','fps':2,'num_frames':-1}}),'--mm-processor-kwargs',json.dumps(pkw)]
env=dict(os.environ,PYTORCH_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75',CUDA_VISIBLE_DEVICES='0,1,2,3',VLLM_USE_FLASHINFER_SAMPLER='0',VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES='4294967296',VLLM_CACHE_ROOT=str(OUT/'vllm_cache'),TRITON_CACHE_DIR=str(OUT/'triton_cache'),HF_HOME=str(OUT/'hf_cache'))
(OUT/'launch.json').write_text(json.dumps({'allocator_config':'expandable_segments:True,garbage_collection_threshold:0.75','argv':cmd,'chat_template_kwargs':{'enable_thinking':False},'kv_dtype':'auto/BF16','torch_threads':1,'peak_memory_method':'NVML device used memory sampled100ms; includes weights/KV/workspaces; excludes CPU memory'},indent=2));serverlog=(OUT/'server.log').open('ab');start=time.monotonic();server=subprocess.Popen(cmd,env=env,stdout=serverlog,stderr=subprocess.STDOUT,start_new_session=True);emit('server_started',pid=server.pid,argv=cmd);results=[];summary={}
try:
 while True:
  if server.poll() is not None:raise RuntimeError('vLLM startup exited '+str(server.returncode))
  if time.monotonic()-start>1200:raise TimeoutError('vLLM startup timeout1200s')
  try:
   with urllib.request.urlopen(BASE+'/models',timeout=5) as r:models=json.load(r)
   if any(m['id']==SERVED for m in models['data']):break
  except (OSError,urllib.error.URLError):pass
  time.sleep(5)
 load_seconds=time.monotonic()-start;emit('server_ready',load_s=load_seconds,peak_gpu_bytes=list(peak));load_peak=list(peak)
 for label in ['D','A','B/C']:
  c=next(c for c in cases if c['case']==label);q=c['request'];folder=OUT/('case_'+label.replace('/','_'));folder.mkdir(exist_ok=True)
  if (folder/'response.json').exists():raise RuntimeError('Refuse to overwrite existing call response')
  raw=prepared[label].read_bytes();body={'model':SERVED,'messages':[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video_url','video_url':{'url':'data:video/mp4;base64,'+base64.b64encode(raw).decode()}},{'type':'text','text':q['user']}]}],'chat_template_kwargs':{'enable_thinking':False},'mm_processor_kwargs':dict(pkw,do_resize=c['do_resize']),'temperature':0,'max_tokens':2048 if label=='D' else 4096,'response_format':{'type':'json_object'}}
  audit={k:v for k,v in body.items() if k!='messages'};audit.update(call_id=q['call_id'],source_request=q,media_path=str(prepared[label]),media_sha256=hashlib.sha256(raw).hexdigest(),expected_prompt_tokens=expected[label]);(folder/'request_audit.json').write_text(json.dumps(audit,indent=2));peak[:]=[pynvml.nvmlDeviceGetMemoryInfo(h).used for h in handles];t=time.monotonic()
  req=urllib.request.Request(BASE+'/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=900) as r:response_bytes=r.read()
   (folder/'response.raw.txt').write_bytes(response_bytes);data=json.loads(response_bytes)
   if not isinstance(data,dict):raise ValueError('Response JSON is not an object')
  except (OSError,urllib.error.URLError,ValueError,TypeError) as error:
   failure=dict(case=label,call_id=q['call_id'],passed=False,latency_s=time.monotonic()-t,peak_gpu_bytes=list(peak),peak_gpu_GiB=[b/2**30 for b in peak],error_type=type(error).__name__,error=str(error))
   if isinstance(error,urllib.error.HTTPError):failure['http_error_body']=error.read().decode(errors='replace')
   (folder/'failed_result.json').write_text(json.dumps(failure,indent=2));results.append(failure);raise
  latency=time.monotonic()-t;(folder/'response.json').write_text(json.dumps(data,indent=2));checks=valid_response(data,q['field_ids']);usage=data.get('usage');usage=usage if isinstance(usage,dict) else {};passed=not sampling_errors and checks['finish_reason']=='stop' and checks['no_thinking'] and checks['valid_json'] and not checks['missing_ids'] and usage.get('prompt_tokens')==expected[label]
  record=dict(case=label,call_id=q['call_id'],passed=passed,latency_s=latency,peak_gpu_bytes=list(peak),peak_gpu_GiB=[b/2**30 for b in peak],usage=usage,expected_input_tokens=expected[label],checks=checks,memory_sampling_errors=list(sampling_errors));results.append(record);(folder/'result.json').write_text(json.dumps(record,indent=2));emit('case_finished',**record)
  if not passed:raise RuntimeError('Gate2 criteria failed for '+label)
 summary=dict(status='passed',results=results,load_s=load_seconds,load_peak_gpu_bytes=load_peak)
except Exception as e:
 summary=dict(status='failed',error_type=type(e).__name__,error=str(e),results=results,peak_gpu_bytes=list(peak));emit('gate2_failed',**summary)
finally:
 # Only terminate the server/process group created by THIS supervisor.
 if server.poll() is None:
  os.killpg(server.pid,signal.SIGTERM)
  try:server.wait(timeout=60)
  except subprocess.TimeoutExpired:emit('own_server_shutdown_pending',pid=server.pid)
 stop.set();sampler.join(timeout=2);serverlog.close();pynvml.nvmlShutdown();(OUT/'summary.json').write_text(json.dumps(summary,indent=2));emit('gate2_complete',summary=summary,gate3='not_started_requires_user_OK')
