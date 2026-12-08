"""122B's exact951 cohort, using the original Argon shared recording bootstrap."""
import json,csv,sys,hashlib,re
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'qwen_oracle_single_20261207'
sys.path.insert(0,str(HERE.parents[1]/'scripts'))
sys.path.insert(0,str(SOURCE))
from analyze_argon_oracle import Cluster,parsed_bool,step_group
from run_model import validate

def decode(data):
 try:value=json.loads(data['choices'][0]['message']['content'])
 except (ValueError,TypeError,KeyError,IndexError):return {}
 return value if isinstance(value,dict) else {}
def labels(value):
 if not isinstance(value,list) or any(not isinstance(v,str) or v not in list('ABCDE') for v in value) or len(set(value))!=len(value):return None
 return set(value)
def csv_write(path,rows):
 with path.open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def load_oracle():
 work={x['request']['report_id']:x for x in json.loads((SOURCE/'workload.json').read_text())}
 expected={r['call_id'].split('::')[0]:r['input_tokens'] for r in json.loads((SOURCE/'122B_cpu_counts.json').read_text())}
 summary=json.loads((HERE/'raw/full/summary.json').read_text());assert summary['status']=='completed' and summary['new_calls']==841
 values={};calls=[];index=[];phase_counts={}
 for phase,n in [('full',841),('pilot',10),('reused_F',100)]:
  files=sorted((HERE/'raw'/phase/'responses').glob('*/response.json'));assert len(files)==n,(phase,len(files))
  for path in files:
   audit=json.loads((path.parent/'request_audit.json').read_text());result=json.loads((path.parent/'result.json').read_text());data=json.loads(path.read_text());rid=result['report_id'];assert rid not in values and rid in work
   q=work[rid]['request'];assert all(audit['source_request'][k]==q[k] for k in ['report_id','field_ids','system','user'])
   assert audit['model']=='qwen35-122b-int4-gate' and audit['temperature']==0 and audit['max_tokens']==8192 and audit['response_format']=={'type':'json_object'} and audit['chat_template_kwargs']=={'enable_thinking':False}
   assert audit['media']['sha256']==work[rid]['media']['sha256']
   assert data['usage']['prompt_tokens']==expected[rid];errors=validate(data,q['field_ids']);assert errors==sorted(set(result['format_errors']))
   values[rid]=decode(data)
   calls.append({'report_id':rid,'phase':phase,'reused':phase=='reused_F','input_tokens':data['usage']['prompt_tokens'],'expected_input_tokens':expected[rid],'output_tokens':data['usage']['completion_tokens'],'latency_s':result['latency_s'],'format_errors':json.dumps(errors),'media_sha256':audit['media']['sha256']})
   index.append({'report_id':rid,'phase':phase,'path':str(path.relative_to(HERE)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
  phase_counts[phase]=len(files)
 assert set(values)==set(work) and len(values)==951
 return values,calls,index,phase_counts

def main():
 oracle,calls,index,phase_counts=load_oracle()
 frozen=json.loads((SOURCE/'frozen_comparators.json').read_text())['rows'];bg=sorted([r for r in frozen if r['field_id'].endswith('_correct')],key=lambda x:(x['recording'],x['field_id']));eg=sorted([r for r in frozen if r['field_id'].endswith('_error_types')],key=lambda x:(x['recording'],x['field_id']));assert len(bg)==951 and len(eg)==950
 target=np.array([r['target'] for r in bg],bool);group=np.array([step_group(r['target'],[e['tag'] for e in r['evidence']['errors']]) for r in bg]);nonorder=~np.isin(group,['Order only','Order + other']);assert nonorder.sum()==753 and target.sum()==411
 names=['122B_oracle','122B_k8','122B_kall','Argon_oracle'];metrics=[];points={};boots={};perstep=[]
 cluster=Cluster([r['recording'] for r in bg]);assert cluster.n==64
 def pred(r,name):return oracle[r['report_id']].get(r['field_id']) if name=='122B_oracle' else r['predictions'][name]
 def save(name,metric,n,e,b):
  valid=b[np.isfinite(b)];lo,hi=np.percentile(valid,[2.5,97.5]);metrics.append({'condition':name,'metric':metric,'n':int(n),'value_percent':float(100*e),'ci_low':float(100*lo),'ci_high':float(100*hi),'valid_bootstraps':len(valid)});points[name,metric]=e;boots[name,metric]=b
 for name in names:
  raw=[pred(r,name) for r in bg];ps=[parsed_bool(p) for p in raw];right=np.array([p is bool(t) for p,t in zip(ps,target)])
  for subset,mask in [('all951',np.ones(951,bool)),('no_order753',nonorder)]:
   a,ab=cluster.rate(right,mask&target);b,bb=cluster.rate(right,mask&~target);save(name,'balanced_accuracy_'+subset,mask.sum(),(a+b)/2,(ab+bb)/2)
  for metric,v in [('says_correct',np.array([p is True for p in ps])),('not_visible',np.array([p=='not_visible' for p in raw])),('other_abstention_or_invalid',np.array([p is None and r!='not_visible' for p,r in zip(ps,raw)]))]:
   e,b=cluster.rate(v,np.ones(951,bool));save(name,metric,951,e,b)
  for g in ['done correctly','no Order','Order + other','Order only']:
   mask=group==g;e,b=cluster.rate(right,mask);save(name,'accuracy_'+g,mask.sum(),e,b)
  for r,p,ok,g in zip(bg,raw,right,group):perstep.append({'condition':name,'report_id':r['report_id'],'recording':r['recording'],'field_id':r['field_id'],'target':r['target'],'predicted':p,'correct':bool(ok),'step_type':str(g)})
 for baseline in ['122B_k8','122B_kall','Argon_oracle']:
  for metric,n in [('balanced_accuracy_all951',951),('balanced_accuracy_no_order753',753),('says_correct',951)]:save('122B_oracle minus '+baseline,metric,n,points['122B_oracle',metric]-points[baseline,metric],boots['122B_oracle',metric]-boots[baseline,metric])
 ec=Cluster([r['recording'] for r in eg]);assert np.array_equal(cluster.weights,ec.weights);targets=[set(r['target']) for r in eg];emask=np.ones(950,bool);error_rows=[]
 for name in ['122B_oracle','Argon_oracle','always_empty']:
  raw=[[] for _ in eg] if name=='always_empty' else [pred(r,name) for r in eg];ps=[labels(x) for x in raw]
  for metric,v in [('Q2_exact_match',np.array([p is not None and p==t for p,t in zip(ps,targets)])),('Q2_answers_empty',np.array([p==set() for p in ps])),('Q2_not_visible',np.array([p=='not_visible' for p in raw])),('Q2_other_abstention_or_invalid',np.array([p is None and r!='not_visible' for p,r in zip(ps,raw)]))]:
   e,b=ec.rate(v,emask);save(name,metric,950,e,b)
  for letter in 'ABCDE':
   present=np.array([letter in t for t in targets]);chosen=np.array([p is not None and letter in p for p in ps])
   for metric,mask in [('Recall',present),('FPR',~present)]:
    e,b=ec.rate(chosen,mask);save(name,'Q2_'+letter+'_'+metric,mask.sum(),e,b)
  for r,p,t in zip(eg,raw,targets):error_rows.append({'condition':name,'report_id':r['report_id'],'field_id':r['field_id'],'target':json.dumps(sorted(t)),'predicted':json.dumps(p),'exact_match':labels(p) is not None and labels(p)==t})
 for baseline in ['always_empty','Argon_oracle']:
  m='Q2_exact_match';save('122B_oracle minus '+baseline,m,950,points['122B_oracle',m]-points[baseline,m],boots['122B_oracle',m]-boots[baseline,m])
 # Historical comparators must reproduce their already-delivered point estimates.
 assert abs(points['Argon_oracle','balanced_accuracy_all951']*100-69.96)<.01
 assert abs(points['Argon_oracle','Q2_exact_match']*100-60)<.01
 assert abs(points['122B_k8','balanced_accuracy_all951']*100-49.96)<.01
 assert abs(points['122B_kall','balanced_accuracy_all951']*100-50.69)<.01
 out=HERE/'results';out.mkdir(exist_ok=True)
 result={'status':'completed_122B_only','Q1_n':951,'Q2_n':950,'bootstrap':{'unit':'recording','recordings':64,'draws':2000,'seed':20261124,'shared_draws_all_conditions':True},'phase_counts':phase_counts,'format_error_calls':sum(x['format_errors']!='[]' for x in calls),'metrics':metrics}
 (out/'analysis.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');(out/'raw_index.json').write_text(json.dumps(index,indent=2)+'\n')
 for filename,rs in [('metrics.csv',metrics),('per_step.csv',perstep),('error_types.csv',error_rows),('per_call.csv',calls)]:csv_write(out/filename,rs)
 write_report(result,points)
 print((HERE/'report.md').read_text().splitlines()[0])

def write_report(result,points):
 ms=result['metrics']
 def cell(name,metric):
  r=next(r for r in ms if r['condition']==name and r['metric']==metric);return f"{r['value_percent']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}]"
 def table(head,rows):return ['| '+' | '.join(head)+' |','|'+'|'.join(['---']*len(head))+'|']+['| '+' | '.join(str(v) for v in row)+' |' for row in rows]
 lines=[f"122B同prompt單步oracle的951步Q1平衡準確率為{100*points['122B_oracle','balanced_accuracy_all951']:.2f}%，排除Order後753步為{100*points['122B_oracle','balanced_accuracy_no_order753']:.2f}%，答「做對了」比例{100*points['122B_oracle','says_correct']:.2f}%；完整32B新oracle仍待完成。",'',*table(['分母','新oracle BA % [95% CI]','既有k8 BA % [95% CI]','既有kall BA % [95% CI]'],[[subset,*[cell(c,'balanced_accuracy_'+subset) for c in ['122B_oracle','122B_k8','122B_kall']]] for subset in ['all951','no_order753']]),'','## 配對差異','',*table(['差異','951 BA Δ pp [95% CI]','753 BA Δ pp [95% CI]'],[['oracle−'+b,cell('122B_oracle minus 122B_'+b,'balanced_accuracy_all951'),cell('122B_oracle minus 122B_'+b,'balanced_accuracy_no_order753')] for b in ['k8','kall']]),'','## 與Argon同prompt比較','',*table(['模型','951 BA % [95% CI]','753 BA % [95% CI]','答做對 % [95% CI]'],[[c,*[cell(c,m) for m in ['balanced_accuracy_all951','balanced_accuracy_no_order753','says_correct']]] for c in ['Argon_oracle','122B_oracle']]),'','## 各步驟類型Q1準確率','',*table(['步驟類型','n','122B % [95% CI]','Argon % [95% CI]'],[[g,{'done correctly':411,'no Order':342,'Order + other':94,'Order only':104}[g],cell('122B_oracle','accuracy_'+g),cell('Argon_oracle','accuracy_'+g)] for g in ['done correctly','no Order','Order + other','Order only']]),'','## Q2 A–E exact match','',*table(['條件','n','exact match % [95% CI]'],[[c,950,cell(c,'Q2_exact_match')] for c in ['122B_oracle','Argon_oracle','always_empty']]),'','## Q2各類型Recall與FPR','',*table(['類型','Recall % [95% CI]','FPR % [95% CI]'],[[letter+' '+tag,cell('122B_oracle','Q2_'+letter+'_Recall'),cell('122B_oracle','Q2_'+letter+'_FPR')] for letter,tag in zip('ABCDE',['Preparation','Measurement','Technique','Timing','Temperature'])]),'','## not_visible、棄答與格式','',*table(['條件','Q1 not_visible','Q1其他棄答/無效','Q2 not_visible','Q2其他棄答/無效'],[[c,round(points[c,'not_visible']*951),round(points[c,'other_abstention_or_invalid']*951),round(points[c,'Q2_not_visible']*950),round(points[c,'Q2_other_abstention_or_invalid']*950)] for c in ['122B_oracle','Argon_oracle']]),'',f"- 122B所有951 calls格式錯誤：{result['format_error_calls']}；本次正式841＋試跑10＋重用100=951。",'- Q1 not_visible及其他棄答/無效計錯，保留分母；Q2 not_visible/無效的exact match計錯。Recall/FPR沿Argon方法，未選中的類別視為未預測陽性；棄答會降低Recall，不增加FPR。','- Q2分母950：一個performed step原本沒有Q2標註，不補造。','','## 方法、執行與來源','','- 完全沿用Argon Cluster方法：64錄影bootstrap2000次、seed20261124；所有條件與Q2共用draws，95% percentile CI；oracle−k8/kall為每次draw的配對差異。','- 正式841步＋已完成試跑10步＋核對可重用F100步互斥且完整等於951 IDs。重用清單見../qwen_oracle_single_20261207/reuse_audit.json；本次raw/reused_F保存完整原始回應與audit。','- prompt逐字與Argon原HTTP request相同；原影片base64 SHA256/長度及MP4 SHA256逐一核對，標註±5秒、480px、2fps。CPU全幀tokens與所有實際usage逐一相符，見per_call.csv。','- Qwen3.5-122B-A10B GPTQ-Int4，Gate2 attempt6設定：TP4、gpu_memory_utilization0.60、expandable_segments:True及garbage_collection_threshold:0.75（兩個allocator環境變數同值）、enable_thinking=false、temperature0、max_tokens8192、JSON object。完整argv/env見raw/full/launch.json。','- raw/full/summary.json的total_steps為formal841＋F100=941，不含獨立pilot10；本分析以已核對的951個唯一report IDs合併，不依該階段小計當總分母。','- 比較答案凍結於../qwen_oracle_single_20261207/frozen_comparators.json，原來源SHA256亦在該檔；已重現Argon BA69.96%/Q2 EM60.00%與122B k8/kall BA49.96%/50.69%。','- 本次只完成122B；32B完整新oracle及其與舊A–G prompt14.6%答做對率的完整比較仍待完成，不用部分樣本取代。舊停止報告與單步重試均保留不改。','- 原始response/audit/result、啟動與server logs保存在raw/；transfer_manifest.json保存全部回存檔SHA256；results/raw_index.json列951個response來源及重用標記。','- 不下載權重、不改既有環境、不刪檔、不更改既有已完成結果。']
 (HERE/'report.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':main()
