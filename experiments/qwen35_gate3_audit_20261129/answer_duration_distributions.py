from pathlib import Path
import json,collections,numpy as np,csv
p=Path(__file__).resolve().parent;o=p/'repository/experiments/qwen35_gate3_audit_20261129';res={}
def num(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and np.isfinite(x)
for run in ['k32_fwd_k8','k32_fwd_kall']:
 base=p/'runs_qwen32'/run;qs={q['call_id']:q for q in map(json.loads,(base/'snapshot/requests.jsonl').read_text().splitlines())};truth=[json.loads(l) for l in next((base/'evaluations').rglob('field_scores.jsonl')).read_text().splitlines()];sec=[r for r in truth if r['extra']['answer_type']=='seconds']
 for model in ['32B','122B']:
  src=base if model=='32B' else o/'evidence/qwen35_gate3_resume_20261129'/run;raw={}
  for f in (src/'responses').glob('*/attempt-0001.json' if model=='32B' else '*/result.json'):
   r=json.loads(f.read_text());cid=r['call_id'];v=json.loads(r['response']['text'] if model=='32B' else json.loads((f.parent/'response.json').read_text())['choices'][0]['message']['content']);q=qs[cid]
   for fid in q['field_ids']:
    if fid in v:raw[q['report_id'],fid]=v[fid]
  d={}
  for group in ['all','step_duration','total_duration']:
   rows=[r for r in sec if group=='all' or (r['field_id']=='total_duration')==(group=='total_duration')];vals=[raw.get((r['report_id'],r['field_id'])) for r in rows];pv=[x for x in vals if num(x)];tv=[r['target'] for r in rows if num(r['target'])];n=len(rows);c=collections.Counter(pv)
   d[group]={'n_requested':n,'n_numeric_answers':len(pv),'n_numeric_truth':len(tv),'n_not_visible':sum(x=='not_visible' for x in vals),'answer_quantiles_0_25_50_75_100':np.percentile(pv,[0,25,50,75,100]).tolist(),'truth_quantiles':np.percentile(tv,[0,25,50,75,100]).tolist(),'zero_percent_all_requested':100*c[0]/n,'zero_percent_numeric_answers':100*c[0]/len(pv),'most_common':[{'value':v,'n':k,'percent_all_requested':100*k/n,'percent_numeric_answers':100*k/len(pv)} for v,k in c.most_common(10)]}
  res[model+'_'+run]=d
(o/'seconds_all_answer_distributions.json').write_text(json.dumps(res,indent=2))
for run in ['k32_fwd_k8','k32_fwd_kall']:
 with (o/('B_'+run+'_comparison.csv')).open() as f:rows=list(csv.reader(f))
 for group in ['all','step_duration','total_duration']:
  a=res['32B_'+run][group];b=res['122B_'+run][group]
  for k in ['n_requested','n_numeric_answers','n_not_visible','zero_percent_all_requested','zero_percent_numeric_answers']:rows.append([group+'_all_answers_'+k,a[k],b[k],''])
  for i,q in enumerate(['min','p25','median','p75','max']):rows.append([group+'_all_answers_'+q,a['answer_quantiles_0_25_50_75_100'][i],b['answer_quantiles_0_25_50_75_100'][i],a['truth_quantiles'][i]])
  for k in ['value','percent_all_requested','percent_numeric_answers']:rows.append([group+'_all_answers_mode_'+k,a['most_common'][0][k],b['most_common'][0][k],''])
 with (o/('B_'+run+'_comparison_final.csv')).open('w') as f:csv.writer(f).writerows(rows)
for k,v in res.items():
 x=v['step_duration'];print(k,'step_n',x['n_requested'],'zero_all',x['zero_percent_all_requested'],'mode',x['most_common'][0])
