"""Offline, stdlib-only audit. Reads saved artifacts; never imports experiment runners."""
import csv, gzip, hashlib, json, os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
REPO = OUT.parents[1]
HIST = Path(os.environ.get('CAPSTONE_HIST_OUTPUTS', '/Users/jeremy/Documents/Codex/2026-10-06/git/outputs'))
CAP = Path(os.environ.get('CAPSTONE_WORKSPACE', '/Users/jeremy/Documents/ChatGPT/Capstone'))
OLD = Path(os.environ.get('CAPSTONE_REFERENCE_REPO', '/Users/jeremy/Documents/Codex/2026-10-06/git/work/argon-reference-novideo-20261112'))
NV = HIST / 'argon_reference_novideo_full73_20261112'
PUB = OLD / 'results/hd_epic_argon_reference_video_control_20261112/full73'
sources = {}
def record(p):
    p = Path(p)
    if str(p) not in sources:
        sources[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p
def j(p): return json.loads(record(p).read_text())
def jl(p):
    p=record(p)
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:
        return [json.loads(x) for x in f if x.strip()]
def table(p):
    with record(p).open(encoding='utf-8-sig') as f: return list(csv.DictReader(f))
def iso(x): return datetime.fromtimestamp(x, timezone.utc).isoformat().replace('+00:00','Z')
def dump(name, value): (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def savecsv(name, rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=keys,lineterminator="\n"); w.writeheader(); w.writerows({k:json.dumps(v,ensure_ascii=False,sort_keys=True) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rows)
def wire_summary(ds, bodykey):
    cfg=Counter(json.dumps(bodykey(d).get('generationConfig',{}),sort_keys=True) for d in ds)
    return dict(cfg)

def base(i,dataset,model,condition,n):
    return dict(id=i,dataset=dataset,model=model,condition=condition,targets=n,timezone='UTC',first_call_start='無紀錄',last_call_start='無紀錄',last_call_finish='無紀錄',date_evidence='實際 call 時間戳',logical_calls=n,successes=n,final_failures=0,failed_attempts='無紀錄',retry_attempts='無紀錄',total_attempts='無紀錄',weight_source='不適用',weight_revision='不適用',framework='不適用',launch_settings='不適用')

# HD-EPIC canonical cohort and all four outcome checks.
histpair=table(NV/'historical_full_paired_comparison.csv')
ctx=[r for r in histpair if r['condition']=='context_7']
assert len(ctx)==2336 and len({(r['report_id'],r['field_id']) for r in ctx})==2336
cohort={(r['report_id'],r['field_id']) for r in ctx}
original_all=table(NV/'historical_single_predictions.csv')
original=[r for r in original_all if (r['report_id'],r['field_id']) in cohort]
assert {(r['report_id'],r['field_id']) for r in original}==cohort
bs={}
for r in original:
    f=HIST/'vertex_argon_full_size1_20261026/evidence/calls'/(r['call_id'].replace('::','__').replace('=','-')+'.json')
    d=j(f); fs=d['field_scores']; assert len(fs)==1
    s=fs[0]; assert (s['report_id'],s['field_id'])==(r['report_id'],r['field_id'])
    assert s['prediction']==r['prediction']
    bs[(r['report_id'],r['field_id'])]=(f,d)
rows=[]
a=base('H1','HD-EPIC','Argon','video_single',2336)
ds=[x[1] for x in bs.values()]
first=min(ds,key=lambda d:d['started_unix']); last=max(ds,key=lambda d:d['started_unix'])
a.update(run_path=str(HIST/'vertex_argon_full_size1_20261026/evidence/calls')+' [historical_single_predictions.csv 所列2336 calls]',score_path=str(NV/'historical_single_predictions.csv'),first_call_start=iso(first['started_unix']),last_call_start=iso(last['started_unix']),last_call_finish=iso(max(d['finished_unix'] for d in ds)),timestamp_source='原始 JSON #started_unix / finished_unix（Unix epoch seconds → UTC）',model_id='gemini-4-argon',response_version=dict(Counter(d['raw_response'].get('modelVersion',d.get('response_model','無紀錄')) for d in ds)),endpoint=first['wire_input']['url'],region='global',call_mode='線上 POST generateContent；非 Batch',generation=wire_summary(ds,lambda d:d['wire_input']['body']),settings_evidence='實際 wire_input.body.generationConfig；source_request.model/generation 只是來源中介資料',input_tokens=sum(d['usage']['prompt_tokens'] for d in ds),cached_tokens=sum(d['usage']['cached_prompt_tokens'] for d in ds),output_tokens_including_thinking=sum(d['usage']['completion_tokens_including_reasoning'] for d in ds),correct=sum(d['correct'] for d in ds))
assert a['correct']==1402
rows.append(a)
b=base('H2','HD-EPIC','Argon','video_ctx7',2336)
b.update(run_path='/home/azureuser/Capstone-14/outputs/argon_context_full_20261029/calls [condition=context_7；包含retained子集]',score_path=str(NV/'historical_full_paired_comparison.csv')+'#condition=context_7',date_evidence='僅有間接日期：argon_context_20261028 → context10_20261028 → context_full_20261029；retry_history 含20261030/20261103；非call時間',timestamp_source='本機full73逐題匯出不含call時間；原VM連線拒絕',model_id='gemini-4-argon',response_version='既有 analyze_full.py 驗證 startswith gemini-4-argon；2336筆精確modelVersion未保留於本機匯出',endpoint=a['endpoint'],region='global',call_mode='線上；native Vertex runner（來源README，未重讀完整wire）',generation={'thinkingLevel':'MEDIUM','maxOutputTokens':32768,'responseMimeType':'application/json','temperature':'未指定（來源README）'},settings_evidence='design.json / README / analyze_full.py；來源中介資料，非本次2336筆原wire驗證',input_tokens=sum(int(r['prompt_tokens']) for r in ctx),cached_tokens=sum(int(r['cached_tokens']) for r in ctx),output_tokens_including_thinking=sum(int(r['completion_tokens']) for r in ctx),correct=sum(r['correct']=='True' for r in ctx))
assert b['correct']==1572
retry=j(HIST/'argon_context_full_20261029/retry_history.json')
b['failed_attempts']='至少'+str(sum('context7=' in r['call_id'] for r in retry))+'（full expansion已列；retained歷史2次未分條件）'
b['retry_attempts']='至少6；完整數無紀錄'; b['total_attempts']='至少2342'
for p in ['README.md','design.json','analyze_full.py','summary.json']:record(HIST/'argon_context_full_20261029'/p)
if (OUT/'h2_time_evidence.json').exists():
    extra=j(OUT/'h2_time_evidence.json')
    b['date_evidence']='部分實際時間：8/2336 retained calls 有provider createTime；全run首末仍無紀錄，完成時間僅間接mtime'
    b['recovered_call_count']=extra['direct_call_records_available']
    b['first_recovered_call_start_not_full_minimum']=extra['first_observed_start']
    b['last_recovered_call_finish_not_full_maximum']=extra['last_observed_finish']
    b['followup_evidence']='h2_time_evidence.json; h2_time_followup.md'
rows.append(b)
nds=jl(PUB/'experiment_log.jsonl.gz')
summary=j(PUB/'summary.json'); failures=summary['archived_failed_attempts']
for condition,i,expected in [('single','H3',620),('context_7','H4',817)]:
    ds=[d for d in nds if d['request']['condition']==condition]
    assert len(ds)==2336 and {(d['request']['report_id'],d['request']['field_id']) for d in ds}==cohort
    first=min(ds,key=lambda d:d['started_unix']);last=max(ds,key=lambda d:d['started_unix'])
    r=base(i,'HD-EPIC','Argon','novideo_'+('single' if condition=='single' else 'ctx7'),2336)
    count=sum(('novideo-'+condition+'=') in d['call_id'] for d in failures)
    r.update(run_path=str(NV/'execution_20261112/calls')+' [request.condition='+condition+']',score_path=str(PUB/'experiment_log.jsonl.gz'),first_call_start=iso(first['started_unix']),last_call_start=iso(last['started_unix']),last_call_finish=iso(max(d['finished_unix'] for d in ds)),timestamp_source='experiment_log.jsonl.gz #started_unix / finished_unix（Unix epoch seconds → UTC；包含retained原call）',model_id='gemini-4-argon',response_version=dict(Counter(d['raw_response'].get('modelVersion',d.get('response_model','無紀錄')) for d in ds)),endpoint=first['wire_url'],region='global',call_mode='線上 POST generateContent；非 Batch',generation=wire_summary(ds,lambda d:d['request']['body']),settings_evidence='實際 request.body.generationConfig',failed_attempts=count,retry_attempts=count,total_attempts=2336+count,input_tokens=sum(d['usage']['prompt_tokens'] for d in ds),cached_tokens=sum(d['usage']['cached_prompt_tokens'] for d in ds),output_tokens_including_thinking=sum(d['usage']['completion_including_reasoning'] for d in ds),correct=sum(d['correct'] for d in ds))
    assert r['correct']==expected
    rows.append(r)
assert sum(r['failed_attempts'] for r in rows if r['id'] in ['H3','H4'])==18
# Exact cross-export identity for HD historical predictions.
paired=table(PUB/'paired_predictions.csv')
assert len(paired)==2336
ctxmap={(x['report_id'],x['field_id']):x for x in ctx}
nvmap={(d['request']['report_id'],d['request']['field_id'],d['request']['condition']):d for d in nds}
for x in paired:
    key=(x['report_id'],x['field_id'])
    assert x['video_single_prediction']==json.loads(bs[key][1]['answer'])[key[1]]
    assert x['video_context7_prediction']==ctxmap[key]['prediction']
    assert x['novideo_single_prediction']==nvmap[key+('single',)]['prediction']
    assert x['novideo_context7_prediction']==nvmap[key+('context_7',)]['prediction']
# CC4D prior VM read-only summaries, explicitly not a new live observation.
record(REPO/'results/model_settings_audit_20261207/settings.csv')
prior=j(OUT/'prior_call_evidence.json')
inv=j(CAP/'capacity_audit/log_inventory.json')
for model,prefix in [('Argon','fs_argon'),('Qwen3-VL-32B','fsnv_qwen')]:
    matches=[d for d in prior if d['model']==model]; assert len(matches)==4
    for c in sorted(matches,key=lambda x:x['remote_verification']['run_file']):
        v=c['remote_verification'];runpath=Path(v['run_file']).parent
        cond=runpath.name.replace('ref_argon_','').replace('ref_qwen_nonv_','')
        scores=jl(REPO/'results/cc4d_reference_v1'/f'{prefix}_{cond}.jsonl.gz')
        assert len(scores)==1528 and len({x['report_id'] for x in scores})==1528
        r=base(('A' if model=='Argon' else 'Q')+str(len([x for x in rows if x['model']==model and x['dataset']=='CC4D'])+1),'CC4D',model,cond,1528)
        settings={k:x[0]['value'] for k,x in c['settings'].items()}
        r.update(run_path=str(runpath),score_path=f'results/cc4d_reference_v1/{prefix}_{cond}.jsonl.gz',first_call_start=c['first_call_started_at'],last_call_start=c['last_call_started_at'],last_call_finish=c['last_call_finished_at'],timestamp_source=c['first_call_source']+' ; '+c['last_call_source']+' ; attempts[].ended_at（20261207既有唯讀查核，非本次live）',model_id=settings['model_id'],response_version=v['model_version_evidence'],endpoint=settings['endpoint'],region=settings['region'],call_mode='線上 generateContent（非Batch）' if model=='Argon' else '本機vLLM OpenAI相容線上server；非Batch',generation=v['request_generations'],settings_evidence='凍結 snapshot/requests.jsonl#generation；實際送入adapter的request，無完整HTTP wire，不能直接稱服務端有效設定',total_attempts=v['raw_attempts'],failed_attempts=v['raw_attempts']-1528,retry_attempts=v['raw_attempts']-1528,correct=sum(x['correct'] for x in scores),input_tokens='本次未另行彙整（此組同時期）',cached_tokens='本次未另行彙整',output_tokens_including_thinking='本次未另行彙整',run_sha256=v['run_sha256'])
        if model!='Argon':
            runs=[x for x in inv['runs'] if x['path']==str(runpath)];assert len(runs)==1
            run=runs[0]['run']; raw=[x for x in inv['rows'] if x['run']==str(runpath)]
            assert len(raw)==1528 and all(x['attempt']['outcome']=='success' for x in raw)
            assert min(x['attempt']['started_at'] for x in raw)==r['first_call_start']
            assert all(x['request']['generation']==run['generation']==v['request_generations'][0]['value'] for x in raw)
            r.update(weight_source='無紀錄：歷史run未凍結權重來源/本機weight path',weight_revision='無紀錄',framework='vLLM；歷史版本無紀錄',launch_settings={'provider_info':run['provider_info'],'session_policy':run['sessions'][0]['policy'],'server_argv':'無紀錄','server_environment_versions':'無紀錄'},thinking='request未記錄thinking開關；不能以新版oracle server補填')
        else:r['thinking']='凍結request未記錄thinking level；不能稱關閉'
        rows.append(r)
assert len(rows)==12
# Cost replay: exactly the four HD cells; retain observed cache-hit amounts, not a promised future hit rate.
cost=[]
for r in rows[:4]:
    I,C,O=(r[k] for k in ['input_tokens','cached_tokens','output_tokens_including_thinking'])
    assert 0<=C<=I
    cost.append(dict(id=r['id'],condition=r['condition'],calls=2336,input_tokens=I,cached_tokens=C,output_tokens_including_thinking=O,no_cache_usd=(4*I+20*O)/1e6,observed_cache_replay_usd=(4*(I-C)+.2*C+20*O)/1e6))
tot={k:sum(x[k] for x in cost) for k in ['calls','input_tokens','cached_tokens','output_tokens_including_thinking','no_cache_usd','observed_cache_replay_usd']}
for r in cost:
    r.update(no_cache_50pct_credit_usd=r['no_cache_usd']*.5,observed_cache_50pct_credit_usd=r['observed_cache_replay_usd']*.5)
savecsv('cost_estimate.csv',cost)
dump('cost_totals.json',tot)
savecsv('runs.csv',rows); dump('runs.json',rows)
# Every pair: separation is elapsed time from earlier interval end to later interval start.
pairs=[]
for group in [('HD-EPIC','Argon'),('CC4D','Argon'),('CC4D','Qwen3-VL-32B')]:
    rs=[r for r in rows if (r['dataset'],r['model'])==group]
    for i,a in enumerate(rs):
        for b in rs[i+1:]:
            r=dict(dataset=group[0],model=group[1],condition_a=a['condition'],condition_b=b['condition'])
            if any(x['first_call_start']=='無紀錄' for x in [a,b]):r['interval_gap_days']='無法精算：HD有影片ctx7僅有間接日期'
            else:
                dt=lambda s:datetime.fromisoformat(s.replace('Z','+00:00'))
                early,late=sorted([a,b],key=lambda x:dt(x['first_call_start']))
                r['interval_gap_days']=max(0,(dt(late['first_call_start'])-dt(early['last_call_finish'])).total_seconds()/86400)
                r['first_start_gap_days']=abs((dt(a['first_call_start'])-dt(b['first_call_start'])).total_seconds())/86400
            pairs.append(r)
savecsv('condition_pairs.csv',pairs)
# Confirm exact same 73 media byte hashes for potential scheduling with k8/k32.
media=table(CAP/'.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/media_audit.csv')
sha={r['report_id']:r['original_sha256'] for r in media};same=0
for pair,(f,d) in bs.items():
    assert d['canonical_clip']['clip_sha256']==sha[pair[0]];same+=1
pilot=j(CAP/'.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/pilot_summary.json')
dump('verification.json',{'run_count':12,'HD_target_identity':2336,'HD_correct_counts':[r['correct'] for r in rows[:4]],'HD_sameday_media_hash_matches':same,'Qwen_nonv_raw_inventory_successes':6112,'prior_evidence_date':'2026-12-07','VM_read_this_audit':'both SSH connections refused; no remote writes','model_api_calls':0,'gpu_used':False,'sameday_existing_pilot_calls':pilot['completed_calls'],'sameday_phase3_started_at_pilot_snapshot':pilot['phase3_started']})
savecsv('source_hashes.csv',[{'path':p,'sha256':s} for p,s in sorted(sources.items())])
print(json.dumps({'runs':len(rows),'HD_cost_totals':tot,'media_matches':same,'correct':[(r['id'],r['condition'],r['correct']) for r in rows]},ensure_ascii=False))
