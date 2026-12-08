"""Read saved evidence only; reconstruct reuse metadata in memory; no runner imports."""
import csv,hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
P=Path(__file__).resolve().parent
H=Path('/Users/jeremy/Documents/Codex/2026-10-06/git/outputs')
REF=H/'argon_reference_novideo_full73_20261112'
read_sources={}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
 b=p.read_bytes();read_sources[str(p)]=sha(b);return json.loads(b)
def utc(t):return datetime.fromtimestamp(t,timezone.utc).isoformat().replace('+00:00','Z')
ret=read(H/'argon_context_full_20261029/retained_call_hashes.json')
subset=read(H/'argon_context10_20261028/verified_results/verified_call_hashes.json')
assert ret==subset
with (REF/'historical_full_paired_comparison.csv').open() as f:
 pairs={(r['report_id'],r['field_id']):r for r in csv.DictReader(f) if r['condition']=='context_7'}
cs=[]
for f in sorted((H/'argon_context_20261028/evidence/calls').glob('*context7*.json')):
 d=read(f);assert d['condition']=='context_7'
 # This is exactly the documented run_subset.py copy transformation, NOT a new response.
 reused=dict(d,reused_from='/home/azureuser/Capstone-14/outputs/argon_context_20261028/calls/'+f.name)
 transformed=sha((json.dumps(reused,indent=2,ensure_ascii=False)+'\n').encode())
 assert transformed==ret[f.name]
 q=d['source_request'];fid=q['field_ids'][0];pair=pairs[q['report_id'],fid]
 assert json.loads(d['answer'])[fid]==pair['prediction']
 assert int(pair['prompt_tokens'])==d['usage']['prompt_tokens']
 assert int(pair['completion_tokens'])==d['usage']['completion_tokens_including_reasoning']
 assert int(pair['cached_tokens'])==d['usage']['cached_prompt_tokens']
 cs.append(dict(call_id=q['call_id'],source_path=str(f),started_utc=utc(d['started_unix']),provider_createTime=d['raw_response']['createTime'],finished_utc=utc(d['finished_unix']),response_modelVersion=d['raw_response']['modelVersion'],original_sha256=sha(f.read_bytes()),reused_metadata_sha256=transformed,full73_retained_hash_matches=True,full73_prediction_and_usage_matches=True,http_response_headers_saved=any('header' in k.lower() for k in d)))
assert len(cs)==8
# mtime is corroborative only; neither a call time nor a trusted end bound on its own.
fs=[]
for name in ['argon_context10_20261028/verified_results/summary.json','argon_context_full_20261029/summary.json','argon_context_full_20261029/completion_audit.json','argon_context_full_20261029/analysis.json','argon_context_full_20261029/retry_history.json']:
 f=H/name;d=read(f);s=f.stat()
 fs.append(dict(path=str(f),mtime_utc=utc(s.st_mtime),birthtime_utc=utc(s.st_birthtime),sha256=sha(f.read_bytes()),status=d.get('status') if isinstance(d,dict) else None,evidence_level='indirect_filesystem_metadata; timestamps can be copied or changed'))
git=subprocess.check_output(['git','log','--all','--format=%h %aI %cI %s','--','results/hd_epic_argon_reference_video_control_20261112','experiments/hd_epic_argon_reference_video_control_20261112'],cwd=P.parents[1],text=True)
for n in ['argon_context10_20261028/run_subset.py','argon_context10_20261028/pilot_adapter.py']:
 f=H/n;read_sources[str(f)]=sha(f.read_bytes())
evidence=dict(condition='HD-EPIC Argon video_ctx7; full73 2336 targets',direct_call_records_available=8,full_call_count=2336,first_observed_start=min(r['started_utc'] for r in cs),first_observed_provider_createTime=min(r['provider_createTime'] for r in cs),last_observed_provider_createTime=max(r['provider_createTime'] for r in cs),last_observed_finish=max(r['finished_utc'] for r in cs),exact_full_run_first_call='not established: earliest observed retained pilot call is not proof of full-run minimum',exact_full_run_last_call='not established',identity_proof='Apply exactly the existing run_subset.py reused_from metadata transformation in memory; SHA256 matches full73 retained manifest, which matches all640 verified subset hashes; also compare predictions and all token counts',calls=cs,file_timestamps=fs,git_history=git.splitlines(),access_checks={'azure_ssh':'reachable, authentication failed: Permission denied (publickey,password)','gcloud':'not installed; ~/.config/gcloud absent','vertex_billing_usage_exports':'no relevant saved export found in scoped Capstone roots','cloud_console':'Logs Explorer reached, but account required acceptance of Google Cloud Terms of Service; not accepted; no logs or billing records read','http_headers':'not saved in eight recovered retained records; provider JSON createTime used instead'},model_api_calls=0,gpu_used=False,cost_usd=0,source_hashes=read_sources)
(P/'h2_time_evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
with (P/'h2_confirmed_call_times.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(cs[0]),lineterminator='\n');w.writeheader();w.writerows(sorted(cs,key=lambda r:r['started_utc']))
print(json.dumps({k:evidence[k] for k in ['direct_call_records_available','first_observed_start','first_observed_provider_createTime','last_observed_provider_createTime','last_observed_finish']},indent=2))
