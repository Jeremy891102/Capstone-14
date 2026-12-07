"""Read-only remote export; copy evidence locally without overwriting existing files."""
import sys,subprocess,tarfile,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
stage=sys.argv[1];assert stage in ['pilots','final','stopped']
folders=['32B_pilot','122B_pilot']+(['32B_full','122B_full'] if stage!='pilots' else [])
script='''import sys,tarfile
from pathlib import Path
root=Path('/home/nyu-data/qwen_oracle_single_20261207')
folders=FOLDERS
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as archive:
 for folder in folders:
  path=root/folder
  for name in ['summary.json','launch.json','pilot.json','events.jsonl','server.log']:
   p=path/name
   if p.exists():archive.add(p,arcname=folder+'/'+name)
  for p in sorted((path/'responses').rglob('*')):
   if p.is_file():archive.add(p,arcname=str(p.relative_to(root)))
'''.replace('FOLDERS',repr(folders))
archive=HERE/('evidence_'+stage+'.tar.gz');assert not archive.exists()
with archive.open('xb') as f:
 subprocess.run(['ssh','-i','/Users/jeremy/.ssh/nyu_data_key','-o','BatchMode=yes','nyu-data@132.196.14.114','python3 -'],input=script.encode(),stdout=f,check=True)
manifest=[]
with tarfile.open(archive) as tar:
 for member in tar:
  assert member.isfile() and not Path(member.name).is_absolute() and '..' not in Path(member.name).parts
  data=tar.extractfile(member).read();path=HERE/'raw'/member.name
  if path.exists():assert path.read_bytes()==data,('Refuse overwrite changed evidence',member.name)
  else:
   path.parent.mkdir(parents=True,exist_ok=True)
   with path.open('xb') as f:f.write(data)
  manifest.append({'path':member.name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
(HERE/('transfer_'+stage+'.json')).write_text(json.dumps(manifest,indent=2)+'\n');print('Collected',len(manifest),'evidence files',stage)
