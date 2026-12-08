"""Preserve raw bytes and assemble the real951-step union without source mutations."""
from pathlib import Path
import json,subprocess,tarfile,hashlib,shutil,time
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'qwen_oracle_single_20261207';DONE122=HERE.parent/'qwen122_oracle_formal_20261207';RETRY=HERE.parent/'qwen_oracle_retry_20261207'
script='''from pathlib import Path
import json,tarfile,sys
root=Path('/home/nyu-data/qwen_oracle_single_20261207/32B_resume_20261208');control=Path('/home/nyu-data/qwen32_oracle_resume_20261208')
es=[json.loads(l) for l in (root/'events.jsonl').read_text().splitlines()];assert es[-1]['event']=='finished'
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as t:
 for n in ['launch.json','summary.json','events.jsonl','server.log']:
  t.add(root/n,arcname='resume32/'+n)
 for p in sorted((root/'responses').rglob('*')):
  if p.is_file():t.add(p,arcname='resume32/'+str(p.relative_to(root)))
 for n in ['launch_audit.json','job.json','supervisor.log']:t.add(control/n,arcname='control/'+n)
'''

def main():
 for attempt in range(1,81):
  archive=HERE/('resume_evidence_attempt'+str(attempt)+'.tar.gz')
  with archive.open('xb') as f:p=subprocess.run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=script.encode(),stdout=f,stderr=subprocess.PIPE)
  if p.returncode==0:break
  if p.returncode!=255 or b'Permission denied' in p.stderr or b'HOST IDENTIFICATION' in p.stderr:raise RuntimeError(p.stderr.decode(errors='replace'))
  print('Read-only evidence transfer waiting for SSH; preserving archive attempt',attempt,flush=True);time.sleep(45)
 else:raise RuntimeError('Evidence SSH remained unavailable; inference is not restarted')
 transfers=[]
 with tarfile.open(archive) as t:
  for m in t:
   assert m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
   data=t.extractfile(m).read();p=HERE/m.name;p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb') as f:f.write(data)
   transfers.append({'path':m.name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
 (HERE/'transfer_manifest.json').write_text(json.dumps(transfers,indent=2)+'\n')
 summary=json.loads((HERE/'resume32/summary.json').read_text())
 if summary['status']!='completed':return False
 assert summary['new_calls']==857
 retention=json.loads((HERE/'retention_audit.json').read_text());new_ids={p.parent.name for p in (HERE/'resume32/responses').glob('*/response.json')};assert new_ids==set(retention['remaining_ids'])
 manifest=[]
 def copy(source,target):
  assert not target.exists();target.parent.mkdir(parents=True,exist_ok=True);data=source.read_bytes();target.write_bytes(data);manifest.append({'target':str(target.relative_to(HERE)),'source':str(source),'sha256':hashlib.sha256(data).hexdigest()})
 def folder(source,target):
  for p in sorted(source.rglob('*')):
   if p.is_file():copy(p,target/p.relative_to(source))
 # Ten original pilot calls,83 clean initial calls, and one clean retry.
 for record in retention['retained']:
  target=HERE/'raw'/('32B_pilot' if record['source_phase']=='pilot' else '32B_full')/'responses'/record['report_id']
  for name,digest in record['sha256'].items():
   source=Path(record['local_dir'])/name;assert hashlib.sha256(source.read_bytes()).hexdigest()==digest;copy(source,target/name)
 for name in ['summary.json','pilot.json','launch.json','events.jsonl','server.log']:copy(OLD/'raw/32B_pilot'/name,HERE/'raw/32B_pilot'/name)
 folder(HERE/'resume32/responses',HERE/'raw/32B_full/responses')
 for name in ['launch.json','server.log','events.jsonl']:copy(HERE/'resume32'/name,HERE/'raw/32B_full'/name)
 (HERE/'raw/32B_full/summary.json').write_text(json.dumps({'status':'completed','assembly_only':True,'total_nonpilot_calls':941,'new_resume_calls':857,'retained_initial_clean':83,'clean_single_retry':1,'source_summary':'../../resume32/summary.json'},indent=2)+'\n')
 # All original failed-call evidence remains visible, outside the scored union.
 for name in ['summary.json','events.jsonl','server.log']:copy(OLD/'raw/32B_full'/name,HERE/'provenance/32B_original_stop'/name)
 folder(OLD/'raw/32B_full/responses/cc4d-15_29__step11',HERE/'provenance/32B_original_stop/oom_response')
 folder(RETRY/'raw',HERE/'provenance/32B_clean_retry')
 copy(RETRY/'post_shutdown_check.json',HERE/'provenance/32B_clean_retry/post_shutdown_check.json')
 folder(DONE122/'raw/full',HERE/'raw/122B_full');folder(DONE122/'raw/pilot',HERE/'raw/122B_pilot')
 for p in (DONE122/'raw/reused_F/responses').iterdir():
  if p.is_dir():folder(p,HERE/'raw/reused_122B'/p.name)
 assert len(list((HERE/'raw/32B_full/responses').glob('*/response.json')))==941
 assert len(list((HERE/'raw/32B_pilot/responses').glob('*/response.json')))==10
 (HERE/'assembly_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');return True
if __name__=='__main__':print('assembled_complete_union',main())
