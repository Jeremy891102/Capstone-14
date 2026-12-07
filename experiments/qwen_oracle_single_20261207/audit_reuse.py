"""Reuse all 100 F/122B calls iff every required identity check passes."""
import json,hashlib
from pathlib import Path
ROOT=Path('/home/nyu-data/qwen_oracle_single_20261207');AUD=Path('/home/nyu-data/open_model_gates_20261125/reliability_audit_20261129');GATE=AUD.parent/'qwen35_gate2_attempt6_20261128'
def main():
 work={x['request']['report_id']:x for x in json.loads((ROOT/'workload.json').read_text())};old=json.loads((AUD/'F_workload.json').read_text());records=[];errors=[]
 launch=json.loads((AUD/'F_122B/launch.json').read_text());gate=json.loads((GATE/'launch.json').read_text());assert launch['argv']==gate['argv'],'F model launch differs from Gate2 attempt6'
 script=(AUD/'gpu_audit_F.py').read_text();assert "env.update(PYTORCH_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True,garbage_collection_threshold:0.75')" in script
 assert json.loads((AUD/'F_122B/summary.json').read_text())['status']=='completed'
 assert 'CUDA out of memory' not in (AUD/'F_122B/server.log').read_text(errors='replace')
 counts={r['call_id']:r['input_tokens'] for r in json.loads((AUD/'F_122B_cpu_counts.json').read_text())}
 for item in old:
  try:
   rid=item['request']['report_id'];new=work[rid];q=item['request'];folder=AUD/'F_122B/responses'/hashlib.sha256(q['call_id'].encode()).hexdigest()[:20];a=json.loads((folder/'request_audit.json').read_text());d=json.loads((folder/'response.json').read_text());result=json.loads((folder/'result.json').read_text())
   assert all(q[k]==new['request'][k] for k in ['system','user','report_id','field_ids'])
   assert a['messages'][0]['content']==q['system'] and a['messages'][1]['content'][-1]['text']==q['user']
   assert a['model']=='qwen35-122b-int4-gate' and a['chat_template_kwargs']=={'enable_thinking':False}
   assert a['temperature']==0 and a['max_tokens']==8192 and a['response_format']=={'type':'json_object'}
   assert a['mm_processor_kwargs']=={'max_frames':100000,'do_sample_frames':False,'cap_pixels_per_frame':False,'size':{'longest_edge':600000000,'shortest_edge':4096},'do_resize':True}
   assert item['media']['sha256']==new['media']['sha256']==a['media']['sha256']
   assert item['media']['height']==480 and all(item['media'][k]==new['media'][k] for k in ['frames','width','height','time_range'])
   assert not result['format_errors'] and d['usage']['prompt_tokens']==counts[q['call_id']]
   records.append({'report_id':rid,'response_path':str(folder/'response.json'),'request_audit_path':str(folder/'request_audit.json'),'media_sha256':new['media']['sha256'],'input_tokens':d['usage']['prompt_tokens']})
  except Exception as e:errors.append({'report_id':item['request']['report_id'],'error':repr(e)})
 eligible=len(records)==100 and not errors
 out={'passed':True,'eligible':eligible,'report_ids':sorted(r['report_id'] for r in records) if eligible else [],'records':records if eligible else [],'errors':errors,'launch_matches_gate2_attempt6':True,'allocator_matches_attempt6':True,'policy':'all-or-none; 32B is rerun in full'}
 with (ROOT/'reuse_audit.json').open('x') as f:json.dump(out,f,indent=2)
 print(json.dumps({'eligible':eligible,'reuse_count':len(out['report_ids']),'errors':errors}),flush=True)
if __name__=='__main__':main()
