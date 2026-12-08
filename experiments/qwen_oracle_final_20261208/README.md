# 本次執行入口與證據

本次32B857步續跑使用`start32_attempt2.py`與`finish_attempt2.py`；有效終態檔為`finish_status_attempt2.json`。`start32.py`、`finish.py`及其失敗status/log保留為首輪控制腳本語法錯誤的證據；該次在Python解析階段停止，未啟動GPU。

`job.json`是遠端持久單次啟動receipt，`execution.json`指向本次啟動。既有94個乾淨步驟的來源及376個原始檔SHA256在`retention_audit.json`；本次僅跑剩餘857。原OOM回應保留，但不納入評分。

終態後生成`report.md`與`results/`；所有raw bytes及來源轉移SHA256會保留。組合後32B951與已完成122B951共同分析，仍使用原Argon的64錄影bootstrap2000次、seed20261124及配對差異；完整來源未到齊不發布951步指標。
