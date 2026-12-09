"""Collect and deliver this current batched run; never restart failed GPU work."""
from pathlib import Path
import json,subprocess,time,sys,hashlib,re,csv
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1];BRANCH='codex/qwen-oracle-single-20261207'
def run(args,**kw):return subprocess.run(args,check=True,**kw)
def emit(event,**kw):
 row={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'event':event,**kw}
 with (HERE/'finish_events.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 print(json.dumps(row),flush=True)
def partial_report(summary):
 rows=[]
 for p in sorted((HERE/'batches').glob('*/responses/*/result.json')):
  d=json.loads(p.read_text());rows.append({'batch':p.parents[2].name,'report_id':d['report_id'],'input_tokens':d['usage']['prompt_tokens'],'expected_input_tokens':d['expected_input_tokens'],'latency_s':d['latency_s'],'format_errors':json.dumps(d['format_errors'])})
 (HERE/'results').mkdir(exist_ok=True)
 if rows:
  with (HERE/'results/partial_calls.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 lines=['32B分批推論觸發停止條件，已停止；完整32B951步仍未齊備，未發布完整指標。','',f"- 本次收到{len(rows)}個新回應；原203個乾淨步驟保留。",'- 終止位置：'+str(summary.get('active_batch')),'- 原因：'+str(summary.get('error')),f"- 已知最後OOM call是否完成補跑：{summary.get('known_oom_retry_executed',False)}。只有前746步全部成功才會跑該call。",'- 不調參、不自動重試；原始資料保存在batches/與controller/，transfer_manifest.json記錄SHA256。','- 122B951步已完成；完整結果保留於../qwen122_oracle_formal_20261207/report.md。']
 (HERE/'report.md').write_text('\n'.join(lines)+'\n')

def main():
 for attempt in range(150):
  if (HERE/'job.json').exists():break
  if (HERE/'launch_stopped.json').exists():raise RuntimeError((HERE/'launch_stopped.json').read_text())
  time.sleep(30)
 else:raise RuntimeError('No launch receipt after150 checks; no GPU retry')
 job=json.loads((HERE/'job.json').read_text());pid=int(job['pid']);emit('monitoring_existing_controller',pid=pid);missing=0;last_error=None
 script="from pathlib import Path;import json;r=Path('/home/nyu-data/qwen32_smallfirst_20261209');p=Path('/proc/PID/cmdline');alive=p.exists() and b'qwen32_smallfirst_20261209/controller.py' in p.read_bytes();print(json.dumps({'summary':json.loads((r/'summary.json').read_text()) if (r/'summary.json').exists() else None,'alive':alive}))".replace('PID',str(pid))
 for monitor_attempt in range(1920):
  try:
   p=run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=script,text=True,capture_output=True,timeout=30);state=json.loads(p.stdout)
  except (subprocess.SubprocessError,ValueError) as e:
   error=getattr(e,'stderr',None) or str(e)
   if error!=last_error:emit('waiting_connection',error=error);last_error=error
   time.sleep(45);continue
  if last_error:emit('connection_restored');last_error=None
  if state['summary'] is not None:break
  missing=0 if state['alive'] else missing+1
  if missing>=3:raise RuntimeError('Controller absent3 checks without summary; GPU work not restarted')
  time.sleep(45)
 else:raise RuntimeError('Monitor exceeded24h; GPU work not restarted')
 emit('inference_terminal',summary=state['summary']);time.sleep(2)
 run([sys.executable,str(HERE/'collect_assemble.py')])
 if state['summary']['status']=='completed':
  run([sys.executable,str(HERE/'analyze.py')]);a=json.loads((HERE/'results/analysis.json').read_text());assert a['Q1_n']==951 and a['Q2_n']==950;assert len(json.loads((HERE/'results/raw_index.json').read_text()))==1902
  old=json.loads((HERE.parent/'qwen122_oracle_formal_20261207/results/analysis.json').read_text());new={(r['condition'],r['metric']):r for r in a['metrics']}
  for r in old['metrics']:
   if r['condition'] not in ['122B_oracle','122B_k8','122B_kall','Argon_oracle'] or r['metric'] not in ['balanced_accuracy_all951','balanced_accuracy_no_order753','says_correct','Q2_exact_match']:continue
   for key in ['value_percent','ci_low','ci_high']:assert abs(new[r['condition'],r['metric']][key]-r[key])<1e-10
 else:partial_report(state['summary'])
 for n in ['transfer_manifest.json','assembly_manifest.json']:
  if not (HERE/n).exists():continue
  for row in json.loads((HERE/n).read_text()):assert hashlib.sha256((HERE/row.get('path',row.get('target'))).read_bytes()).hexdigest()==row['sha256']
 for p in HERE.rglob('*'):
  if not p.is_file() or p.suffix in ['.gz','.pyc'] or '__pycache__' in p.parts:continue
  assert not re.search(r'AIza[0-9A-Za-z_-]{30,}|sk-[0-9A-Za-z]{20,}|Bearer\s+[A-Za-z0-9_-]{20,}|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY',p.read_text(errors='ignore')),str(p)
 with (HERE/'progress.md').open('a') as f:f.write('\n本次分批controller終態：'+state['summary']['status']+'；raw/CSV/report已生成並SHA256驗證。原始已完成結果未修改，GPU錯誤沒有自動重試。\n')
 execution=json.loads((HERE/'execution.json').read_text());execution.update(state=state['summary']['status'],terminal_summary=state['summary']);(HERE/'execution.json').write_text(json.dumps(execution,indent=2)+'\n')
 assert run(['git','branch','--show-current'],cwd=REPO,text=True,capture_output=True).stdout.strip()==BRANCH
 run(['git','add','--','experiments/qwen_oracle_smallfirst_20261209',':!experiments/qwen_oracle_smallfirst_20261209/*.tar.gz'],cwd=REPO);run(['git','diff','--cached','--check','--','.',':!**/*.log'],cwd=REPO)
 run(['git','commit','--quiet','-m','results: deliver small-first32B oracle run and isolated large calls'],cwd=REPO);commit=run(['git','rev-parse','HEAD'],cwd=REPO,text=True,capture_output=True).stdout.strip();run(['git','push','origin',BRANCH],cwd=REPO)
 assert run(['git','ls-remote','origin','refs/heads/'+BRANCH],cwd=REPO,text=True,capture_output=True).stdout.split()[0]==commit
 status={'status':state['summary']['status'],'commit':commit,'remote_head_verified':True};(HERE/'finish_status.json').write_text(json.dumps(status,indent=2)+'\n');emit('delivered',**status)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  (HERE/'finish_status.json').write_text(json.dumps({'status':'stopped_in_delivery','error':repr(e)},indent=2)+'\n');emit('delivery_stopped',error=repr(e));raise
