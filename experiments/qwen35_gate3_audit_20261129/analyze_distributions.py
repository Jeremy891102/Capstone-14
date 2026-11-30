"""CPU-only raw-answer distribution audit; leaves source outputs unchanged."""
import json, re, csv, collections, argparse
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr

def read(p): return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]
def category(x,missing=False):
 if missing:return 'missing'
 if x is True:return 'true'
 if x is False:return 'false'
 if isinstance(x,str) and x.strip().lower() in ('true','false','not_visible'):return x.strip().lower()
 return 'other'
def num(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and np.isfinite(x)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);a=ap.parse_args();out=Path(__file__).resolve().parent;res={};csvrows=[]
 for run in ['k32_fwd_k8','k32_fwd_kall']:
  base=a.baseline/run;src=out/'evidence/qwen35_gate3_resume_20261129'/run
  truth=read(next((base/'evaluations').rglob('field_scores.jsonl')));reqs=read(base/'snapshot/requests.jsonl');qs={q['call_id']:q for q in reqs};pos={(q['report_id'],f):i for q in reqs for i,f in enumerate(q['field_ids'],1)}
  raw32={}
  for f in (base/'responses').rglob('attempt-0001.json'):
   r=json.loads(f.read_text());v=json.loads(r['response']['text']);q=qs[r['call_id']]
   for k in q['field_ids']:
    if k in v:raw32[q['report_id'],k]=v[k]
  raw122={}
  for f in (src/'responses').rglob('result.json'):
   r=json.loads(f.read_text());v=json.loads((f.parent/'response.json').read_text())['choices'][0]['message']['content'];v=json.loads(v);q=qs[r['call_id']]
   for k in q['field_ids']:
    if k in v:raw122[q['report_id'],k]=v[k]
  for model,raw in [('32B',raw32),('122B',raw122)]:
   d={};key=model+'_'+run
   for typ in ['bool','multi_choice','seconds']:
    rows=[r for r in truth if r['extra']['answer_type']==typ];n=len(rows);vs=[raw.get((r['report_id'],r['field_id'])) for r in rows];ts=[r['target'] for r in rows]
    z={'n':n}
    if typ=='bool':
     z['answer_percent']={c:100*sum(category(v,(r['report_id'],r['field_id']) not in raw)==c for r,v in zip(rows,vs))/n for c in ['true','false','not_visible','missing','other']};z['truth_true_percent']=100*sum(t is True for t in ts)/n
    elif typ=='multi_choice':
     z['empty_list_percent']=100*sum(v==[] for v in vs)/n;z['truth_empty_list_percent']=100*sum(t==[] for t in ts)/n
     z['option_percent']={c:{'predicted':100*sum(isinstance(v,list) and c in v for v in vs)/n,'truth':100*sum(c in t for t in ts)/n} for c in 'ABCDEFG'}
    else:
     for group in ['all','total_duration','step_duration']:
      pairs=[(v,t) for r,v,t in zip(rows,vs,ts) if num(v) and num(t) and (group=='all' or (r['field_id']=='total_duration')==(group=='total_duration'))];pv=[p[0] for p in pairs];tv=[p[1] for p in pairs];counts=collections.Counter(pv)
      z[group]={'numeric_pairs':len(pairs),'quantiles_0_25_50_75_100':np.percentile(pv,[0,25,50,75,100]).tolist(),'truth_quantiles':np.percentile(tv,[0,25,50,75,100]).tolist(),'mae':float(np.mean(np.abs(np.array(pv)-tv))),'spearman':float(spearmanr(pv,tv).statistic),'zero_percent':100*counts[0]/len(pairs),'most_common':[{'value':v,'count':c,'percent':100*c/len(pairs)} for v,c in counts.most_common(10)]}
    d[typ]=z
   d['position']={}
   for label,lo,hi in [('1-8',1,8),('9-16',9,16),('17-32',17,32),('>32',33,10000)]:
    rows=[r for r in truth if re.fullmatch(r'step\d+_correct',r['field_id']) and r['extra'].get('not_done_item') is False and lo<=pos[r['report_id'],r['field_id']]<=hi];n=len(rows);z={'n':n,'says_correct_percent':100*sum(category(raw.get((r['report_id'],r['field_id'])))=='true' for r in rows)/n if n else None};d['position'][label]=z
   res[key]=d
   for group,z in d['seconds'].items():
    if isinstance(z,dict):csvrows.append({'model_run':key,'seconds_group':group,**{k:z[k] for k in ['numeric_pairs','mae','spearman','zero_percent']}})
 (out/'distributions.json').write_text(json.dumps(res,indent=2,allow_nan=False));
 with (out/'timing_summary.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(csvrows[0]));w.writeheader();w.writerows(csvrows)
 print(json.dumps({k:{'bool':v['bool'],'empty_list_percent':v['multi_choice']['empty_list_percent'],'seconds':v['seconds'],'position':v['position']} for k,v in res.items()},indent=2))
if __name__=='__main__':main()
