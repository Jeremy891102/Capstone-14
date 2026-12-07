"""Freeze existing comparator answers on the exact Argon performed-step cohort."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
# Sources are existing local evidence; no inference or source writes.
WORKSPACE=BASE.parent
ARG=WORKSPACE/'argon_oracle'
GATE=WORKSPACE/'open_model_gates'
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def main():
 truths=rows(ARG/'data/cc4d_oracle_single_v1/ground_truth.jsonl');tg={(g['report_id'].split('__')[0],g['field_id']):g for g in truths};boolkeys={k for k in tg if k[1].endswith('_correct')};assert len(boolkeys)==951
 sources={};data={}
 for model in ['32B','122B']:
  for k in ['k8','kall']:
   p=GATE/'gate3_results_20261128/baseline'/f'k32_fwd_{k}_field_scores.jsonl' if model=='32B' else GATE/'reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_resume_20261129'/('k32_fwd_'+k)/'performed_step_scores.jsonl'
   rs=rows(p);vals={}
   for r in rs:
    key=(r['report_id'],r['field_id'])
    if key in boolkeys:
     assert key not in vals and r['target']==tg[key]['target'];vals[key]=r['predicted']
   assert set(vals)==boolkeys;name=model+'_'+k;data[name]=vals;sources[name]={'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 arg={}
 for run in ['argon_oracle_pilot20','argon_oracle_remaining931']:
  p=sorted((ARG/'runs'/run/'evaluations').glob('*/field_scores.jsonl'))[-1]
  for r in rows(p):
   key=(r['report_id'].split('__')[0],r['field_id']);assert key not in arg;arg[key]=r['predicted']
  sources[run]={'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 assert set(arg)==set(tg);data['Argon_oracle']=arg
 frozen=[]
 for key,g in sorted(tg.items()):
  frozen.append({'recording':key[0],'field_id':key[1],'report_id':g['report_id'],'target':g['target'],'evidence':g['evidence'],'predictions':{name:v[key] for name,v in data.items() if key in v}})
 out=HERE/'frozen_comparators.json';assert not out.exists();out.write_text(json.dumps({'source_files':sources,'rows':frozen},indent=2)+'\n');print('Frozen',len(frozen),'fields')
if __name__=='__main__':main()
