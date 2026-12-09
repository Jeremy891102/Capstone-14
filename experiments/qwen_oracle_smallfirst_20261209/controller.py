"""Sequential original-setting batches; known OOM call is strictly last."""
import os
os.environ.update(PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import json,subprocess,time,fcntl
from pathlib import Path
ROOT=Path('/home/nyu-data/qwen32_smallfirst_20261209');PY='/home/nyu-data/envs/vllm-cc4d/bin/python'
def emit(event,**kw):
 r=dict(event=event,utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw)
 with (ROOT/'controller_events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)
def gpu_state():
 rows=[list(map(int,l.split(','))) for l in subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True).splitlines()];compute=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).strip();return len(rows)==4 and not compute and all(u==0 and m==0 for _,u,m in rows),rows,compute
lock=(ROOT/'controller.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert not (ROOT/'summary.json').exists();plan=json.loads((ROOT/'plan.json').read_text());done=[];active=None;summary={}
try:
 for name in plan['order']:
  active=name;confirm=0
  for attempt in range(720):
   idle,rows,compute=gpu_state()
   if idle:confirm+=1
   else:confirm=0
   if confirm>=2:break
   if attempt==0 or attempt%60==0:emit('waiting_clean_gpu',next_batch=name,gpus=rows,compute=compute)
   time.sleep(5)
  else:raise RuntimeError('GPU not fully released within1hour; no other processes stopped')
  emit('batch_started',batch=name,calls=len(plan['batches'][name]),gpus_before=rows)
  subprocess.run([PY,str(ROOT/'batch_driver.py'),'32B','full',name],check=True)
  s=json.loads((ROOT/name/'summary.json').read_text());assert s['status']=='completed' and s['new_calls']==len(plan['batches'][name]);actual={p.parent.name for p in (ROOT/name/'responses').glob('*/response.json')};assert actual==set(plan['batches'][name]);done.append(name);emit('batch_completed',batch=name,new_calls_completed=sum(len(plan['batches'][n]) for n in done))
  time.sleep(5)
 summary={'status':'completed','new_calls':748,'retained_calls':203,'unique_cohort_steps':951,'completed_batches':done,'known_oom_retry_was_last':done[-2:]==plan['final_retry_batches']}
except BaseException as e:
 summary={'status':'stopped','error':repr(e),'active_batch':active,'completed_batches':done,'completed_batch_calls':sum(len(plan['batches'][n]) for n in done),'known_oom_retry_executed':all(n in done for n in plan['final_retry_batches'])};emit('stopped',**summary)
finally:
 idle,rows,compute=gpu_state();summary.update(all_gpu_idle_after=idle,gpus_after=rows,compute_after=compute)
 with (ROOT/'summary.json').open('x') as f:json.dump(summary,f,indent=2)
 emit('finished',**summary)
