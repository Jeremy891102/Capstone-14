"""Finite completion monitor: no model calls, retries only read-only SSH checks.
After the authorized sweep completes, collect evidence, analyze and push results.
No deletion, package installs, weight downloads, or model-call retries.
"""
import hashlib,json,os,pathlib,re,subprocess,sys,tarfile,time,shlex
ROOT=pathlib.Path(__file__).resolve().parent
REPO=ROOT.parents[1]
REMOTE='/home/nyu-data/qwen35_122b_hdepic_ksweep_20261130'
HOST='nyu-data@132.196.14.114'
SSH=['ssh','-i',str(pathlib.Path.home()/'.ssh/nyu_data_key'),'-o','BatchMode=yes','-o','ConnectTimeout=10',HOST]
PYTHON='/Users/jeremy/Documents/Codex/2026-10-06/git/work/baseline-report-env/bin/python'
BRANCH='codex/qwen35-122b-hdepic-ksweep'

def emit(event,**kwargs):
 r=dict(event=event,utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kwargs)
 with (ROOT/'completion_events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)

def extract_without_overwrite(archive):
 with tarfile.open(archive,'r:gz') as tf:
  for member in tf:
   rel=pathlib.PurePosixPath(member.name)
   if rel.is_absolute() or '..' in rel.parts or member.issym() or member.islnk():raise ValueError('Unsafe evidence archive member')
   target=ROOT.joinpath(*rel.parts)
   if member.isdir():target.mkdir(parents=True,exist_ok=True);continue
   if not member.isfile():raise ValueError('Non-file evidence member')
   data=tf.extractfile(member).read()
   if target.exists():
    if target.read_bytes()!=data:raise ValueError('Existing evidence differs: '+str(target))
   else:
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write(data)

def main():
 assert subprocess.check_output(['git','branch','--show-current'],cwd=REPO,text=True).strip()==BRANCH
 pid=json.loads((ROOT/'full_launch_receipt.json').read_text())['supervisor_pid']
 code="import json,pathlib; p=pathlib.Path("+repr(REMOTE+'/full/summary.json')+"); process=pathlib.Path('/proc/"+str(pid)+"/cmdline'); print(json.dumps({k:v for k,v in json.loads(p.read_text()).items() if k!='records'}) if p.exists() else ('RUNNING' if process.exists() and b'run_full.py' in process.read_bytes() else json.dumps(dict(status='stopped',error='Supervisor absent without summary; review required'))))"
 probe='python3 -c '+shlex.quote(code)
 last=None
 while True:
  try:
   result=subprocess.run(SSH+[probe],capture_output=True,text=True,timeout=30)
   if result.returncode:raise RuntimeError(result.stderr.strip())
   state=result.stdout.strip()
  except (OSError,RuntimeError,subprocess.TimeoutExpired) as error:
   state='SSH_UNAVAILABLE'
   if state!=last:emit('ssh_unavailable',error=str(error));last=state
   time.sleep(30);continue
  if state=='RUNNING':
   if state!=last:emit('sweep_running');last=state
   time.sleep(30);continue
  summary=json.loads(state);emit('remote_summary',summary=summary)
  break
 archive=ROOT/'full_evidence.tar.gz'
 command="tar --exclude=full/triton_cache --exclude=full/vllm_cache --exclude=full/hf_cache -C "+REMOTE+" -czf - full preflight.json pilot_estimate_v2.json full_supervisor.log"
 # Archive is retained even on transfer failure; no destructive cleanup/retry.
 with archive.open('xb') as dest:
  subprocess.run(SSH+[command],stdout=dest,check=True)
 extract_without_overwrite(archive)
 if summary['status']!='completed':
  (ROOT/'completion_stop.json').write_text(json.dumps(summary,indent=2))
  (ROOT/'report.md').write_text('# Qwen3.5-122B HD-EPIC k-sweep（已停止，未完成）\n\n結論：正式掃描觸發停止條件，尚不能回答完整k-sweep研究問題。\n\n'+json.dumps(summary,ensure_ascii=False,indent=2)+'\n\n原始回應與server logs已取回；不自動重試模型呼叫，需先覆核。37個pilot成功calls保留。\n')
  subprocess.run(['git','add',str(ROOT.relative_to(REPO))],cwd=REPO,check=True)
  subprocess.run(['git','commit','-m','research: preserve stopped HD-EPIC sweep evidence for review'],cwd=REPO,check=True)
  subprocess.run(['git','push','origin',BRANCH],cwd=REPO,check=True)
  emit('stopped_requires_review');return 2
 for condition in ['pilot','full']:
  log=(ROOT/condition/'server.log').read_text(errors='replace')
  if re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback|\bERROR\b',log):raise RuntimeError(condition+' server log failed strict audit')
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',MPLCONFIGDIR=str(ROOT/'completion_runtime/matplotlib_cache'))
 subprocess.run([PYTHON,'-B',str(ROOT/'analyze.py')],env=env,cwd=REPO,check=True)
 assert (ROOT/'report.md').exists() and (ROOT/'accuracy_and_video_gain.png').exists()
 receipt=dict(status='analysis_verified',archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),pilot_calls=37,total_calls=6862)
 (ROOT/'completion_receipt.json').write_text(json.dumps(receipt,indent=2))
 assert subprocess.check_output(['git','branch','--show-current'],cwd=REPO,text=True).strip()==BRANCH
 subprocess.run(['git','add',str(ROOT.relative_to(REPO))],cwd=REPO,check=True)
 subprocess.run(['git','diff','--cached','--check','--','*.py','*.md','*.json','*.jsonl','*.csv','*.gitignore'],cwd=REPO,check=True,stdout=subprocess.DEVNULL)
 subprocess.run(['git','commit','-m','research: report paired Qwen3.5-122B HD-EPIC video and no-video sweep'],cwd=REPO,check=True)
 subprocess.run(['git','push','origin',BRANCH],cwd=REPO,check=True)
 emit('completed_and_pushed',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip())
 return 0
if __name__=='__main__':
 try:sys.exit(main())
 except Exception as error:emit('completion_failed',error_type=type(error).__name__,error=str(error));raise
