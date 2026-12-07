"""Finish this authorized run: collect, analyze, validate, commit and push only on success."""
import json,subprocess,time,sys,re,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1]
BRANCH='codex/qwen-oracle-single-20261207'
def emit(event,**kw):
 row={'event':event,'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw}
 with (HERE/'finish_events.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 print(json.dumps(row),flush=True)
def run(args,**kw):return subprocess.run(args,check=True,**kw)
try:
 assert not (HERE/'finish_status.json').exists()
 script="from pathlib import Path;import json;r=Path('/home/nyu-data/qwen_oracle_single_20261207');print(json.dumps({'complete':(r/'sequence_complete.json').exists(),'stopped':json.loads((r/'sequence_stopped.json').read_text()) if (r/'sequence_stopped.json').exists() else None}))"
 while True:
  try:
   p=run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=script,text=True,capture_output=True,timeout=30);state=json.loads(p.stdout)
  except (subprocess.SubprocessError,ValueError) as e:
   emit('status_temporarily_unavailable',error=str(e));time.sleep(45);continue
  if state['stopped']:raise RuntimeError('Inference stopped: '+json.dumps(state['stopped']))
  if state['complete']:break
  time.sleep(45)
 emit('inference_completed')
 run([sys.executable,str(HERE/'collect.py'),'final'])
 run([sys.executable,str(HERE/'analyze.py')])
 run([sys.executable,'-m','unittest','test_validation','test_bootstrap'],cwd=HERE)
 result=json.loads((HERE/'results/analysis.json').read_text());assert result['Q1_n']==951 and result['Q2_n']==950
 assert result['run_status']['32B']['new_calls']==951 and result['run_status']['122B']['new_calls']==851
 assert len(json.loads((HERE/'results/raw_index.json').read_text()))==1902
 for p in HERE.rglob('*'):
  if not p.is_file() or p.suffix in ['.gz','.pyc'] or '__pycache__' in p.parts:continue
  assert not re.search(r'AIza[0-9A-Za-z_-]{30,}|sk-[0-9A-Za-z]{20,}|Bearer\s+[A-Za-z0-9_-]{20,}|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY',p.read_text(errors='ignore')),('credential pattern',str(p))
 with (HERE/'progress.md').open('a') as f:f.write('\n兩模型951步完成；正式raw與試跑logs已回存，2000次共用錄影bootstrap、配對差異、Q1/Q2、舊prompt比較完成；新單元測試通過。詳見report.md及results/analysis.json。\n')
 plan=HERE/'task_plan.md';text=plan.read_text().replace('[進行中]','[完成]').replace('[待做]','[完成]');plan.write_text(text)
 assert run(['git','branch','--show-current'],cwd=REPO,text=True,capture_output=True).stdout.strip()==BRANCH
 run(['git','add','--','experiments/qwen_oracle_single_20261207',':!experiments/qwen_oracle_single_20261207/*.tar.gz'],cwd=REPO)
 # Preserve original terminal whitespace in sealed server logs.
 run(['git','diff','--cached','--check','--','.',':!**/server.log'],cwd=REPO)
 run(['git','commit','--quiet','-m','results: complete matched 951-step Qwen single-step oracle comparison'],cwd=REPO)
 commit=run(['git','rev-parse','HEAD'],cwd=REPO,text=True,capture_output=True).stdout.strip()
 run(['git','push','-u','origin',BRANCH],cwd=REPO)
 remote=run(['git','ls-remote','origin','refs/heads/'+BRANCH],cwd=REPO,text=True,capture_output=True).stdout.split()[0];assert remote==commit
 status={'status':'completed','commit':commit,'remote_head_verified':True};(HERE/'finish_status.json').write_text(json.dumps(status,indent=2)+'\n');emit('finished',**status)
except BaseException as e:
 status={'status':'stopped','error':repr(e)}
 with (HERE/'finish_status.json').open('x') as f:json.dump(status,f,indent=2)
 emit('stopped',**status);raise
