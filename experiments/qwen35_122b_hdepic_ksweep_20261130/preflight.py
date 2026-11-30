import json,csv,hashlib,pathlib,collections,cv2
ROOT=pathlib.Path(__file__).resolve().parent
BASE=pathlib.Path('/home/nyu-data/Capstone-14/outputs/qwen32b_baseline_20261107')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(l) for l in p.open() if l.strip()]
frozen=json.loads((ROOT/'manifest.json').read_text());baseline=list(csv.DictReader((ROOT/'baseline_per_field.csv').open()));media={};audit={};plans=[]
for k,n in [(1,2336),(4,584),(8,292),(16,146),(32,73)]:
 p=ROOT/f'k{k}.jsonl';assert sha(p)==frozen['files_sha256'][p.name]
 rs=rows(p);assert len(rs)==n
 sources={x['request']['call_id']:x for x in rows(BASE/f'k{k}/source_requests.jsonl')}
 group=collections.defaultdict(list)
 for b in baseline:
  if int(b['batch_size'])==k:group[b['call_id']].append(b['field_id'])
 assert set(group)=={r['call_id'] for r in rs}
 for r in rs:
  assert group[r['call_id']]==r['field_ids'],(k,r['call_id'],'baseline field order')
  s=sources[r['call_id']];q=s['request'];parts=r['body']['contents'][0]['parts']
  assert q['field_ids']==r['field_ids'] and q['report_id']==r['report_id']
  assert r['body']['systemInstruction']['parts']==[{'text':q['system']}]
  assert parts==[{'text':'Video head_cam; this clip starts at 0 seconds.'},{'text':q['user']}]
  c=s['canonical_clip'];p=BASE/f'k{k}/media'/pathlib.Path(c['clip_path']).name
  rid=r['report_id']
  if rid not in media:
   assert sha(p)==c['clip_sha256']
   cap=cv2.VideoCapture(str(p));w,h,nf,fps=[cap.get(x) for x in [cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FRAME_COUNT,cv2.CAP_PROP_FPS]];cap.release()
   assert [w,h,fps]==[480,480,2]
   media[rid]=dict(path=str(p),sha256=c['clip_sha256'],frames=int(nf),width=w,height=h,fps=fps,video=q['videos'][0])
  assert media[rid]['sha256']==c['clip_sha256'] and media[rid]['video']==q['videos'][0]
 audit[k]=dict(calls=len(rs),targets=sum(len(r['field_ids']) for r in rs),exact_call_ids=True,exact_field_order=True,exact_text=True)
 plans+=rs
assert len(media)==73
bylength=sorted(media,key=lambda r:(media[r]['frames'],r));pilot=bylength[len(bylength)//2]
summary=dict(audit=audit,videos=73,calls=3431,targets_per_k=2336,pilot_video=pilot,pilot_frames=media[pilot]['frames'],mean_frames=sum(m['frames'] for m in media.values())/73,max_frames=max(m['frames'] for m in media.values()),media=media)
(ROOT/'preflight.json').write_text(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in summary.items() if k!='media'}))
