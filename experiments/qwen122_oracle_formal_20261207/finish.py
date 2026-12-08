"""Finish this existing122B job when readable; never restart inference or the VM."""
import json,subprocess,time,sys,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1];BRANCH='codex/qwen-oracle-single-20261207'
def emit(event,**kw):
 row={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'event':event,**kw}
 with (HERE/'finish_events.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 print(json.dumps(row),flush=True)
def run(args,**kw):return subprocess.run(args,check=True,**kw)
def stopped_report(summary):
 raw=HERE/'raw';counts={phase:len(list((raw/phase/'responses').glob('*/response.json'))) for phase in ['full','pilot','reused_F']}
 log=(raw/'full/server.log').read_text(errors='replace') if (raw/'full/server.log').exists() else '';oom=[l for l in log.splitlines() if re.search(r'\bOOM\b|CUDA out of memory|OutOfMemoryError',l)]
 lines=['122B正式推論已依停止條件停止，尚無可替代論文的完整951步結果。','',f"- 正式回應{counts['full']}/841，另有試跑{counts['pilot']}與可重用F{counts['reused_F']}。",'- 停止原因：'+str(summary.get('error')),'- OOM紀錄數：'+str(len(oom)),'- 原始回應及request/result、server/launch logs已回存raw/；完整bootstrap未執行，未自行調參或續跑。','- 32B未啟動，既有結果未修改。']
 (HERE/'report.md').write_text('\n'.join(lines)+'\n');(HERE/'results').mkdir(exist_ok=True);(HERE/'results/stopped_summary.json').write_text(json.dumps({'status':'stopped','summary':summary,'counts':counts,'oom_lines':oom},indent=2)+'\n')
def main():
 assert not (HERE/'finish_status.json').exists()
 script="from pathlib import Path;import json;r=Path('/home/nyu-data/qwen_oracle_single_20261207/122B_full');p=Path('/proc/2851458/cmdline');alive=p.exists() and b'run_model.py' in p.read_bytes();print(json.dumps({'summary':json.loads((r/'summary.json').read_text()) if (r/'summary.json').exists() else None,'supervisor_alive':alive}))"
 misses=0;last_error=None
 while True:
  try:
   p=run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=script,text=True,capture_output=True,timeout=30);state=json.loads(p.stdout)
  except (subprocess.SubprocessError,ValueError) as e:
   error=getattr(e,'stderr',None) or str(e)
   if error!=last_error:emit('remote_unreachable',error=error);last_error=error
   time.sleep(45);continue
  if last_error:emit('connection_restored');last_error=None
  if state['summary'] is not None:break
  misses=0 if state['supervisor_alive'] else misses+1
  if misses>=3:raise RuntimeError('Supervisor absent on3 read-only checks, with no summary; no automatic restart')
  time.sleep(45)
 emit('inference_terminal',summary=state['summary']);time.sleep(2)
 run([sys.executable,str(HERE/'collect.py')])
 if state['summary']['status']=='completed':run([sys.executable,str(HERE/'analyze.py')])
 else:stopped_report(state['summary'])
 for p in HERE.rglob('*'):
  if not p.is_file() or p.suffix in ['.gz','.pyc'] or '__pycache__' in p.parts:continue
  assert not re.search(r'AIza[0-9A-Za-z_-]{30,}|sk-[0-9A-Za-z]{20,}|Bearer\s+[A-Za-z0-9_-]{20,}|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY',p.read_text(errors='ignore')),str(p)
 assert run(['git','branch','--show-current'],cwd=REPO,text=True,capture_output=True).stdout.strip()==BRANCH
 with (HERE/'progress.md').open('a') as f:f.write('\n已回存122B原始資料；終態：'+state['summary']['status']+'。report.md及results/已生成；32B未啟動。\n')
 run(['git','add','--','experiments/qwen122_oracle_formal_20261207',':!experiments/qwen122_oracle_formal_20261207/*.tar.gz'],cwd=REPO)
 run(['git','diff','--cached','--check','--','.',':!**/*.log'],cwd=REPO)
 run(['git','commit','--quiet','-m','results: deliver the 122B matched single-step oracle run'],cwd=REPO)
 commit=run(['git','rev-parse','HEAD'],cwd=REPO,text=True,capture_output=True).stdout.strip();run(['git','push','origin',BRANCH],cwd=REPO)
 remote=run(['git','ls-remote','origin','refs/heads/'+BRANCH],cwd=REPO,text=True,capture_output=True).stdout.split()[0];assert remote==commit
 status={'status':state['summary']['status'],'commit':commit,'remote_head_verified':True};(HERE/'finish_status.json').write_text(json.dumps(status,indent=2)+'\n');emit('delivered',**status)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  (HERE/'finish_status.json').write_text(json.dumps({'status':'stopped_in_delivery','error':repr(e)},indent=2)+'\n');emit('delivery_stopped',error=repr(e));raise
