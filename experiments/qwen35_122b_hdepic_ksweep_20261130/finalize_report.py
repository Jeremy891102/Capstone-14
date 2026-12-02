"""Add evidence-backed interpretation and collection metadata to generated report."""
import csv,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parent

def main():
 audit=json.loads((ROOT/'completion_audit.json').read_text());assert audit['status']=='passed'
 rows=list(csv.DictReader((ROOT/'contrasts.csv').open()))
 get=lambda model,c:next(r for r in rows if r['model']==model and r['condition']==c and r['contrast']=='k32-k8')
 q=get('qwen35_122b','gain');a=get('argon','gain');v=get('qwen35_122b','video');n=get('qwen35_122b','novideo')
 qval=float(q['estimate_pp']);assert float(q['ci_high'])<0
 text=(ROOT/'report.md').read_text();lines=text.splitlines()
 lines[2]=f"結論：122B 在 k=32 相對 k=8 的影片增益下降 {abs(qval):.2f} pp，配對 95% CI [{float(q['ci_low']):.2f}, {float(q['ci_high']):.2f}]，方向與 Argon 相同。"
 interpretation=f"122B 的 k8−k1 影片增益變化僅 +0.34 pp [−2.35, 3.17]；到了 k32−k8，有影片準確率變化 {float(v['estimate_pp']):+.2f} pp [{float(v['ci_low']):.2f}, {float(v['ci_high']):.2f}]，無影片變化 {float(n['estimate_pp']):+.2f} pp [{float(n['ci_low']):.2f}, {float(n['ci_high']):.2f}]。因此，大 k 的增益下降主要伴隨有影片準確率下降；無影片的上升區間仍含零。Argon 對應的影片增益下降為 {abs(float(a['estimate_pp'])):.2f} pp [{float(a['ci_low']):.2f}, {float(a['ci_high']):.2f}]。這支持跨這兩個模型的大 k 增益衰減現象，不能據此單獨識別內部注意力機制或模型大小的因果效果。"
 lines[3:3]=['',interpretation]
 text='\n'.join(lines)+'\n'
 for before,after in [('qwen35_122b','Qwen3.5-122B'),('qwen32b','Qwen3-VL-32B'),('argon','Argon')]:text=text.replace('| '+before+' |','| '+after+' |')
 options=list(csv.DictReader((ROOT/'option_distribution.csv').open()))
 select=lambda c:next(r for r in options if r['model']=='qwen35_122b' and r['condition']==c and r['batch_size']=='32' and r['option']=='A')
 no=select('novideo');yes=select('video')
 inventory=json.loads((ROOT/'qwen32b_inventory.json').read_text())
 video_hours=audit['api_latency_hours']['video'];no_hours=audit['api_latency_hours']['novideo']
 text+='\n## 完成稽核、時間與偏向解讀\n\n'
 text+=f"全部 6,862 calls／23,360 個逐題預測完整，其中 37 個試跑 calls 重用，沒有重跑成功呼叫。獨立重解析所有 raw responses、逐筆核對凍結文字與題序、重建所有無影片 payload SHA256、核對正式 k 順序，均通過；格式錯誤、not_visible、棄答與 OOM／server error 均為 0。GPU 已釋放。證據見 [completion_audit.json](completion_audit.json)。\n\n"
 text+=f"122B 實際成功呼叫收集期間（America/New_York）：{audit['first_call_finished_new_york']} 至 {audit['last_call_finished_new_york']}，即 2026-11-30–2026-12-01。Argon 有影片來源資料夾日期為 10/26–10/28，不能當成每個 call 的實際日期；其餘 Argon 收集期沿用原報告的 11/12（無影片 k1）與 11/25（其他 k）。\n\n"
 text+=f"實測 API 呼叫累計：有影片 {video_hours:.2f} 小時、無影片 {no_hours:.2f} 小時。有影片比 10.75 小時的原估高約 14.4%，低於事前 1.5 倍情境 16.12 小時。以 4 張卡乘 API 壁鐘時間，配置等值分別為 {video_hours*4:.2f}／{no_hours*4:.2f} A100 GPU-hours；這包含呼叫內 CPU／HTTP 等待，並非硬體 active-GPU 時間量測，也不包括 server 載入與 call 間隔。\n\n"
 text+=f"k32 無影片選 A 比例 {float(no['predicted_proportion'])*100:.2f}%，真實 A 比例 {float(no['target_proportion'])*100:.2f}%；有影片選 A 為 {float(yes['predicted_proportion'])*100:.2f}%。未崩成單一固定選項，但無影片條件的 A 偏向隨大 k 變強。k32 有影片位置 1–8／9–16／17–32 的準確率為 42.12%／37.84%／37.07%；這些是描述性分組，未控制題目難度，不能單獨認定位置造成退化。\n\n"
 text+=f"32B 已有相同 2,336 題的有影片 k=1、4、8、16、32；匯出來源為 `{inventory['video_source']}`，各 k 的 call_id 與題序均已核對。未找到相符 HD-EPIC 無影片 sweep，所以不推算 32B 影片增益。詳見 [qwen32b_inventory.json](qwen32b_inventory.json)。\n\n"
 text+='格式錯誤呼叫整個 call 計錯；not_visible、null、空字串、abstain／unknown／cannot_answer 與缺少答案均不移出分母，其他非 A–E 值列為格式錯誤。所有本次數量均為零，未做答案修補。原始證據全保留；回收時中斷的壓縮檔也保留，成功恢復紀錄見 recovery_receipt_20261202.json。\n\n'
 text+='離線重算依序執行 analyze.py、audit_completed.py、finalize_report.py；使用既有 baseline-report-env，不需模型推論。原始回應在 pilot/calls 與 full/calls，hash 在 independent_raw_response_hashes.json，抽樣索引在 bootstrap_indices.npy。\n'
 (ROOT/'report.md').write_text(text)
 print('Final report interpretation and collection metadata added')
if __name__=='__main__':main()
