"""Read-only status of the single authorized Gate3 run."""
import json,subprocess
from pathlib import Path
SCRIPT=r'''
import json,pathlib,re,shutil,subprocess,time
root=pathlib.Path('/home/nyu-data/open_model_gates_20261125');out=root/'qwen35_gate3_resume_20261129'
events=[json.loads(l) for l in (out/'events.jsonl').read_text().splitlines()] if (out/'events.jsonl').exists() else []
finished=[e for e in events if e['event']=='call_finished'];last=events[-1] if events else {}
status={'time_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'supervisor_alive':pathlib.Path('/proc/2153157').exists(),'last_event':{k:v for k,v in last.items() if k in ['event','time_utc','index','total','run','call_id','status','calls','error','latency_s']},'new_calls_completed':{r:sum(e['run']==r for e in finished) for r in ['k32_fwd_k8','k32_fwd_kall']},'retained_calls':483,'calls_passed':all(e['passed'] for e in finished),'free_bytes':shutil.disk_usage(root).free}
if finished:status['latest_call']={k:v for k,v in finished[-1].items() if k in ['call_id','latency_s','usage','checks','peak_gpu_bytes']}
if (out/'summary.json').exists():
 s=json.loads((out/'summary.json').read_text());status['summary']={k:v for k,v in s.items() if k!='results'}
if (out/'server.log').exists():
 log=(out/'server.log').read_text(errors='replace');bad=[l for l in log.splitlines() if re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback|\bERROR\b',l)];status['server_error_lines']=bad[-5:]
if (out/'scoring.json').exists():status['scoring_ready']=True
status['gpus']=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader'],text=True).strip().splitlines()
print(json.dumps(status))
'''
cmd=['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -']
p=subprocess.run(cmd,input=SCRIPT,text=True,capture_output=True,check=True);state=json.loads(p.stdout);Path(__file__).with_name('gate3_latest_status.json').write_text(json.dumps(state,indent=2));print(json.dumps(state))
