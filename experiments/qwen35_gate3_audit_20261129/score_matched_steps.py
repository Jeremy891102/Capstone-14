"""Compare F against the same steps in Gate3; avoids confusing sample composition with a clip effect."""
import json,importlib.util,argparse
from pathlib import Path
import numpy as np
ap=argparse.ArgumentParser();ap.add_argument('--model',choices=['122B','32B'],required=True);a=ap.parse_args();p=Path(__file__).resolve().parent;spec=importlib.util.spec_from_file_location('s',p/'score_controls.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s);out=p/'repository/experiments/qwen35_gate3_audit_20261129';work=s.read(p/'F_workload.json');pred=s.outputs(p/f'F_{a.model}');results={}
for run in ['k32_fwd_k8','k32_fwd_kall']:
 base=out/'evidence/qwen35_gate3_resume_20261129'/run/'performed_step_scores.jsonl' if a.model=='122B' else next((p/'runs_qwen32'/run/'evaluations').rglob('field_scores.jsonl'));long={(r['report_id'],r['field_id']):r for r in map(json.loads,base.read_text().splitlines())};rows=[]
 for x in work:
  g=x['truth'];rid=g['report_id'].split('__')[0];fid=g['field_id'];lg=long[rid,fid];assert lg['target']==g['target'];rows.append({'recording':rid,'truth':g['target'],'pred':pred[x['request']['call_id']].get(fid),'long_pred':lg['predicted'],'stratum':x['stratum']})
 results[run]={}
 for group in ['primary80','all100']:
  rs=[r for r in rows if group=='all100' or r['stratum']!='order'];ids=sorted({r['recording'] for r in rs});by={i:[r for r in rs if r['recording']==i] for i in ids};rng=np.random.default_rng(20261124);diff=[]
  for _ in range(2000):
   sample=[r for i in rng.choice(ids,len(ids),replace=True) for r in by[i]];x=s.measures(sample);y=s.measures(sample,'long_pred')
   if x['balanced_accuracy_percent'] is not None and y['balanced_accuracy_percent'] is not None:diff.append(x['balanced_accuracy_percent']-y['balanced_accuracy_percent'])
  x=s.measures(rs);y=s.measures(rs,'long_pred');results[run][group]={'short':x,'long_same_steps':y,'short_minus_long_BA_pp':x['balanced_accuracy_percent']-y['balanced_accuracy_percent'],'ci95_paired_recording_bootstrap_delta_BA_pp':np.percentile(diff,[2.5,97.5]).tolist()}
(out/f'F_{a.model}_matched_long_steps.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
