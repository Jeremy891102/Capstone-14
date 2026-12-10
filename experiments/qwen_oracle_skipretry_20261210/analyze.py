"""Same Argon cluster bootstrap and shared draws across every condition."""
import sys,json,csv,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'scripts'))
from analyze_argon_oracle import Cluster,parsed_bool,step_group

def decode_response(data):
 try:
  value=json.loads(data["choices"][0]["message"]["content"])
 except (ValueError,TypeError,KeyError,IndexError):return {}
 return value if isinstance(value,dict) else {}

def main():
 source=json.loads((HERE/'frozen_comparators.json').read_text());rows=source['rows'];bg=sorted([r for r in rows if r['field_id'].endswith('_correct')],key=lambda r:(r['recording'],r['field_id']));eg=sorted([r for r in rows if r['field_id'].endswith('_error_types')],key=lambda r:(r['recording'],r['field_id']));assert len(bg)==951 and len(eg)==950
 answers={};status={};raw_index=[]
 for model in ['32B','122B']:
  values={};records=[]
  for stage in ['pilot','full']:
   folder=HERE/'raw'/(model+'_'+stage);summary=json.loads((folder/'summary.json').read_text());assert summary['status']=='completed'
   for p in sorted((folder/'responses').glob('*/response.json')):
    a=json.loads((p.parent/'request_audit.json').read_text());result=json.loads((p.parent/'result.json').read_text());d=json.loads(p.read_text());q=a['source_request'];rid=q['report_id'];assert rid not in values;assert result['usage']['prompt_tokens']==a['expected_input_tokens'];values[rid]=decode_response(d);records.append(result);raw_index.append({'model':model,'report_id':rid,'reused':False,'path':str(p.relative_to(HERE)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
  if model=='122B':
   audit=json.loads((HERE/'reuse_audit.json').read_text());assert audit['passed']
   for rec in audit['records']:
    rid=rec['report_id'];p=HERE/'raw/reused_122B'/rid/'response.json';d=json.loads(p.read_text());assert rid not in values;values[rid]=decode_response(d);raw_index.append({'model':model,'report_id':rid,'reused':True,'path':str(p.relative_to(HERE)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
  assert set(values)=={r['report_id'] for r in bg};answers[model+'_oracle']=values;status[model]={'non_F_calls':len(records),'reused_calls':951-len(records),'format_error_calls':sum(bool(x['format_errors']) for x in records),'new_call_latency_s':sum(x.get('latency_s',0) for x in records)}
 legacy=json.loads((HERE/'legacy_prompt_q1.json').read_text());old={(r['report_id'].split('__')[0],r['field_id']):r for r in legacy['rows']}
 for r in bg:
  x=old[r['recording'],r['field_id']];assert x['target']==r['target'];r['predictions']['32B_old_oracle']=x['predicted']
 names=['32B_old_oracle','Argon_oracle','32B_oracle','32B_k8','32B_kall','122B_oracle','122B_k8','122B_kall']
 target=np.array([r['target'] for r in bg],bool);groups=np.array([step_group(r['target'],[e['tag'] for e in r['evidence']['errors']]) for r in bg]);assert int((~np.isin(groups,['Order only','Order + other'])).sum())==753
 cluster=Cluster([r['recording'] for r in bg]);metrics=[];points={};boots={}
 def save(name,metric,n,e,b):
  valid=b[np.isfinite(b)];lo,hi=np.percentile(valid,[2.5,97.5]);r={'condition':name,'metric':metric,'n':int(n),'value_percent':float(e*100),'ci_low':float(lo*100),'ci_high':float(hi*100),'valid_bootstraps':len(valid)};metrics.append(r);points[name,metric]=e;boots[name,metric]=b
 def pred(r,name):return answers[name][r['report_id']].get(r['field_id']) if name in answers else r['predictions'][name]
 perstep=[]
 for name in names:
  ps=[pred(r,name) for r in bg];parsed=[parsed_bool(p) for p in ps];right=np.array([p is bool(t) for p,t in zip(parsed,target)])
  for label,mask in [('all951',np.ones(951,bool)),('no_order753',~np.isin(groups,['Order only','Order + other']))]:
   a,ab=cluster.rate(right,mask&target);b,bb=cluster.rate(right,mask&~target);save(name,'balanced_accuracy_'+label,mask.sum(),(a+b)/2,(ab+bb)/2)
  for metric,v in [('says_correct',np.array([p is True for p in parsed])),('not_visible',np.array([p=='not_visible' for p in ps])),('other_abstention_or_invalid',np.array([p is None and raw!='not_visible' for p,raw in zip(parsed,ps)]))]:
   e,b=cluster.rate(v,np.ones(951,bool));save(name,metric,951,e,b)
  for g in ['done correctly','no Order','Order + other','Order only']:
   mask=groups==g;e,b=cluster.rate(right,mask);save(name,'accuracy_'+g,mask.sum(),e,b)
  for r,p,ok,g in zip(bg,ps,right,groups):perstep.append({'condition':name,'report_id':r['report_id'],'recording':r['recording'],'field_id':r['field_id'],'target':r['target'],'predicted':p,'correct':bool(ok),'step_type':str(g)})
 for model in ['32B','122B']:
  for k in ['k8','kall']:
   for metric,n in [('balanced_accuracy_all951',951),('balanced_accuracy_no_order753',753)]:
    a=model+'_oracle';b=model+'_'+k;save(a+' minus '+b,metric,n,points[a,metric]-points[b,metric],boots[a,metric]-boots[b,metric])
 # Error-type fields are 950: one performed step has no Q2 target. Same64 recording draws.
 ec=Cluster([r['recording'] for r in eg]);assert np.array_equal(cluster.weights,ec.weights);targets=[set(r['target']) for r in eg];mask=np.ones(950,bool)
 for name in ['Argon_oracle','32B_oracle','122B_oracle','always_empty']:
  raw=[[] for _ in eg] if name=='always_empty' else [pred(r,name) for r in eg]
  ps=[set(p) if isinstance(p,list) and all(isinstance(x,str) and x in list('ABCDE') for x in p) and len(p)==len(set(p)) else None for p in raw]
  for metric,vals in [('Q2_exact_match',np.array([p is not None and p==g for p,g in zip(ps,targets)])),('Q2_answers_empty',np.array([p==set() for p in ps])),('Q2_not_visible',np.array([p=='not_visible' for p in raw])),('Q2_other_abstention_or_invalid',np.array([p is None and r!='not_visible' for p,r in zip(ps,raw)]))]:
   e,b=ec.rate(vals,mask);save(name,metric,950,e,b)
  if name=='always_empty':continue
  for letter in 'ABCDE':
   present=np.array([letter in g for g in targets]);chosen=np.array([p is not None and letter in p for p in ps])
   for metric,m in [('recall',present),('FPR',~present)]:
    e,b=ec.rate(chosen,m);save(name,'Q2_'+letter+'_'+metric,m.sum(),e,b)
 for name in ['32B_oracle','122B_oracle']:
  metric='Q2_exact_match';save(name+' minus always_empty',metric,950,points[name,metric]-points['always_empty',metric],boots[name,metric]-boots['always_empty',metric])
 for metric in ['says_correct','balanced_accuracy_all951','balanced_accuracy_no_order753']:
  save('32B_new minus old',metric,753 if metric.endswith('753') else 951,points['32B_oracle',metric]-points['32B_old_oracle',metric],boots['32B_oracle',metric]-boots['32B_old_oracle',metric])
 delta=100*(points['32B_oracle','says_correct']-points['32B_old_oracle','says_correct'])
 output={'bootstrap':{'unit':'recording','recordings':64,'draws':2000,'seed':20261124,'shared_draws_all_conditions':True},'Q1_n':951,'Q2_n':950,'run_status':status,'says_correct_change_vs_old_exact_139_of_951_pp':delta,'metrics':metrics}
 out=HERE/'results';out.mkdir(exist_ok=True)
 (out/'analysis.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n');(out/'raw_index.json').write_text(json.dumps(raw_index,indent=2)+'\n')
 for filename,rs in [('metrics.csv',metrics),('per_step.csv',perstep)]:
  with (out/filename).open('w') as f:
   w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator="\n");w.writeheader();w.writerows(rs)
 def cell(name,m):
  r=next(r for r in metrics if r['condition']==name and r['metric']==m);return f"{r['value_percent']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}]"
 def table(headers,rs):return ['| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|']+['| '+' | '.join(str(x) for x in r)+' |' for r in rs]
 lines=[f"同 Argon 單步 prompt 與片段下，32B／122B oracle 的 Q1 平衡準確率分別為 {100*points['32B_oracle','balanced_accuracy_all951']:.2f}%／{100*points['122B_oracle','balanced_accuracy_all951']:.2f}%；32B 答「做對了」相較舊 prompt 的 14.62%（139/951，既有報告14.6%） 改變 {delta:+.2f} 個百分點。",'', '## Q1：同951步及排除Order的753步','',*table(['模型','分母','新oracle BA % [95% CI]','既有k8 BA % [95% CI]','既有kall BA % [95% CI]'],[[model,subset,*[cell(model+'_'+k,'balanced_accuracy_'+subset) for k in ['oracle','k8','kall']]] for model in ['32B','122B'] for subset in ['all951','no_order753']]),'',*table(['模型','oracle答做對 % [95% CI]','k8答做對 % [95% CI]','kall答做對 % [95% CI]'],[[model,*[cell(model+'_'+k,'says_correct') for k in ['oracle','k8','kall']]] for model in ['32B','122B']]),'', '## Oracle與長影片條件的配對差異','',*table(['模型','差異','951 BA Δ pp [95% CI]','753 BA Δ pp [95% CI]'],[[m,'oracle−'+k,cell(m+'_oracle minus '+m+'_'+k,'balanced_accuracy_all951'),cell(m+'_oracle minus '+m+'_'+k,'balanced_accuracy_no_order753')] for m in ['32B','122B'] for k in ['k8','kall']]),'','## 同prompt的三模型Oracle','',*table(['模型','951 BA % [95% CI]','753 BA % [95% CI]'],[[m,cell(m+'_oracle','balanced_accuracy_all951'),cell(m+'_oracle','balanced_accuracy_no_order753')] for m in ['Argon','32B','122B']]),'','## 各步驟類型Q1準確率','',*table(['步驟類型','n','Argon % [95% CI]','32B % [95% CI]','122B % [95% CI]'],[[g,int((groups==g).sum()),*[cell(m+'_oracle','accuracy_'+g) for m in ['Argon','32B','122B']]] for g in ['done correctly','no Order','Order + other','Order only']]),'','## Q2：A–E exact match','',*table(['條件','950 fields % [95% CI]'],[[m,cell(m,'Q2_exact_match')] for m in ['Argon_oracle','32B_oracle','122B_oracle','always_empty']]),'','## Q2：各錯誤類型Recall與FPR','',*table(['類型','模型','Recall % [95% CI]','FPR % [95% CI]'],[[l+' '+tag,m,cell(m+'_oracle','Q2_'+l+'_recall'),cell(m+'_oracle','Q2_'+l+'_FPR')] for l,tag in zip('ABCDE',['Preparation','Measurement','Technique','Timing','Temperature']) for m in ['Argon','32B','122B']]),'','## not_visible、棄答與格式錯誤','',*table(['模型','Q1 not_visible','Q1其他棄答/無效','Q2 not_visible','Q2其他棄答/無效','新推論格式錯誤calls'],[[m,round(points[m+'_oracle','not_visible']*951),round(points[m+'_oracle','other_abstention_or_invalid']*951),round(points[m+'_oracle','Q2_not_visible']*950),round(points[m+'_oracle','Q2_other_abstention_or_invalid']*950),status[m]['format_error_calls'] if m in status else '見既有Argon報告'] for m in ['Argon','32B','122B']]),'','## 方法與來源','', '- Q1全部951步（411做對、540做錯）；排除Order753步。Q2僅950 fields，一步原本沒有Q2標註，不補造答案或分母。','- 完全沿用Argon Cluster方法：64錄影層級bootstrap 2,000次、seed20261124，所有條件與Q2共用抽樣；CI為percentile95%；oracle−k8/kall逐次相減，為配對差異。','- Q1 not_visible及其他棄答/無效均計錯、保留在分母；Q2 not_visible及其他無效答案exact match計錯。類別Recall/FPR沿Argon方法，未選出的類別視為未預測陽性，故棄答不增加FPR，但降低Recall。','- temperature0、max_tokens8192、JSON object；prompt逐字與Argon實際HTTP request核對；影片以原始request記錄的base64 SHA256及長度核對，480px、2fps、標註±5秒。詳見input_identity.json及workload.json。','- 122B重用100步F，清單與逐項證據在reuse_audit.json及raw/reused_122B，另有正式841與試跑10。32B保留先前650乾淨步驟＋本輪301乾淨步驟，互斥完整等於951；retention_audit.json、controller/summary.json及assembly_manifest.json列逐筆來源與SHA。依使用者2026-12-10指示，單筆OOM／請求失敗先隔離，清空自己server後繼續未跑步驟，所有隔離步驟最後各以新server補跑一次；帶OOM警告的原始回應不採用，所有嘗試保留於attempts/。推論設定未改：32B沿F既有環境、TP4、0.85及原allocator；122B沿Gate2 attempt6、0.60、雙allocator設定、enable_thinking=false；各次argv/env見attempts與raw中的launch.json。','- 舊32B oracle原始Q1答案同951步、target完全一致，139/951=14.62%（舊報告14.6%）。新舊答題傾向差以相同錄影draws配對估計；見legacy_prompt_q1.json。舊設定max_height352、max_tokens4096，新設定480／8192，故差異包含prompt及其他設定變更，不能單獨歸因prompt。','- 試跑與延遲：raw/32B_pilot/pilot.json、raw/122B_pilot/pilot.json；原始回應、request audits與每call紀錄保存在raw/，索引與SHA256見results/raw_index.json。','- 既有k8/kall及Argon答案凍結於frozen_comparators.json；來源檔SHA256保留其中。既有結果未修改；無新權重下載、無環境變更。']
 lines+=['','## 與舊A–G prompt的32B答題傾向比較','',*table(['條件','答做對 % [95% CI]'],[['舊A–G oracle',cell('32B_old_oracle','says_correct')],['新單步oracle',cell('32B_oracle','says_correct')],['新−舊（pp）',cell('32B_new minus old','says_correct')]])]
 pilots={m:json.loads((HERE/'raw'/(m+'_pilot')/'pilot.json').read_text()) for m in ['32B','122B']}
 lines+=['','## 10步試跑紀錄','',*table(['模型','格式錯誤','input tokens範圍','平均延遲s（min–max）','當時剩餘推論外推min'],[[m,pilots[m]['format_errors'],str(pilots[m]['input_tokens_min'])+'–'+str(pilots[m]['input_tokens_max']),f"{pilots[m]['latency_mean_s']:.2f} ({pilots[m]['latency_min_s']:.2f}–{pilots[m]['latency_max_s']:.2f})",f"{pilots[m]['estimated_remaining_s']/60:.1f}"] for m in pilots]),'','兩模型使用相同10步，涵蓋4做對、3做錯無Order、3含Order；全數來自10_46錄影。試跑估時按calls線性外推，不含重新載入時間；正式全批的片長不同，估時不代表實測總時長。所有試跑實際input tokens與預期完全一致。']
 (HERE/'report.md').write_text('\n'.join(lines)+'\n');print(lines[0])
if __name__=='__main__':main()
