"""Offline: prove identity with actual Argon requests before inference."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1')
import json,sys,hashlib,base64,subprocess,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/home/nyu-data/qwen_oracle_single_20261207');SRC=Path('/home/nyu-data/argon_oracle_20261125');AUD=Path('/home/nyu-data/open_model_gates_20261125/reliability_audit_20261129')
sys.path.insert(0,str(SRC/'src'))
from video_report.prompting import PromptTemplates,render
from video_report.benchmarks.schema import FieldSpec
import cv2,imageio_ffmpeg

def rows(p):return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,d):
 with p.open('x') as f:json.dump(d,f,indent=2)

def main():
 assert shutil.disk_usage(ROOT).free>=30_000_000_000
 reports=rows(SRC/'data/cc4d_oracle_single_v1/reports.jsonl');truths=rows(SRC/'data/cc4d_oracle_single_v1/ground_truth.jsonl');truth={r['report_id']:r for r in truths if r['field_id'].endswith('_correct')}
 requests={};raw={}
 for run in ['argon_oracle_pilot20','argon_oracle_remaining931']:
  for q in rows(SRC/'runs'/run/'snapshot/requests.jsonl'):
   assert q['report_id'] not in requests;requests[q['report_id']]=q
  for p in (SRC/'runs'/run/'api_raw').glob('*_request.json'):
   d=json.loads(p.read_text());rid=d['call_id'].split('::')[0];assert rid not in raw;raw[rid]=d
 assert len(reports)==len(requests)==len(truth)==len(raw)==951
 assert set(requests)==set(raw)==set(truth)=={r['id'] for r in reports}
 fwork={x['request']['report_id']:x for x in json.loads((AUD/'F_workload.json').read_text())}
 templates=PromptTemplates(system=(SRC/'experiments/cc4d_oracle_argon/prompts/system.txt').read_text(),user=(SRC/'experiments/cc4d_oracle_argon/prompts/user.txt').read_text())
 (ROOT/'clips').mkdir(exist_ok=True)
 def prepare(r):
  rid=r['id'];q=requests[rid];body=raw[rid]['body'];parts=body['contents'][0]['parts'];system,user=render(templates,[FieldSpec.model_validate(f) for f in r['fields']],r['input']['context'],['task_name','step','error_definitions'])
  assert system==q['system']==body['systemInstruction']['parts'][0]['text'],rid
  assert user==q['user']==parts[-1]['text'],rid
  assert 'Judge only what is visible in the clip' in user
  assert q['generation']['temperature']==0 and q['generation']['max_output_tokens']==8192 and q['generation']['response_format']=='json' and q['fps']==2
  assert body['generationConfig']=={'temperature':0.0,'maxOutputTokens':8192,'responseMimeType':'application/json'}
  v=r['input']['videos'][0];tr=v['time_range'];source=Path('/home/nyu-data/datasets/captaincook4d/gopro_360p')/v['uri']
  if rid in fwork:
   old=fwork[rid];clip=Path(old['media']['path']);assert old['media']['time_range']==tr
   assert all(old['request'][k]==q[k] for k in ['report_id','field_ids','system','user'])
   assert old['request']['generation']=={'temperature':0.0,'max_output_tokens':8192,'response_format':'json'}
  else:
   clip=ROOT/'clips'/(rid+'.mp4');assert not clip.exists()
   subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',str(tr['start']),'-t',str(tr['end']-tr['start']),'-i',str(source),'-vf','scale=-2:480','-r','2.0','-an','-c:v','libx264','-crf','30','-preset','veryfast',str(clip)],check=True,capture_output=True,timeout=900)
  data=clip.read_bytes();encoded=base64.b64encode(data);expected=next(p['inlineData']['data'] for p in parts if 'inlineData' in p)
  assert sha(encoded)==expected['base64_sha256'] and len(encoded)==expected['base64_length'],('Argon clip SHA mismatch',rid)
  if rid in fwork:assert sha(data)==fwork[rid]['media']['sha256']
  cap=cv2.VideoCapture(str(clip));n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));fps=cap.get(cv2.CAP_PROP_FPS);cap.release();assert n>0 and h==480 and fps==2
  g=truth[rid];tags=[e['tag'] for e in g['evidence']['errors']];group='correct' if g['target'] else 'order' if any('Order' in t for t in tags) else 'wrong_no_order'
  return {'request':q,'media':{'path':str(clip),'sha256':sha(data),'argon_base64_sha256':sha(encoded),'frames':n,'height':h,'width':w,'fps':fps,'source':str(source),'time_range':tr},'stratum':group,'truth':g}
 work=[]
 with ThreadPoolExecutor(max_workers=4) as pool:
  for item in pool.map(prepare,reports):
   work.append(item)
   if len(work)%25==0:print('verified',len(work),flush=True)
 pilot=[]
 for group,n in [('correct',4),('wrong_no_order',3),('order',3)]:
  pilot.extend(sorted([x['request']['report_id'] for x in work if x['stratum']==group and x['request']['report_id'] not in fwork])[:n])
 assert len(set(pilot))==10
 rank={rid:i for i,rid in enumerate(pilot)};work.sort(key=lambda x:(rank.get(x['request']['report_id'],10),x['request']['report_id']))
 write(ROOT/'workload.json',work);write(ROOT/'pilot_ids.json',pilot)
 write(ROOT/'input_identity.json',{'reports':951,'fields':len(truths),'pilot_ids':pilot,'all_system_user_exact':True,'all_argon_video_base64_sha256_exact':True,'all_frames_480px_2fps':True,'f_clip_ids':sorted(fwork)})
 print('ALL 951 Argon requests and video hashes verified',flush=True)
if __name__=='__main__':main()
