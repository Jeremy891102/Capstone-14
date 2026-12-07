"""Synthetic perfect-answer integration check; never mix with real outputs."""
import json,tempfile
from pathlib import Path
import analyze

def main():
 original=analyze.HERE;p=Path(tempfile.mkdtemp(prefix='qwen_oracle_SYNTHETIC_analysis_'));frozen=json.loads((original/'frozen_comparators.json').read_text());(p/'frozen_comparators.json').write_text(json.dumps(frozen));(p/'legacy_prompt_q1.json').write_text((original/'legacy_prompt_q1.json').read_text());(p/'reuse_audit.json').write_text(json.dumps({'passed':True,'records':[]}));truth={}
 for r in frozen['rows']:truth.setdefault(r['report_id'],{})[r['field_id']]=r['target']
 for model in ['32B','122B']:
  for stage in ['pilot','full']:
   folder=p/'raw'/(model+'_'+stage);folder.mkdir(parents=True);(folder/'summary.json').write_text(json.dumps({'status':'completed'}))
   if stage=='pilot':(folder/'pilot.json').write_text(json.dumps(dict(format_errors=0,input_tokens_min=42,input_tokens_max=42,latency_mean_s=0,latency_min_s=0,latency_max_s=0,estimated_remaining_s=0)))
  for index,(rid,values) in enumerate(sorted(truth.items())):
   folder=p/'raw'/(model+('_pilot' if index<10 else '_full'))/'responses'/rid;folder.mkdir(parents=True)
   (folder/'response.json').write_text(json.dumps({'choices':[{'message':{'content':json.dumps(values)}}]}));(folder/'request_audit.json').write_text(json.dumps({'source_request':{'report_id':rid},'expected_input_tokens':42}));(folder/'result.json').write_text(json.dumps({'usage':{'prompt_tokens':42},'format_errors':[]}))
 analyze.HERE=p;analyze.main();out=json.loads((p/'results/analysis.json').read_text());metrics={(r['condition'],r['metric']):r for r in out['metrics']}
 for m in ['32B','122B']:
  for metric in ['balanced_accuracy_all951','balanced_accuracy_no_order753','Q2_exact_match']:
   r=metrics[m+'_oracle',metric];assert r['value_percent']==r['ci_low']==r['ci_high']==100
  assert abs(metrics[m+'_oracle','says_correct']['value_percent']-100*411/951)<1e-10
 assert out['Q2_n']==950 and out['Q1_n']==951
 assert abs(metrics['Argon_oracle','balanced_accuracy_all951']['value_percent']-69.96)<.01
 for metric in ['Q2_exact_match','balanced_accuracy_all951']:
  assert metrics['32B_oracle',metric]['ci_low']==metrics['122B_oracle',metric]['ci_low']
 print('Synthetic perfect-answer selfcheck passed; retained separately at',p)
if __name__=='__main__':main()
