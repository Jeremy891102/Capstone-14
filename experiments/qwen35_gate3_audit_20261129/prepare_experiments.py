"""Freeze E/F samples without inference or modifying any source data."""
from pathlib import Path
import json,numpy as np,collections,hashlib
p=Path(__file__).resolve().parent;o=p/'repository/experiments/qwen35_gate3_audit_20261129';src=o/'evidence/qwen35_gate3_resume_20261129';w=json.loads((src/'prepared_workload.json').read_text());truth=[json.loads(l) for l in (src/'k32_fwd_k8/performed_step_scores.jsonl').read_text().splitlines()];by=collections.defaultdict(list)
for r in truth:by[r['report_id']].append(r)
info=[]
for rid,rows in sorted(by.items()):
 item=next(x for x in w if x['run']=='k32_fwd_k8' and x['request']['report_id']==rid);info.append({'report_id':rid,'duration':item['request']['videos'][0]['end_s']-item['request']['videos'][0]['start_s'],'error_fraction':sum(not x['target'] for x in rows)/len(rows),'steps':len(rows)})
# Pick shortest, longest, lowest/highest error rate, then median length; no outcome-based selection.
sel=[]
for key in [lambda x:(x['duration'],x['report_id']),lambda x:(-x['duration'],x['report_id']),lambda x:(x['error_fraction'],x['report_id']),lambda x:(-x['error_fraction'],x['report_id']),lambda x:(abs(x['duration']-np.median([i['duration'] for i in info])),x['report_id'])]:
 sel.append(next(x for x in sorted(info,key=key) if x not in sel))
ids={x['report_id'] for x in sel};ew=[x for x in w if x['run']=='k32_fwd_k8' and x['request']['report_id'] in ids];(o/'E_selection.json').write_text(json.dumps({'rule':'shortest,longest,lowest/highest error fraction,median duration; deterministic tie report_id','recordings':sel,'calls':len(ew)},indent=2));(o/'E_workload.json').write_text(json.dumps(ew,indent=2))
reports=[json.loads(l) for l in Path('argon_oracle/data/cc4d_oracle_single_v1/reports.jsonl').read_text().splitlines()];gt=[json.loads(l) for l in Path('argon_oracle/data/cc4d_oracle_single_v1/ground_truth.jsonl').read_text().splitlines()];gm={(g['report_id'],g['field_id']):g for g in gt};groups=collections.defaultdict(list)
assert len(reports)==951
for r in reports:
 g=gm[r['id'],r['fields'][0]['id']];tags={e['tag'].removesuffix(' Error') for e in g['evidence']['errors']};group='correct' if g['target'] else 'order' if 'Order' in tags else 'wrong_no_order';groups[group].append(r)
rng=np.random.default_rng(20261124);selected=[]
for group,n in [('correct',40),('wrong_no_order',40),('order',20)]:
 pool=sorted(groups[group],key=lambda r:r['id'])
 for i in rng.choice(len(pool),n,replace=False):
  r=pool[int(i)];g=gm[r['id'],r['fields'][0]['id']];selected.append({'stratum':group,'report':r,'truth':g})
(o/'F_selection.json').write_text(json.dumps({'seed':20261124,'pool_counts':{k:len(v) for k,v in groups.items()},'sample':selected},indent=2));print(json.dumps({'E':sel,'E_calls':len(ew),'F_counts':{k:len(v) for k,v in groups.items()}},indent=2))
