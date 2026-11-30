# Qwen3.5-122B HD-EPIC k-sweep（尚未完成）

結論：目前尚無已取回的122B試跑結果，無法判斷大k時影片增益是否下降。

SSH於模型載入期間中斷；正式無影片／有影片掃描尚未啟動。詳見[checkpoint.md](checkpoint.md)。本報告不是完成的實驗報告；準確率、CI、延遲及影片增益均待實測，不以估計填補。

32B已找到相同2336題、相同call_id／題目順序的有影片k=1/4/8/16/32結果，來源與核對見[qwen32b_inventory.json](qwen32b_inventory.json)；未找到相符HD-EPIC無影片k-sweep。原始配對比較所需Argon資料位於本分支既有results/hd_epic_argon_novideo_batching_20261125。

已備妥完整分析程式，且離線精確重現Argon五個k的有影片／無影片／增益95% CI。待連線恢復並完成6862個call後，analyze.py才會產生正式表格、配對對比、選項與位置分布、並排圖及本報告。

已知設定差異：122B是GPTQ-Int4、thinking=false、temperature=0、max_tokens=2048；Argon是gemini-4-argon、MEDIUM thinking、未自行設定temperature、maxOutputTokens=32768。Argon有影片來源為10/26–10/28、無影片k1為11/12、其餘k為11/25；本次122B試跑於11/30啟動，實際完成日期尚未知。32B是既有11月baseline。其餘凍結文字、共同題目與原始影片窗口均核對對齊。
