# 進度

2026-12-09：依使用者指示建立全新 smallfirst 輸出資料夾。既有203乾淨步驟逐檔SHA核對；待跑739小＋7大＋2已知OOM，共748，與保留結果互斥覆蓋951。新增執行順序測試，確保 driver 實際依 plan 順序而非原資料順序；6測試通過，所有Python及內嵌遠端啟動程式語法檢查通過。原始推論條件與停止規則未改。

準備時 SSH Connection refused，尚未把「排定」當作 GPU 已啟動；啟動程式必須先通過遠端磁碟／四GPU／SHA檢查。待 launch_events.jsonl 與 job.json 記錄實際狀態。

2026-12-09: source commit61db26d1 pushed. Local finite launcher PID50955 waits for SSH; local collection monitor replaced50956 ->51380 to correct controller proc cmdline path, no GPU job changed. Added regression check; 7 tests and separate synthetic full951 integration check pass. Synthetic files remain outside formal experiment. Actual GPU launch is proven only by job.json; currently no receipt, SSH refused.
