"""Collect 122B only, preserving originals and excluding runtime caches/videos."""
import subprocess,tarfile,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
script='''from pathlib import Path
import json,tarfile,sys
root=Path('/home/nyu-data/qwen_oracle_single_20261207');control=Path('/home/nyu-data/qwen122_oracle_formal_20261207')
es=[json.loads(x) for x in (root/'122B_full/events.jsonl').read_text().splitlines()];assert es[-1]['event']=='finished'
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as t:
 for stage,source in [('full',root/'122B_full'),('pilot',root/'122B_pilot')]:
  for n in ['launch.json','summary.json','pilot.json','events.jsonl','server.log']:
   p=source/n
   if p.exists():t.add(p,arcname='raw/'+stage+'/'+n)
  for p in sorted((source/'responses').rglob('*')):
   if p.is_file():t.add(p,arcname='raw/'+stage+'/'+str(p.relative_to(source)))
 audit=json.loads((root/'reuse_audit.json').read_text())
 for record in audit['records']:
  folder=Path(record['response_path']).parent
  for n in ['request_audit.json','response.json','response.raw.txt','result.json']:
   t.add(folder/n,arcname='raw/reused_F/responses/'+record['report_id']+'/'+n)
 for n in ['launch_audit.json','supervisor.log']:t.add(control/n,arcname='control/'+n)
'''
archive=HERE/'evidence.tar.gz'
with archive.open('xb') as f:subprocess.run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','-o','ConnectTimeout=10','nyu-data@132.196.14.114','python3 -'],input=script.encode(),stdout=f,check=True)
manifest=[]
with tarfile.open(archive) as t:
 for m in t:
  assert m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
  p=HERE/m.name;data=t.extractfile(m).read();p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists():assert p.read_bytes()==data
  else:
   with p.open('xb') as f:f.write(data)
  manifest.append({'path':m.name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
(HERE/'transfer_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Collected',len(manifest),'122B evidence files')
