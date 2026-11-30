"""Offline paired analysis; refuses incomplete sweeps. Run in existing report env."""
import csv,json,pathlib,hashlib,collections
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=pathlib.Path(__file__).resolve().parent
KS=[1,4,8,16,32]

def readcsv(p):return list(csv.DictReader(p.open()))
def writecsv(p,rs):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
def main():
 pre=json.loads((ROOT/'preflight.json').read_text());estimate=json.loads((ROOT/'pilot_estimate_v2.json').read_text())
 assert json.loads((ROOT/'full/summary.json').read_text())['status']=='completed','Full sweep incomplete'
 frozen={k:[json.loads(l) for l in (ROOT/f'k{k}.jsonl').open()] for k in KS}
 gt={(r['report_id'],r['field_id']):r['target'] for r in map(json.loads,(ROOT/'evaluation_only.jsonl').open())}
 videos=sorted({r for r,f in gt});assert len(videos)==73
 indices=np.random.default_rng(20261027).integers(0,73,(10000,73))
 np.save(ROOT/'bootstrap_indices.npy',indices)
 def est(a):
  a=np.asarray(a,dtype=float);lo,hi=np.quantile(a[indices].mean(axis=1),[.025,.975]);return [float(x*100) for x in [a.mean(),lo,hi]]
 records={};calls=[];raw_hashes={}
 for p in list((ROOT/'pilot/calls').glob('k*/*/record.json'))+list((ROOT/'full/calls').glob('*/*/*/record.json')):
  r=json.loads(p.read_text());condition=r.get('condition','video');key=condition,int(r['k']),r['call_id'];assert key not in records;records[key]=r;calls.append({k:r.get(k) for k in ['condition','k','call_id','report_id','latency_s','format_error','not_visible','abstentions']});calls[-1]['condition']=condition
  raw=p.parent/'response.raw.json';raw_hashes[str(raw.relative_to(ROOT))]=hashlib.sha256(raw.read_bytes()).hexdigest()
 assert len(records)==6862 and collections.Counter(c for c,k,i in records)=={'video':3431,'novideo':3431}
 fields=[];failures=[]
 for condition in ['video','novideo']:
  for k in KS:
   selected=[]
   for row in frozen[k]:
    r=records[condition,k,row['call_id']];selected.append(r)
    for pos,fid in enumerate(row['field_ids'],1):
     prediction=r['predictions'].get(fid)
     # Malformed calls remain in denominator; no inferred/repaired answers.
     correct=not r['format_error'] and prediction==gt[row['report_id'],fid]
     fields.append(dict(model='qwen35_122b',condition=condition,batch_size=k,report_id=row['report_id'],field_id=fid,call_id=row['call_id'],position=pos,target=gt[row['report_id'],fid],prediction=json.dumps(prediction) if not isinstance(prediction,str) else prediction,correct=bool(correct),format_error=r['format_error']))
   failures.append(dict(condition=condition,batch_size=k,calls=len(selected),format_error_calls=sum(r['format_error'] for r in selected),not_visible_fields=sum(r['not_visible'] for r in selected),abstention_fields=sum(r['abstentions'] for r in selected)))
 writecsv(ROOT/'per_field.csv',fields);writecsv(ROOT/'per_call.csv',calls);writecsv(ROOT/'failure_counts.csv',failures)
 argonroot=ROOT.parents[1]/'results/hd_epic_argon_novideo_batching_20261125'
 argonvideo=readcsv(argonroot/'baseline_per_field.csv');argonnovideo=readcsv(argonroot/'per_field.csv');q32=readcsv(ROOT/'qwen32b_video_per_field.csv')
 arrays={}
 for model,condition,rs in [('qwen35_122b','video',[r for r in fields if r['condition']=='video']),('qwen35_122b','novideo',[r for r in fields if r['condition']=='novideo']),('argon','video',argonvideo),('argon','novideo',argonnovideo),('qwen32b','video',q32)]:
  for k in KS:
   sub=[r for r in rs if int(r['batch_size'])==k];assert len(sub)==2336
   assert {(r['report_id'],r['field_id']) for r in sub}==set(gt)
   arrays[model,condition,k]=np.array([sum(str(r['correct']).lower()=='true' for r in sub if r['report_id']==v)/32 for v in videos])
 summaries=[];contrasts=[];pervideo=[]
 for model in ['qwen35_122b','argon','qwen32b']:
  for k in KS:
   for condition in ['video','novideo','gain']:
    if condition=='gain':
     if (model,'novideo',k) not in arrays:continue
     a=arrays[model,'video',k]-arrays[model,'novideo',k]
    elif (model,condition,k) not in arrays:continue
    else:a=arrays[model,condition,k]
    point,low,high=est(a);summaries.append(dict(model=model,batch_size=k,condition=condition,estimate_pct_or_pp=point,ci_low=low,ci_high=high))
    for v,value in zip(videos,a):pervideo.append(dict(model=model,batch_size=k,condition=condition,report_id=v,value=float(value)))
  for later,earlier in [(8,1),(32,8)]:
   deltas={c:arrays[model,c,later]-arrays[model,c,earlier] for c in ['video','novideo'] if (model,c,later) in arrays}
   if 'novideo' in deltas:deltas['gain']=deltas['video']-deltas['novideo']
   for condition,a in deltas.items():
    point,low,high=est(a);contrasts.append(dict(model=model,contrast=f'k{later}-k{earlier}',condition=condition,estimate_pp=point,ci_low=low,ci_high=high))
 writecsv(ROOT/'accuracy_summary.csv',summaries);writecsv(ROOT/'contrasts.csv',contrasts);writecsv(ROOT/'per_video.csv',pervideo)
 # Verify same sorted video order/RNG exactly reproduce the frozen Argon report.
 expected=readcsv(argonroot/'accuracy_summary.csv')
 for r in expected:
  for c in ['video','novideo','gain']:
   actual=next(s for s in summaries if s['model']=='argon' and s['batch_size']==int(r['batch_size']) and s['condition']==c)
   for a,b in [('estimate_pct_or_pp',c+'_pct_or_pp'),('ci_low',c+'_ci_low'),('ci_high',c+'_ci_high')]:assert abs(actual[a]-float(r[b]))<1e-9
 biases=[];positions=[]
 # Compare all available models with the same position mapping.
 position={(k,r['call_id'],fid):i for k,rs in frozen.items() for r in rs for i,fid in enumerate(r['field_ids'],1)}
 for model,c,rs in [('qwen35_122b',c,[r for r in fields if r['condition']==c]) for c in ['video','novideo']]+[('argon','video',argonvideo),('argon','novideo',argonnovideo),('qwen32b','video',q32)]:
  for k in KS:
   sub=[r for r in rs if int(r['batch_size'])==k]
   for option in list('ABCDE')+['other']:
    count=sum((r['prediction']==option) if option!='other' else (r['prediction'] not in list('ABCDE')) for r in sub)
    truth=sum(r['target']==option for r in sub)
    biases.append(dict(model=model,condition=c,batch_size=k,option=option,predicted_count=count,predicted_proportion=count/2336,target_count=truth,target_proportion=truth/2336))
   for lo,hi in [(1,8),(9,16),(17,32)]:
    group=[r for r in sub if lo<=position[k,r['call_id'],r['field_id']]<=hi]
    positions.append(dict(model=model,condition=c,batch_size=k,positions=f'{lo}-{hi}',fields=len(group),correct=sum(str(r['correct']).lower()=='true' for r in group),accuracy_pct=100*sum(str(r['correct']).lower()=='true' for r in group)/len(group) if group else 'NA'))
 writecsv(ROOT/'option_distribution.csv',biases);writecsv(ROOT/'position_accuracy.csv',positions)
 fig,axes=plt.subplots(1,3,figsize=(15,4.3),sharey=True)
 for ax,model,title in zip(axes,['qwen35_122b','argon','qwen32b'],['Qwen3.5-122B-A10B (GPTQ-Int4)','Argon','Qwen3-VL-32B']):
  for c,label,color in [('video','Video','#2878b5'),('novideo','No video','#e1812c'),('gain','Video gain (pp)','#299447')]:
   sub=[s for s in summaries if s['model']==model and s['condition']==c]
   if not sub:continue
   values=[s['estimate_pct_or_pp'] for s in sub];ax.plot(KS,values,'o-',label=label,color=color);ax.fill_between(KS,[s['ci_low'] for s in sub],[s['ci_high'] for s in sub],alpha=.13,color=color)
  ax.set_title(title);ax.set_xscale('log',base=2);ax.set_xticks(KS,KS);ax.set_xlabel('Questions per call (k)');ax.axhline(0,color='gray',lw=.5);ax.grid(alpha=.2);ax.legend(fontsize=8)
 axes[0].set_ylabel('Accuracy (%) / video gain (pp)');axes[2].text(.03,.03,'No matched no-video sweep found',transform=axes[2].transAxes,fontsize=8)
 fig.tight_layout();fig.savefig(ROOT/'accuracy_and_video_gain.png',dpi=180);fig.savefig(ROOT/'accuracy_and_video_gain.svg');plt.close(fig)
 def fmt(r):return f"{r['estimate_pct_or_pp']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}]"
 lines=['# Qwen3.5-122B HD-EPIC k-sweep','', '結論：'+next(f"k32−k8 的影片增益變化為 {r['estimate_pp']:+.2f} pp，95% CI [{r['ci_low']:.2f}, {r['ci_high']:.2f}]。" for r in contrasts if r['model']=='qwen35_122b' and r['condition']=='gain' and r['contrast']=='k32-k8'),'','| 模型 | k | 有影片 % [95% CI] | 無影片 % [95% CI] | 影片增益 pp [95% CI] |','|---|---:|---:|---:|---:|']
 for model in ['qwen35_122b','argon','qwen32b']:
  for k in KS:
   cells=[]
   for c in ['video','novideo','gain']:
    r=next((s for s in summaries if s['model']==model and s['batch_size']==k and s['condition']==c),None);cells.append(fmt(r) if r else '未找到')
   lines.append('| '+ ' | '.join([model,str(k)]+cells)+' |')
 lines+=['','![Accuracy and paired video gain](accuracy_and_video_gain.png)','','| 模型 | 對比 | 條件 | 差 pp [95% CI] |','|---|---|---|---:|']
 for r in contrasts:lines.append(f"| {r['model']} | {r['contrast']} | {r['condition']} | {r['estimate_pp']:+.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}] |")
 lines+=['','73 影片×32共同 localization targets；五個 k 的 call_id、題目與順序逐筆核對。以影片 bootstrap 10,000 次，seed 20261027，percentile 95% CI；所有模型與條件共用 bootstrap_indices.npy，已精確重現 Argon 舊報告。未校正多重比較。','', '122B：既有官方 GPTQ-Int4；TP4、gpu_memory_utilization=0.60、max_model_len=262144、BF16 KV、expandable_segments:True,garbage_collection_threshold:0.75；enable_thinking=false、temperature=0、JSON object、max_tokens=2048。480×480、2fps、全幀、原始時間窗口；Case D do_resize=false。凍結 system/user 含 Video head_cam 標籤逐字保留；無影片僅移除影片 content item。','', '格式錯誤呼叫內所有題目計錯，not_visible、棄答及缺少答案計錯，不排除分母、不修補或重試；數量見 failure_counts.csv。選項分布及真實分布見 option_distribution.csv；call 內 1–8／9–16／17–32 位置準確率見 position_accuracy.csv，無該位置標 NA。','', '與 Argon 的已知差異：模型及量化；122B 關閉 thinking，Argon MEDIUM；122B temperature=0，Argon 未自行設定 temperature；122B max_tokens=2048，Argon maxOutputTokens=32768。Argon 有影片 run 日期10/26–10/28、無影片k1為11/12、其他k為11/25；122B實際日期見 pilot/full events.jsonl（本次2026-11-30起）。非同時期收集，CI不涵蓋供應商漂移或推論協定系統性誤差。32B為既有11月baseline，僅有影片；來源與核對見 qwen32b_inventory.json。','',f"試跑冷啟動 {estimate['cold_s']:.3f}s，後續平均 {estimate['warm_mean_s']:.3f}s，完整有影片外推 {estimate['video_wall_hours']:.2f} 小時（4卡合計 {estimate['video_gpu_hours']:.2f} A100 GPU-hours）。逐call延遲與快取證據見 pilot_estimate.json。37個試跑call已計入，未重跑。"]
 lines+=['','格式與特殊答案計數：','','| 條件 | k | 格式錯誤 calls | not_visible 題數 | 棄答題數 |','|---|---:|---:|---:|---:|']
 for r in failures:lines.append(f"| {r['condition']} | {r['batch_size']} | {r['format_error_calls']} | {r['not_visible_fields']} | {r['abstention_fields']} |")
 lines+=['','122B選項偏向：每格為「預測比例% / 真實比例%」，其他含not_visible、棄答或非法值。','','| 條件 | k | A | B | C | D | E | 其他 |','|---|---:|---:|---:|---:|---:|---:|---:|']
 for c in ['video','novideo']:
  for k in KS:
   rs=[r for r in biases if r['model']=='qwen35_122b' and r['condition']==c and r['batch_size']==k]
   cells=[f"{r['predicted_proportion']*100:.2f} / {r['target_proportion']*100:.2f}" for r in rs]
   lines.append('| '+' | '.join([c,str(k)]+cells)+' |')
 lines+=['','122B call內位置準確率（%，括號為題數）；無該位置為NA。','','| 條件 | k | 1–8 | 9–16 | 17–32 |','|---|---:|---:|---:|---:|']
 for c in ['video','novideo']:
  for k in KS:
   rs=[r for r in positions if r['model']=='qwen35_122b' and r['condition']==c and r['batch_size']==k]
   cells=[f"{r['accuracy_pct']:.2f} ({r['fields']})" if r['fields'] else 'NA' for r in rs]
   lines.append('| '+' | '.join([c,str(k)]+cells)+' |')
 (ROOT/'report.md').write_text('\n'.join(lines)+'\n')
 (ROOT/'raw_response_hashes.json').write_text(json.dumps(raw_hashes,indent=2));print('Complete paired analysis; Argon CI reproduction passed')
if __name__=='__main__':main()
