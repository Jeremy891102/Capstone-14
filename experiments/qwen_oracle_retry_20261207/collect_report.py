"""Collect this single retry's immutable evidence and report its measured outcome."""
import subprocess,tarfile,json,hashlib,csv
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'qwen_oracle_single_20261207'
script='''from pathlib import Path
import json,sys,tarfile
r=Path('/home/nyu-data/qwen_oracle_retry_20261207');es=[json.loads(l) for l in (r/'events.jsonl').read_text().splitlines()];assert es[-1]['event']=='finished'
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as t:
 for name in ['identity.json','launch.json','request_audit.json','response.raw.txt','response.json','result.json','summary.json','events.jsonl','server.log','http_error.txt']:
  p=r/name
  if p.exists():t.add(p,arcname=name)
 t.add('/home/nyu-data/qwen_oracle_retry_20261207_driver.log',arcname='driver.log')
'''
with (HERE/'retry_evidence.tar.gz').open('xb') as f:subprocess.run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','nyu-data@132.196.14.114','python3 -'],input=script.encode(),stdout=f,check=True)
manifest=[];raw=HERE/'raw';raw.mkdir()
with tarfile.open(HERE/'retry_evidence.tar.gz') as t:
 for m in t:
  assert m.isfile() and len(Path(m.name).parts)==1
  data=t.extractfile(m).read();(raw/m.name).write_bytes(data);manifest.append({'path':'raw/'+m.name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
(HERE/'transfer_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');s=json.loads((raw/'summary.json').read_text());identity=json.loads((raw/'identity.json').read_text());launch=json.loads((raw/'launch.json').read_text());oldlaunch=json.loads((OLD/'raw/32B_full/launch.json').read_text());assert launch['argv']==oldlaunch['argv'];assert hashlib.sha256((HERE/'retry_one.py').read_bytes()).hexdigest()==launch['driver_sha256'];assert identity['cpu_expected_input_tokens']==70894
passed=s['status']=='passed';result=json.loads((raw/'result.json').read_text()) if (raw/'result.json').exists() else {};bad=s.get('oom_or_error_lines_before_shutdown',s.get('server_error_lines',[]))
if result:
 row={k:result[k] for k in ['report_id','latency_s','expected_input_tokens','tokens_match']};row.update(status=s['status'],input_tokens=result['usage']['prompt_tokens'],output_tokens=result['usage']['completion_tokens'],format_errors=json.dumps(result['format_errors']),oom_or_error_lines=len(bad),peak_gpu_GiB=json.dumps(result['peak_gpu_GiB']))
 with (HERE/'retry.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(row),lineterminator='\n');w.writeheader();w.writerow(row)
 verdict='以原設定、fresh server單獨重試通過，未觀察到OOM／格式錯誤或input tokens差異。' if passed else '原設定的單步重試未通過，已停止，未調參或自動續跑。'
 lines=[verdict,'', '- 模型：Qwen3-VL-32B-Instruct；步驟：`cc4d-15_29__step11`。','- 原argv逐項完全相同：TP4、gpu_memory_utilization0.85、max_model_len262144；未加入allocator override。僅cache/output改到新資料夾。','- 原prompt逐字保留，片段bytes/base64 SHA256一致；340幀、854×480（寬×高）、2fps，片段範圍196–365秒；temperature0、max_tokens8192、JSON object。','- fresh CPU input預檢70894。']
 if result:
  lines += [f"- 實際input {result['usage']['prompt_tokens']}，output {result['usage']['completion_tokens']} tokens；input符合預期：{result['tokens_match']}。",f"- 單次延遲{result['latency_s']:.2f}秒；載入{ s.get('load_s',0):.2f}秒另計；格式錯誤{len(result['format_errors'])}。",'- 請求期間NVML device used峰值（包含權重/KV/workspaces；100ms取樣）GiB：'+', '.join(f'{v:.2f}' for v in result['peak_gpu_GiB'])+'。']
 lines += [f"- 關機前OOM/error紀錄：{len(bad)}；server退出當下的即時idle檢查為{s.get('all_gpus_idle_after_shutdown')}，後續獨立複查已確認四GPU均0MiB／0%、無compute PID（post_shutdown_check.json）。",'- 原OOM與原始回應均保留，不覆寫。原批次停止報告見`../qwen_oracle_single_20261207/report.md`。','- 這次是fresh server的單一步驟，與先前連跑83步後的記憶體狀態不同；若單次通過，仍不能證明長序列的OOM問題已消除。未自行恢復951步或啟動122B正式批次。','- 證據：raw/identity.json、launch.json、request_audit.json、response.raw.txt、result.json、summary.json、server.log；轉移SHA256見transfer_manifest.json。']
 if bad:lines+=['','錯誤紀錄：','```',*bad[:8],'```']
 (HERE/'report.md').write_text('\n'.join(lines)+'\n');(HERE/'progress.md').write_text('使用者授權的單步重試已完成並停止server。狀態：'+s['status']+'。全批未續跑。\n')
 print(json.dumps({'status':s['status'],'result':result,'summary':s}))
