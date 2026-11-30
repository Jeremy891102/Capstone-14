"""Fail closed on incomplete E/F evidence, unequal prompts/media or token-count mismatches."""
from pathlib import Path
import json,re,hashlib,sys,importlib.metadata
p=Path(__file__).resolve().parent;o=p/'repository/experiments/qwen35_gate3_audit_20261129';read=lambda f:json.loads(f.read_text());work=read(p/'F_workload.json');expected={x['request']['call_id']:x for x in work};assert len(expected)==100;result={'F':{},'E':{},'scoring_environment':{'python':sys.version,'numpy':importlib.metadata.version('numpy'),'scipy':importlib.metadata.version('scipy')}}
for model in ['122B','32B']:
 root=p/f'F_{model}';summary=read(root/'summary.json');assert summary['status']=='completed' and summary['calls']==100 and summary['format_error_calls']==0;counts={x['call_id']:x for x in read(o/f'cpu_audit/F_{model}_cpu_counts.json')};found={};completions=[];formats=[]
 for f in (root/'responses').glob('*/result.json'):
  r=read(f);cid=r['call_id'];assert cid in expected and cid not in found;found[cid]=r;a=read(f.parent/'request_audit.json');q=expected[cid]['request'];assert a['source_request']==q and a['media']==expected[cid]['media'];assert a['messages'][0]['content']==q['system'] and a['messages'][1]['content'][-1]['text']==q['user'];assert a['response_format']=={'type':'json_object'} and a['temperature']==0 and a['max_tokens']==8192;assert r['usage']['prompt_tokens']==counts[cid]['input_tokens'];assert not r['format_errors'];d=read(f.parent/'response.json');assert d['choices'][0]['finish_reason']=='stop';v=json.loads(d['choices'][0]['message']['content']);assert set(v)==set(q['field_ids']);completions.append(r['usage']['completion_tokens'])
  if model=='122B':assert a['chat_template_kwargs']=={'enable_thinking':False}
  else:assert 'chat_template_kwargs' not in a
 assert set(found)==set(expected);assert max(completions)<4096;log=(root/'server.log').read_text(errors='replace');assert not re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback',log)
 result['F'][model]={'calls':100,'exact_workload_prompt_and_media_matches':100,'exact_CPU_input_token_matches':100,'format_error_calls':0,'finish_reason_stop':100,'max_output_tokens_actual':max(completions),'min_output_tokens_actual':min(completions),'OOM_or_traceback':False,'launch':read(root/'launch.json')}
# Matching media geometry across models.
a={x['call_id']:x for x in read(o/'cpu_audit/F_122B_cpu_counts.json')};b={x['call_id']:x for x in read(o/'cpu_audit/F_32B_cpu_counts.json')};assert all(a[k]['video_tokens']==b[k]['video_tokens'] and a[k]['grid_thw']==b[k]['grid_thw'] for k in a)
ew=read(p/'E_workload.json');expectedE={x['request']['call_id']:x['request'] for x in ew};found=set()
for f in (p/'E_122B/responses').glob('*/request_audit.json'):
 a=read(f);q=a['source_request'];assert q==expectedE[q['call_id']];assert a['media'] is None and a['messages'][1]['content']==[{'type':'text','text':q['user']}];assert a['messages'][0]['content']==q['system'];found.add(q['call_id'])
assert found==set(expectedE) and len(found)==37;assert read(p/'E_122B/summary.json')['status']=='completed';assert not read(p/'E_semantic_format_audit.json')['bad_type_calls'];result['E']={'calls':37,'exact_prompt_order_preserved':True,'video_removed':True,'bad_type_calls':0}
f=read(o/'F_scoring.json');assert f['bootstrap_draws']==2000 and f['seed']==20261124
for model in ['122B','32B']:
 z=f['models'][model];assert z['primary80_no_order']['n']==80 and z['primary80_no_order']['truth_correct']==40 and z['all100']['n']==100
for q in [o/'report.md',o/'README.md',o/'F_step_type_accuracy.csv']:assert q.is_file() and q.stat().st_size>0
text=(o/'report.md').read_text();assert all(('**'+x+'．') in text for x in 'ABCDEF')
missing=[]
for link in re.findall(r'\]\(([^)]+)\)',text):
 if '://' not in link and not (o/link).exists():missing.append(link)
assert not missing,missing
for path in o.rglob('*.py'):compile(path.read_text(),str(path),'exec')
(o/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps({'E_calls':37,'F_calls_each':100,'exact_F_input_matches_each':100,'format_errors':0,'max_completion_tokens':{m:result['F'][m]['max_output_tokens_actual'] for m in result['F']},'report_links':'all present'},indent=2))
