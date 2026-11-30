# Qwen3.5-122B HD-EPIC k-sweep（執行中）

結論：37個試跑calls全部成功且prefix caching有效；完整k-sweep尚在執行，尚不能判定大k時影片增益是否下降。

試跑：k1首call44.415秒、後續平均3.150秒；k8平均13.044秒；k32為46.277秒。prefix cache命中率96.6982%；無OOM、格式錯誤、not_visible或棄答。每個call的延遲與證據見[pilot_report.md](pilot_report.md)、[pilot_per_call.csv](pilot_per_call.csv)。全部37call會計入正式結果，不重跑。

完整有影片預估10.7458小時，4卡共42.9831 A100 GPU-hours；慢50%情境16.1187小時（非CI）。見pilot_estimate_v2.json。原v1保留供稽核，正式改採分開計算prefill與各k解碼成本的v2。低於48小時門檻，已按授權啟動正式掃描，先3431novideo，再video k32→16→8→4→1。

32B有影片k=1/4/8/16/32均為相同2336題、相同call_id／題目順序，見[qwen32b_inventory.json](qwen32b_inventory.json)；未找到相符HD-EPIC無影片k-sweep。Argon既有配對比較位於本分支results/hd_epic_argon_novideo_batching_20261125。

完整6862call成功後，分析程式才會產生正式準確率／CI／配對對比／選項偏向與位置分布／並排圖。10,000次影片bootstrap、seed20261027、共用抽樣索引；既有Argon五個k×三個outcome的點估計與CI已離線精確重現。最新執行與續接資訊見[checkpoint_recovered.md](checkpoint_recovered.md)。

已知設定差異：122B為GPTQ-Int4、thinking=false、temperature=0、max_tokens=2048；Argon為gemini-4-argon、MEDIUM thinking、未自行設定temperature、maxOutputTokens=32768。Argon有影片來源為10/26–10/28、無影片k1為11/12、其餘k為11/25；本次122B於11/30執行，最終實際完成時間待紀錄。32B為既有11月baseline。其餘凍結文字、共同題目、順序與原始影片窗口均核對對齊。
