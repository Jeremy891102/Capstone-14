"""Complete the authorized joint report after this single32B continuation terminates."""
import json,subprocess,time,sys,re,csv,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1];BRANCH='codex/qwen-oracle-single-20261207'
def emit(event,**kw):
 r={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'event':event,**kw}
 with (HERE/'finish_events_attempt2.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 print(json.dumps(r),flush=True)
def run(args,**kw):return subprocess.run(args,check=True,**kw)
def partial_report():
 summary=json.loads((HERE/'resume32/summary.json').read_text());files=sorted((HERE/'resume32/responses').glob('*/result.json'));rows=[json.loads(p.read_text()) for p in files]
 lines=['32B續跑再次依停止條件停止；完整32B951步及三模型聯合oracle分析尚未完成。','',f'- 本次收到{len(rows)}/857個新回應；此前乾淨94步保留不變。','- 停止原因：'+str(summary.get('error')),'- 122B951步已完成：Q1 BA54.01%、無Order55.12%、答做對90.96%；完整結果見../qwen122_oracle_formal_20261207/report.md。','- 本次原始回應、request/result、server/launch logs已回存resume32/；未自行重試、調參、修改既有結果或重啟122B。']
 (HERE/'report.md').write_text('\n'.join(lines)+'\n');(HERE/'results').mkdir(exist_ok=True)
 if rows:
  with (HERE/'results/partial_calls.csv').open('w') as f:
   cs=[{'report_id':r['report_id'],'input_tokens':r['usage']['prompt_tokens'],'expected_input_tokens':r['expected_input_tokens'],'latency_s':r['latency_s'],'format_errors':json.dumps(r['format_errors'])} for r in rows];w=csv.DictWriter(f,fieldnames=list(cs[0]),lineterminator='\n');w.writeheader();w.writerows(cs)

def main():
 while not (HERE/'job.json').exists():
  if (HERE/'start_stopped_attempt2.json').exists():raise RuntimeError((HERE/'start_stopped_attempt2.json').read_text())
  time.sleep(30)
 job=json.loads((HERE/'job.json').read_text());emit('monitoring_existing_job',job=job);pid=int(job['pid']);misses=0;last_error=None
 script="from pathlib import Path;import json;r=Path('/home/nyu-data/qwen_oracle_single_20261207/32B_resume_20261208');p=Path('/proc/PID/cmdline');alive=p.exists() and b'run_32b_resume.py' in p.read_bytes();print(json.dumps({'summary':json.loads((r/'summary.json').read_text()) if (r/'summary.json').exists() else None,'supervisor_alive':alive}))".replace('PID',str(pid))
 while True:
  try:
   p=run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=script,text=True,capture_output=True,timeout=30);state=json.loads(p.stdout)
  except (subprocess.SubprocessError,ValueError) as e:
   error=getattr(e,'stderr',None) or str(e)
   if error!=last_error:emit('waiting_connection',error=error);last_error=error
   time.sleep(45);continue
  if last_error:emit('connection_restored');last_error=None
  if state['summary'] is not None:break
  misses=0 if state['supervisor_alive'] else misses+1
  if misses>=3:raise RuntimeError('Supervisor absent3 checks without summary; will not restart inference')
  time.sleep(45)
 emit('inference_terminal',summary=state['summary']);time.sleep(2)
 run([sys.executable,str(HERE/'collect_assemble.py')])
 if state['summary']['status']=='completed':
  run([sys.executable,str(HERE/'analyze.py')])
  result=json.loads((HERE/'results/analysis.json').read_text());assert result['n_bool']==951 if 'n_bool' in result else result['Q1_n']==951
  assert len(json.loads((HERE/'results/raw_index.json').read_text()))==1902
  # Adding32B must not change any already-delivered122B point estimate or CI.
  old=json.loads((HERE.parent/'qwen122_oracle_formal_20261207/results/analysis.json').read_text());new={(r['condition'],r['metric']):r for r in result['metrics']}
  for r in old['metrics']:
   if r['condition'] not in ['122B_oracle','122B_k8','122B_kall','Argon_oracle'] or r['metric'] not in ['balanced_accuracy_all951','balanced_accuracy_no_order753','says_correct','Q2_exact_match']:continue
   s=new[r['condition'],r['metric']]
   for key in ['value_percent','ci_low','ci_high']:assert abs(s[key]-r[key])<1e-10,(r['condition'],r['metric'],key)
 else:partial_report()
 for name in ['transfer_manifest.json','assembly_manifest.json']:
  if not (HERE/name).exists():continue
  for row in json.loads((HERE/name).read_text()):
   p=HERE/row.get('path',row.get('target'));assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
 for p in HERE.rglob('*'):
  if not p.is_file() or p.suffix in ['.gz','.pyc'] or '__pycache__' in p.parts:continue
  assert not re.search(r'AIza[0-9A-Za-z_-]{30,}|sk-[0-9A-Za-z]{20,}|Bearer\s+[A-Za-z0-9_-]{20,}|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY',p.read_text(errors='ignore')),str(p)
 with (HERE/'progress.md').open('a') as f:f.write('\n32B本次續跑終態：'+state['summary']['status']+'；raw及報告已回存。未變更既有結果、未刪檔或下載權重。\n')
 assert run(['git','branch','--show-current'],cwd=REPO,text=True,capture_output=True).stdout.strip()==BRANCH
 run(['git','add','--','experiments/qwen_oracle_final_20261208',':!experiments/qwen_oracle_final_20261208/*.tar.gz'],cwd=REPO);run(['git','diff','--cached','--check','--','.',':!**/*.log'],cwd=REPO)
 run(['git','commit','--quiet','-m','results: deliver the continued32B oracle and joint comparison'],cwd=REPO)
 commit=run(['git','rev-parse','HEAD'],cwd=REPO,text=True,capture_output=True).stdout.strip();run(['git','push','origin',BRANCH],cwd=REPO)
 remote=run(['git','ls-remote','origin','refs/heads/'+BRANCH],cwd=REPO,text=True,capture_output=True).stdout.split()[0];assert remote==commit
 status={'status':state['summary']['status'],'commit':commit,'remote_head_verified':True};(HERE/'finish_status_attempt2.json').write_text(json.dumps(status,indent=2)+'\n');emit('delivered',**status)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  (HERE/'finish_status_attempt2.json').write_text(json.dumps({'status':'stopped_in_delivery','error':repr(e)},indent=2)+'\n');emit('delivery_stopped',error=repr(e));raise
