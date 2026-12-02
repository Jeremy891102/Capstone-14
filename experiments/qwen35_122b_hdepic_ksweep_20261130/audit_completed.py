"""Independent offline raw-response, frozen-request, call-order and score audit."""
import json,pathlib,hashlib,re,collections,csv,datetime
from zoneinfo import ZoneInfo
from protocol import parse_answer,messages
ROOT=pathlib.Path(__file__).resolve().parent

def main():
 manifest=json.loads((ROOT/'manifest.json').read_text());frozen={};lookup={}
 for k in [1,4,8,16,32]:
  p=ROOT/f'k{k}.jsonl';assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['files_sha256'][p.name]
  frozen[k]=[json.loads(l) for l in p.open()]
  for r in frozen[k]:lookup[k,r['call_id']]=r
 pre=json.loads((ROOT/'preflight.json').read_text());records={};hashes={};ordered={};starts={};lat=collections.Counter();timepoints=[]
 for mode,pattern in [('pilot','k*/*/record.json'),('full','*/*/*/record.json')]:
  es=[json.loads(l) for l in (ROOT/mode/'events.jsonl').open()];finished=[r for r in es if r['event']=='call_finished'];begun=[r for r in es if r['event']=='call_started'];assert len(begun)==len(finished)==(37 if mode=='pilot' else 6825)
  ordered[mode]=[(r.get('condition','video'),r['k'],r['call_id']) for r in finished]
  assert ordered[mode]==[(r.get('condition','video'),r['k'],r['call_id']) for r in begun]
  timepoints += [r['utc'] for r in finished]
  assert json.loads((ROOT/mode/'summary.json').read_text())['status']=='completed'
  assert not re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback|\bERROR\b',(ROOT/mode/'server.log').read_text(errors='replace'))
  for f in (ROOT/mode/'calls').glob(pattern):
   r=json.loads(f.read_text());c=r.get('condition','video');key=c,r['k'],r['call_id'];assert key not in records
   row=lookup[r['k'],r['call_id']];a=json.loads((f.parent/'request_audit.json').read_text());raw=f.parent/'response.raw.json';response=json.loads(raw.read_text());choice=response['choices'][0];msg=choice['message']
   assert choice['finish_reason']=='stop' and not msg.get('reasoning') and not msg.get('reasoning_content') and '<think' not in msg['content']
   actual=parse_answer(msg['content'],row['field_ids']);assert actual['predictions']==r['predictions'] and not actual['format_error'] and actual['not_visible']==actual['abstentions']==0
   assert a['call_id']==row['call_id'] and a['report_id']==row['report_id'] and a['field_ids']==row['field_ids']
   assert a['frozen_body_sha256']==row['body_sha256'] and a['messages_without_video']==messages(row,None)
   assert a['media']==pre['media'][row['report_id']]
   assert a['temperature']==0 and a['response_format']=={'type':'json_object'} and a['chat_template_kwargs']=={'enable_thinking':False} and a['mm_processor_kwargs']['do_resize'] is False
   assert response['usage']==r['usage']
   if c=='novideo':
    body=dict(model=a['model'],messages=messages(row,None),temperature=a['temperature'],max_tokens=a['max_tokens'],response_format=a['response_format'],chat_template_kwargs=a['chat_template_kwargs'],mm_processor_kwargs=a['mm_processor_kwargs'])
    assert hashlib.sha256(json.dumps(body).encode()).hexdigest()==a['payload_sha256']
   records[key]=r;hashes[str(raw.relative_to(ROOT))]=hashlib.sha256(raw.read_bytes()).hexdigest();lat[c]+=r['latency_s']
 expected=[('novideo',k,r['call_id']) for k in [1,4,8,16,32] for r in frozen[k]]+[('video',k,r['call_id']) for k in [32,16,8,4,1] for r in frozen[k] if ('video',k,r['call_id']) not in set(ordered['pilot'])]
 assert ordered['full']==expected and len(records)==6862
 fields=list(csv.DictReader((ROOT/'per_field.csv').open()));assert len(fields)==23360
 gt={(r['report_id'],r['field_id']):r['target'] for r in map(json.loads,(ROOT/'evaluation_only.jsonl').open())};counts=collections.Counter()
 for r in fields:
  source=records[r['condition'],int(r['batch_size']),r['call_id']];actual=source['predictions'][r['field_id']]
  assert r['prediction']==actual and r['target']==gt[r['report_id'],r['field_id']]
  assert (r['correct'].lower()=='true')==(actual==r['target'])
  counts[r['condition']+'_k'+r['batch_size']]+=int(actual==r['target'])
 date=lambda t:datetime.datetime.fromisoformat(t.replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).isoformat()
 result=dict(status='passed',calls=6862,targets_per_condition_k=2336,scored_fields=23360,reused_pilot_calls=37,exact_frozen_text_and_field_order=True,exact_full_schedule=True,all_raw_responses_reparsed=True,all_finish_stop=True,no_thinking=True,all_media_metadata_exact=True,all_novideo_payload_sha256_reconstructed=True,format_errors=0,not_visible=0,abstentions=0,oom_or_server_errors=0,correct_counts=dict(counts),api_latency_hours={k:v/3600 for k,v in lat.items()},api_allocation_equivalent_gpu_hours={k:4*v/3600 for k,v in lat.items()},first_call_finished_new_york=date(min(timepoints)),last_call_finished_new_york=date(max(timepoints)))
 (ROOT/'completion_audit.json').write_text(json.dumps(result,indent=2));(ROOT/'independent_raw_response_hashes.json').write_text(json.dumps(hashes,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
