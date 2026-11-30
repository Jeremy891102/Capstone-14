"""Offline E/F scoring with paired frozen workloads; recording bootstrap seed20261124."""
import json,re,collections,argparse
from pathlib import Path
import numpy as np

def read(p):return json.loads(p.read_text())
def outputs(p):
 d={}
 for f in (p/'responses').glob('*/result.json'):
  r=read(f);v=json.loads(read(f.parent/'response.json')['choices'][0]['message']['content']);assert r['call_id'] not in d;d[r['call_id']]=v
 return d

def measures(rows,key='pred'):
 n=len(rows);pos=sum(r['truth'] is True for r in rows);neg=n-pos;tp=sum(r[key] is True and r['truth'] is True for r in rows);tn=sum(r[key] is False and r['truth'] is False for r in rows)
 return {'n':n,'recordings':len({r['recording'] for r in rows}),'truth_correct':pos,'truth_wrong':neg,'says_correct_percent':100*sum(r[key] is True for r in rows)/n,'balanced_accuracy_percent':50*(tp/pos+tn/neg) if pos and neg else None,'accuracy_percent':100*(tp+tn)/n,'not_visible_or_missing':sum(not isinstance(r[key],bool) for r in rows)}
def bootstrap(rows):
 point=measures(rows);ids=sorted({r['recording'] for r in rows});by={i:[r for r in rows if r['recording']==i] for i in ids};rng=np.random.default_rng(20261124);draws=collections.defaultdict(list)
 for _ in range(2000):
  rs=[r for i in rng.choice(ids,len(ids),replace=True) for r in by[i]]
  for k,v in measures(rs).items():
   if k in ['balanced_accuracy_percent','says_correct_percent','accuracy_percent'] and v is not None:draws[k].append(v)
 point['ci95_recording_bootstrap']={k:np.percentile(v,[2.5,97.5]).tolist() for k,v in draws.items()};return point

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--audit',type=Path,required=True);ap.add_argument('--evidence',type=Path,required=True);ap.add_argument('--mode',choices=['E','F'],required=True);a=ap.parse_args();p=a.audit
 if a.mode=='E':
  assert read(p/'E_122B/summary.json')['status']=='completed';work=read(p/'E_workload.json');nv=outputs(p/'E_122B');src=a.evidence/'qwen35_gate3_resume_20261129';vid=outputs(src/'k32_fwd_k8');gt={(r['report_id'],r['field_id']):r for r in map(json.loads,(src/'k32_fwd_k8/performed_step_scores.jsonl').read_text().splitlines())};pairs=[];steps=[];bytype=collections.defaultdict(list)
  for item in work:
   q=item['request'];cid=q['call_id'];v=vid[cid];n=nv[cid]
   for fid in q['field_ids']:
    same=type(v.get(fid))==type(n.get(fid)) and v.get(fid)==n.get(fid);z={'call_id':cid,'report_id':q['report_id'],'field_id':fid,'video':v.get(fid),'no_video':n.get(fid),'same':same};pairs.append(z);typ='correct' if fid.endswith('_correct') else 'seconds' if fid.endswith('_duration') else 'error_types' if fid.endswith('_error_types') else 'other';bytype[typ].append(z)
    key=q['report_id'],fid
    if key in gt:steps.append({'recording':q['report_id'],'truth':gt[key]['target'],'pred':n.get(fid),'video_pred':v.get(fid)})
  res={'all_field_agreement_percent':100*sum(r['same'] for r in pairs)/len(pairs),'n_fields':len(pairs),'by_field_type':{k:{'n':len(v),'agreement_percent':100*sum(x['same'] for x in v)/len(v)} for k,v in bytype.items()},'performed_steps':{'no_video':measures(steps),'video':measures(steps,'video_pred')},'seconds_changed':sum(not r['same'] for r in bytype['seconds']),'seconds_total':len(bytype['seconds'])};(p/'E_answer_pairs.json').write_text(json.dumps(pairs,indent=2))
 else:
  work=read(p/'F_workload.json');res={'bootstrap_draws':2000,'seed':20261124,'unit':'recording','models':{}}
  for model in ['122B','32B']:
   assert read(p/f'F_{model}/summary.json')['status']=='completed';pred=outputs(p/f'F_{model}');rows=[]
   for x in work:
    q=x['request'];g=x['truth'];r={'recording':g['report_id'].split('__')[0],'truth':g['target'],'pred':pred[q['call_id']].get(g['field_id']),'stratum':x['stratum'],'tags':[e['tag'].removesuffix(' Error') for e in g['evidence']['errors']],'task_name':re.search(r'^task_name: (.*)$',q['user'],re.M).group(1)};rows.append(r)
   groups={k:[r for r in rows if r['stratum']==k] for k in ['correct','wrong_no_order','order']}
   groups['order_only']=[r for r in rows if set(r['tags'])=={'Order'}];groups['order_plus_other']=[r for r in rows if 'Order' in r['tags'] and len(set(r['tags']))>1]
   for tag in ['Preparation','Measurement','Technique','Timing','Temperature','Order']:groups['error_'+tag]=[r for r in rows if tag in r['tags']]
   res['models'][model]={'primary80_no_order':bootstrap([r for r in rows if r['stratum']!='order']),'all100':bootstrap(rows),'by_step_type':{k:measures(v) for k,v in groups.items() if v},'by_recipe':{task:measures([r for r in rows if r['task_name']==task]) for task in sorted({r['task_name'] for r in rows})}}
   (p/f'F_{model}_scored_steps.json').write_text(json.dumps(rows,indent=2))
 (p/f'{a.mode}_scoring.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
if __name__=='__main__':main()
