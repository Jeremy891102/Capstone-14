"""Synthetic perfect-answer end-to-end check; separate from real formal outputs."""
import json,tempfile
from pathlib import Path
import analyze

def main():
 source=analyze.SOURCE;tmp=Path(tempfile.mkdtemp(prefix='qwen122_SYNTHETIC_analysis_'))
 work=json.loads((source/'workload.json').read_text());pilot=set(json.loads((source/'pilot_ids.json').read_text()));reuse=set(json.loads((source/'reuse_audit.json').read_text())['report_ids']);counts={r['call_id'].split('::')[0]:r['input_tokens'] for r in json.loads((source/'122B_cpu_counts.json').read_text())};truth={}
 for r in json.loads((source/'frozen_comparators.json').read_text())['rows']:truth.setdefault(r['report_id'],{})[r['field_id']]=r['target']
 for x in work:
  q=x['request'];rid=q['report_id'];phase='pilot' if rid in pilot else 'reused_F' if rid in reuse else 'full';p=tmp/'raw'/phase/'responses'/rid;p.mkdir(parents=True)
  (p/'response.json').write_text(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps(truth[rid])}}],'usage':{'prompt_tokens':counts[rid],'completion_tokens':20}}))
  (p/'request_audit.json').write_text(json.dumps({'source_request':q,'model':'qwen35-122b-int4-gate','temperature':0,'max_tokens':8192,'response_format':{'type':'json_object'},'chat_template_kwargs':{'enable_thinking':False},'media':x['media']}))
  (p/'result.json').write_text(json.dumps({'report_id':rid,'format_errors':[],'latency_s':1}))
 (tmp/'raw/full/summary.json').write_text(json.dumps({'status':'completed','new_calls':841}));analyze.HERE=tmp;analyze.main();result=json.loads((tmp/'results/analysis.json').read_text());metrics={(r['condition'],r['metric']):r for r in result['metrics']}
 for metric in ['balanced_accuracy_all951','balanced_accuracy_no_order753','Q2_exact_match']:
  r=metrics['122B_oracle',metric];assert r['value_percent']==r['ci_low']==r['ci_high']==100
 assert abs(metrics['122B_oracle','says_correct']['value_percent']-100*411/951)<1e-10
 assert result['phase_counts']=={'full':841,'pilot':10,'reused_F':100}
 assert result['format_error_calls']==0 and len(json.loads((tmp/'results/raw_index.json').read_text()))==951
 assert abs(metrics['always_empty','Q2_exact_match']['value_percent']-54.21)<.01
 print('Synthetic selfcheck passed; retained outside real outputs at',tmp)
if __name__=='__main__':main()
