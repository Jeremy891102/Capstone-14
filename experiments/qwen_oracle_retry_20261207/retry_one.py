"""One authorized fresh-server retry, same inference settings; no automatic continuation."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
import json,sys,subprocess,time,signal,re,hashlib,base64,urllib.request,urllib.error,threading,shutil
from pathlib import Path
OLD=Path('/home/nyu-data/qwen_oracle_single_20261207');OUT=Path('/home/nyu-data/qwen_oracle_retry_20261207');RID='cc4d-15_29__step11'
sys.path.insert(0,str(OLD))
from run_model import validate

def sha(data):return hashlib.sha256(data).hexdigest()
def write(name,value):
 with (OUT/name).open('x') as f:json.dump(value,f,indent=2)
def emit(event,**kw):
 row=dict(event=event,utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw)
 with (OUT/'events.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 print(json.dumps(row),flush=True)
def idle():
 rows=[list(map(int,l.split(','))) for l in subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True).splitlines()];compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip()
 return len(rows)==4 and not compute and all(u<=1 and m<=1024 for _,u,m in rows)
def bad_lines():return [l for l in (OUT/'server.log').read_text(errors='replace').splitlines() if re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback|\bERROR\b',l)]

def main():
 OUT.mkdir(exist_ok=False)
 assert shutil.disk_usage(OUT).free>=30_000_000_000,'Disk below30GB'
 assert idle(),'GPUs not idle'
 original=json.loads((OLD/'32B_full/responses'/RID/'request_audit.json').read_text());q=original['source_request'];media=original['media'];raw=Path(media['path']).read_bytes();assert sha(raw)==media['sha256'] and sha(base64.b64encode(raw))==media['argon_base64_sha256']
 assert original['temperature']==0 and original['max_tokens']==8192 and original['response_format']=={'type':'json_object'}
 assert original['expected_input_tokens']==70894
 import cv2,torch
 from transformers import AutoProcessor
 from transformers.video_utils import VideoMetadata
 cap=cv2.VideoCapture(media['path']);shape=[int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))];fps=cap.get(cv2.CAP_PROP_FPS);cap.release();assert shape==[340,480,854] and fps==2
 processor=AutoProcessor.from_pretrained('/home/nyu-data/models/Qwen3-VL-32B-Instruct',local_files_only=True);torch.set_num_threads(1)
 msg=[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video'},{'type':'text','text':q['user']}]}];txt=processor.apply_chat_template(msg,tokenize=False,add_generation_prompt=True);n,h,w=shape
 metadata=VideoMetadata(total_num_frames=n,fps=2,width=w,height=h,duration=n/2,video_backend='opencv',frames_indices=list(range(n)))
 enc=processor(text=[txt],videos=[torch.empty((n,3,h,w),dtype=torch.uint8,device='meta')],video_metadata=[metadata],do_sample_frames=False,do_resize=True,cap_pixels_per_frame=False,size={'longest_edge':600000000,'shortest_edge':4096},input_data_format='channels_first',return_tensors='pt');expected=len(enc['input_ids'][0]);assert expected==70894
 write('identity.json',dict(report_id=RID,original_request_audit_sha256=sha((OLD/'32B_full/responses'/RID/'request_audit.json').read_bytes()),media=media,shape=shape,fps=fps,system_sha256=sha(q['system'].encode()),user_sha256=sha(q['user'].encode()),cpu_expected_input_tokens=expected,grid_thw=enc['video_grid_thw'].tolist(),disk_free_bytes=shutil.disk_usage(OUT).free))
 launch=json.loads((OLD/'32B_full/launch.json').read_text());cmd=launch['argv'];assert cmd[cmd.index('--gpu-memory-utilization')+1]=='0.85' and cmd[cmd.index('--tensor-parallel-size')+1]=='4'
 assert not os.environ.get('PYTORCH_ALLOC_CONF') and not os.environ.get('PYTORCH_CUDA_ALLOC_CONF'),'Unexpected allocator override'
 env=dict(os.environ,CUDA_VISIBLE_DEVICES='0,1,2,3',VLLM_USE_FLASHINFER_SAMPLER='0',VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES='4294967296',VLLM_CACHE_ROOT=str(OUT/'vllm_cache'),TRITON_CACHE_DIR=str(OUT/'triton_cache'),HF_HOME=str(OUT/'hf_cache'))
 write('launch.json',dict(argv=cmd,argv_exactly_matches_original=True,cache_paths_changed_to_new_output_only=True,allocator_overrides=None,env={k:env[k] for k in ['CUDA_VISIBLE_DEVICES','VLLM_CACHE_ROOT','TRITON_CACHE_DIR','HF_HOME']},driver_sha256=sha(Path(__file__).read_bytes())))
 assert idle();log=(OUT/'server.log').open('xb');server=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);emit('server_started',pid=server.pid);start=time.monotonic();summary={};stop=threading.Event();peak=[0]*4;sampling_errors=[]
 import pynvml
 pynvml.nvmlInit();handles=[pynvml.nvmlDeviceGetHandleByIndex(i) for i in range(4)]
 def sample():
  while not stop.is_set():
   try:
    for i,handle in enumerate(handles):peak[i]=max(peak[i],pynvml.nvmlDeviceGetMemoryInfo(handle).used)
   except Exception as e:sampling_errors.append(repr(e));return
   stop.wait(.1)
 thread=threading.Thread(target=sample,daemon=True);thread.start()
 try:
  while True:
   if server.poll() is not None:raise RuntimeError('server exited during startup')
   if bad_lines():raise RuntimeError('server OOM/error during startup')
   if time.monotonic()-start>1500:raise TimeoutError('startup timeout')
   try:
    with urllib.request.urlopen('http://127.0.0.1:8023/v1/models',timeout=5) as r:data=json.load(r)
    if any(x['id']=='qwen3-vl-32b' for x in data['data']):break
   except (OSError,urllib.error.URLError):pass
   time.sleep(5)
  load_s=time.monotonic()-start;emit('server_ready',load_s=load_s)
  body={'model':'qwen3-vl-32b','messages':[{'role':'system','content':q['system']},{'role':'user','content':[{'type':'video_url','video_url':{'url':'data:video/mp4;base64,'+base64.b64encode(raw).decode()}},{'type':'text','text':q['user']}]}],'temperature':0,'max_tokens':8192,'response_format':{'type':'json_object'}}
  write('request_audit.json',original);peak[:]=[pynvml.nvmlDeviceGetMemoryInfo(h).used for h in handles];emit('call_started',report_id=RID,expected_input_tokens=expected);t=time.monotonic()
  req=urllib.request.Request('http://127.0.0.1:8023/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=1200) as r:response=r.read()
  except urllib.error.HTTPError as e:(OUT/'http_error.txt').write_bytes(e.read());raise
  (OUT/'response.raw.txt').write_bytes(response);data=json.loads(response);write('response.json',data);latency=time.monotonic()-t;errors=validate(data,q['field_ids']);actual=data.get('usage',{}).get('prompt_tokens');bad=bad_lines()
  result=dict(report_id=RID,latency_s=latency,usage=data.get('usage'),expected_input_tokens=expected,tokens_match=actual==expected,format_errors=errors,oom_or_error_lines_before_shutdown=bad,peak_gpu_bytes=list(peak),peak_gpu_GiB=[p/2**30 for p in peak],memory_sampling_errors=sampling_errors)
  write('result.json',result);emit('call_finished',**result)
  passed=actual==expected and not errors and not bad and not sampling_errors
  summary=dict(status='passed' if passed else 'stopped',load_s=load_s,**result,full_cohort_resumed=False,scope='one fresh-server retry only')
 except BaseException as e:
  summary=dict(status='stopped',error=repr(e),server_error_lines=bad_lines(),full_cohort_resumed=False);emit('stopped',**summary)
 finally:
  if server.poll() is None:
   os.killpg(server.pid,signal.SIGTERM)
   try:server.wait(timeout=45)
   except subprocess.TimeoutExpired:os.killpg(server.pid,signal.SIGKILL);server.wait(timeout=15)
  stop.set();thread.join(timeout=2);pynvml.nvmlShutdown();log.close();summary['all_gpus_idle_after_shutdown']=idle();write('summary.json',summary);emit('finished',**summary)
if __name__=='__main__':main()
