"""Offline reconstruction of performed stepNN_correct; never runs inference."""
import argparse,json,re,hashlib
from pathlib import Path
import numpy as np
RUNS=['k32_fwd_k8','k32_fwd_kall']

def parsed_bool(x):
 if isinstance(x,bool):return x
 if isinstance(x,str) and x.strip().lower() in ['true','false']:return x.strip().lower()=='true'
 return None

def read_truth(path):
 rows={}
 for line in path.read_text().splitlines():
  row=json.loads(line)
  if re.fullmatch(r'step\d+_correct',row['field_id']) and row.get('extra',{}).get('not_done_item') is False:
   key=(row['report_id'],row['field_id']);assert key not in rows;rows[key]=row
 return rows

def measures(rows,keys):
 target=np.array([rows[k]['target'] for k in keys],dtype=bool)
 pred=[parsed_bool(rows[k]['predicted']) for k in keys]
 pos=int(target.sum());neg=len(keys)-pos;assert pos and neg
 tp=sum(p is True and t for p,t in zip(pred,target));tn=sum(p is False and not t for p,t in zip(pred,target))
 return {'says_correct_percent':100*sum(p is True for p in pred)/len(keys),'balanced_accuracy_percent':50*(tp/pos+tn/neg),'accuracy_percent':100*(tp+tn)/len(keys),'non_boolean_or_abstention_answers':sum(p is None for p in pred),'n':len(keys),'truth_correct':pos,'truth_wrong':neg,'recordings':len(set(k[0] for k in keys))}

def score(rows,keys):
 point=measures(rows,keys);ids=sorted(set(k[0] for k in keys));by={r:[k for k in keys if k[0]==r] for r in ids};rng=np.random.default_rng(20261124)
 boots={m:[] for m in ['says_correct_percent','balanced_accuracy_percent']}
 for _ in range(2000):
  sample=[k for r in rng.choice(ids,len(ids),replace=True) for k in by[r]];values=measures(rows,sample)
  for m in boots:boots[m].append(values[m])
 point['ci95_recording_bootstrap']={m:np.percentile(v,[2.5,97.5]).tolist() for m,v in boots.items()}
 return point

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--evidence',type=Path,required=True);ap.add_argument('--baseline-only',action='store_true');a=ap.parse_args()
 root=Path(__file__).resolve().parent;manifest=json.loads((root/'gate3_workload_manifest.json').read_text());plans={p['source_run']:p for p in manifest['planned_runs']};locked=json.loads((root/'scoring_comparability_locked.json').read_text());eligible=sorted(map(tuple,locked['eligible_performed_step_fields']));assert len(eligible)==951
 result={'bootstrap_draws':2000,'bootstrap_seed':20261124,'bootstrap_unit':'recording (64, sampled with replacement)','results':{}}
 if not a.baseline_only:
  summary=json.loads((a.evidence/'summary.json').read_text());assert summary['status']=='completed' and summary['calls']==516
  assert not re.search(r'\bOOM\b|OutOfMemoryError|CUDA out of memory|Traceback',(a.evidence/'server.log').read_text(errors='replace')),'Server log failed final audit'
 for run in RUNS:
  truth=read_truth(root/'gate3_results_20261128/baseline'/f'{run}_field_scores.jsonl');assert len(truth)==952 and set(eligible)<=set(truth)
  baseline=measures(truth,eligible)
  for metric in ['says_correct_percent','balanced_accuracy_percent']:assert abs(baseline[metric]-locked[run][metric])<1e-10
  result['results']['32B_'+run]={'primary951':score(truth,eligible)}
  if a.baseline_only:continue
  runpath=a.evidence/run;reqs=[json.loads(l) for l in (runpath/'snapshot/requests.jsonl').read_text().splitlines()];expected={q['call_id']:q for q in reqs};found={};answers={}
  assert len(reqs)==len(expected)==plans[run]['calls']
  assert hashlib.sha256(json.dumps(reqs,sort_keys=True).encode()).hexdigest()==plans[run]['requests_sha256']
  for f in sorted((runpath/'responses').glob('*/result.json')):
   record=json.loads(f.read_text());assert record['passed'];cid=record['call_id'];assert cid in expected and cid not in found;found[cid]=record
   response=json.loads((f.parent/'response.json').read_text());content=json.loads(response['choices'][0]['message']['content']);q=expected[cid];assert set(q['field_ids'])<=set(content)
   for field in q['field_ids']:
    value=content[field]
    key=(q['report_id'],field);assert key not in answers;answers[key]=value
  assert set(found)==set(expected),(run,len(found),len(expected))
  assert len(answers)==3417
  rows={key:dict(row,predicted=answers[key]) for key,row in truth.items()}
  (runpath/'performed_step_scores.jsonl').write_text(''.join(json.dumps(row)+'\n' for key,row in sorted(rows.items())))
  result['results']['122B_'+run]={'primary951':score(rows,eligible),'supplement952':score(rows,sorted(rows)),'calls':len(found),'calls_with_extra_fields':sum(bool(r['checks']['extra_ids']) for r in found.values()),'output_fields':len(answers),'total_latency_s':sum(r['latency_s'] for r in found.values()),'total_input_tokens':sum(r['usage']['prompt_tokens'] for r in found.values()),'total_output_tokens':sum(r['usage']['completion_tokens'] for r in found.values())}
 a.evidence.mkdir(exist_ok=True,parents=True);(a.evidence/'scoring.json').write_text(json.dumps(result,indent=2))
 if not a.baseline_only:
  lines=['# Qwen3.5-122B-A10B GPTQ-Int4 — Gate3','', 'Completed452 forwardk8 calls and64 forwardkall calls with unchanged production video settings and enable_thinking=false. Primary scoring:951 performed steps (411true/540false),64 recordings.','', '| Model | k | Says-correct % (95% CI) | Balanced accuracy % (95% CI) |','|---|---|---:|---:|']
  for model in ['32B','122B']:
   for run,k in zip(RUNS,['8','all']):
    m=result['results'][model+'_'+run]['primary951'];cells=[]
    for metric in ['says_correct_percent','balanced_accuracy_percent']:
     lo,hi=m['ci95_recording_bootstrap'][metric];cells.append(f"{m[metric]:.2f} [{lo:.2f}, {hi:.2f}]")
    lines.append(f"| {model} | {k} | {cells[0]} | {cells[1]} |")
  lines+=['','Truth says-correct43.22%. Argon user-provided references: balanced accuracy69.3% (k8)/67.9% (kall), says-correct~44% at kall; these are references, not new measurements.','', 'CIs:2000 recording resamples with replacement, seed20261124; each draw includes every performed step in each sampled recording. Non-boolean/abstention answers (including allowed not_visible) count as wrong, with counts in scoring.json. Extra response keys are preserved and reported separately; only requested fields are scored. Supplementary all952-performed-step results are also in scoring.json. CIs are recomputed with the same paired recording draws for these metrics; legacy mean estimates are reproduced exactly.','', 'The comparison tests whether full-report responses collapse toward default answers. Capacity/JSON success alone does not establish answer quality.','', 'Runtime: TP4, max_model_len262144, gpu_memory_utilization0.60, max_num_seqs1, max_num_batched_tokens8192, BF16 KV, eager, expandable_segments:True and garbage_collection_threshold0.75. Official pinned GPTQ-Int4 weights; separate environment. No production sampling/resolution/budget reductions.','', 'Evidence: raw responses and request audits in each run/responses, frozen requests/config/reports in snapshot, reconstructed performed_step_scores.jsonl, full server.log/launch.json/summary.json, and scoring.json.','', 'No deletions or Qwen3.8 weights were authorized. Next step requires explicit disk-cleanup approval before the27B download.']
  (a.evidence/'gate3_report.md').write_text('\n'.join(lines)+'\n')
 print(json.dumps(result,indent=2))

if __name__=='__main__':
 assert parsed_bool(True) is True and parsed_bool(' FALSE ') is False and parsed_bool(None) is None and parsed_bool(1) is None
 test={('a','x'):{'target':True,'predicted':True},('b','x'):{'target':False,'predicted':False}}
 assert measures(test,list(test))['balanced_accuracy_percent']==100
 test[('b','x')]['predicted']=None;assert measures(test,list(test))['balanced_accuracy_percent']==50
 main()
