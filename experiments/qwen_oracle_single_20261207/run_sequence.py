"""Two 10-step pilots must both pass before either full run starts."""
from pathlib import Path
import subprocess,json,time,os
ROOT=Path('/home/nyu-data/qwen_oracle_single_20261207')
plan=[('32B','pilot'),('122B','pilot'),('32B','full'),('122B','full')]
try:
 for _ in range(180):
  if all((ROOT/f'{m}_cpu_counts.json').exists() for m in ['32B','122B']):break
  time.sleep(5)
 else:raise RuntimeError('CPU preflight not completed within15min')
 for model,stage in plan:
  if stage=='full':
   for m in ['32B','122B']:
    s=json.loads((ROOT/(m+'_pilot')/'summary.json').read_text());assert s['status']=='completed' and s['new_calls']==10
  py='/home/nyu-data/envs/'+('vllm-cc4d' if model=='32B' else 'qwen35-122b-gate')+'/bin/python'
  print('START',model,stage,flush=True)
  subprocess.run([py,str(ROOT/'run_model.py'),model,stage],check=True)
  time.sleep(10)
 (ROOT/'sequence_complete.json').write_text(json.dumps({'status':'completed','plan':plan}))
except BaseException as e:
 (ROOT/'sequence_stopped.json').write_text(json.dumps({'status':'stopped','error':repr(e)}));raise
