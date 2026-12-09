"""Read-only collection and exact951-step assembly; preserve all source bytes."""
from pathlib import Path
import json,subprocess,tarfile,hashlib,time
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'qwen_oracle_single_20261207';PREV=HERE.parent/'qwen_oracle_final_20261208';RETRY=HERE.parent/'qwen_oracle_retry_20261207';DONE122=HERE.parent/'qwen122_oracle_formal_20261207'
script=r'''from pathlib import Path
import json,tarfile,sys
r=Path('/home/nyu-data/qwen32_smallfirst_20261209');assert (r/'summary.json').exists();plan=json.loads((r/'plan.json').read_text())
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as t:
 for n in ['summary.json','controller_events.jsonl','launch_audit.json','job.json','supervisor.log','plan.json']:
  if (r/n).exists():t.add(r/n,arcname='controller/'+n)
 for batch in plan['order']:
  source=r/batch
  if not source.exists():continue
  for n in ['summary.json','launch.json','events.jsonl','server.log']:
   if (source/n).exists():t.add(source/n,arcname='batches/'+batch+'/'+n)
  for p in sorted((source/'responses').rglob('*')):
   if p.is_file():t.add(p,arcname='batches/'+batch+'/'+str(p.relative_to(source)))
'''

def main():
 for attempt in range(1,81):
  archive=HERE/('evidence_attempt'+str(attempt)+'.tar.gz')
  with archive.open('xb') as f:r=subprocess.run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=script.encode(),stdout=f,stderr=subprocess.PIPE)
  if r.returncode==0:break
  if r.returncode!=255 or b'Permission denied' in r.stderr or b'HOST IDENTIFICATION' in r.stderr:raise RuntimeError(r.stderr.decode(errors='replace'))
  print('Read-only transfer awaiting SSH; failed archive preserved',attempt,flush=True);time.sleep(45)
 else:raise RuntimeError('SSH unavailable for evidence transfer; inference not restarted')
 transfers=[]
 with tarfile.open(archive) as t:
  for m in t:
   assert m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
   data=t.extractfile(m).read();p=HERE/m.name;p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb') as f:f.write(data)
   transfers.append({'path':m.name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
 (HERE/'transfer_manifest.json').write_text(json.dumps(transfers,indent=2)+'\n');summary=json.loads((HERE/'controller/summary.json').read_text())
 if summary['status']!='completed':return False
 assert summary['new_calls']==748 and summary['unique_cohort_steps']==951 and summary['known_oom_retry_was_last']
 plan=json.loads((HERE/'plan.json').read_text());manifest=[]
 def copy(source,target):
  assert not target.exists();data=source.read_bytes();target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);manifest.append({'target':str(target.relative_to(HERE)),'source':str(source),'sha256':hashlib.sha256(data).hexdigest()})
 def folder(source,target):
  for p in sorted(source.rglob('*')):
   if p.is_file():copy(p,target/p.relative_to(source))
 kept=set()
 for record in json.loads((HERE/'retention_audit.json').read_text())['retained']:
  rid=record['report_id'];assert rid not in kept;kept.add(rid);target=HERE/'raw'/('32B_pilot' if record['source_phase']=='pilot' else '32B_full')/'responses'/rid
  for n,digest in record['sha256'].items():
   p=Path(record['local_dir'])/n;assert hashlib.sha256(p.read_bytes()).hexdigest()==digest;copy(p,target/n)
 assert len(kept)==203
 for batch in plan['order']:
  source=HERE/'batches'/batch;s=json.loads((source/'summary.json').read_text());assert s['status']=='completed' and s['new_calls']==len(plan['batches'][batch]);ids={p.parent.name for p in (source/'responses').glob('*/response.json')};assert ids==set(plan['batches'][batch]) and not ids&kept;kept|=ids;folder(source/'responses',HERE/'raw/32B_full/responses')
 assert len(kept)==951
 for n in ['summary.json','pilot.json','launch.json','events.jsonl','server.log']:copy(OLD/'raw/32B_pilot'/n,HERE/'raw/32B_pilot'/n)
 copy(HERE/'batches/small_01/launch.json',HERE/'raw/32B_full/launch.json')
 (HERE/'raw/32B_full/summary.json').write_text(json.dumps({'status':'completed','assembly_only':True,'nonpilot_calls':941,'retained_nonpilot':193,'new_batched_calls':748,'all_original_batch_logs':'../../batches','known_oom_call_was_retried_last':True},indent=2)+'\n')
 for label,source,rid in [('first',OLD/'raw/32B_full','cc4d-15_29__step11'),('second',PREV/'resume32','cc4d-18_101__step12')]:
  for n in ['summary.json','events.jsonl','server.log']:copy(source/n,HERE/'provenance'/('32B_'+label+'_stop')/n)
  folder(source/'responses'/rid,HERE/'provenance'/('32B_'+label+'_stop')/'excluded_oom_response')
 folder(HERE.parent/'qwen_oracle_batched_20261209/batches/batch_01',HERE/'provenance/32B_third_stop_batch')
 folder(RETRY/'raw',HERE/'provenance/32B_clean_first_retry');copy(RETRY/'post_shutdown_check.json',HERE/'provenance/32B_clean_first_retry/post_shutdown_check.json')
 folder(DONE122/'raw/full',HERE/'raw/122B_full');folder(DONE122/'raw/pilot',HERE/'raw/122B_pilot')
 for p in (DONE122/'raw/reused_F/responses').iterdir():
  if p.is_dir():folder(p,HERE/'raw/reused_122B'/p.name)
 assert len(list((HERE/'raw/32B_full/responses').glob('*/response.json')))==941
 (HERE/'assembly_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');return True
if __name__=='__main__':print('assembled_complete_union',main())
