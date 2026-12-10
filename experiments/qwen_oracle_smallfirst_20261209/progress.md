# 進度

2026-12-09：依使用者指示建立全新 smallfirst 輸出資料夾。既有203乾淨步驟逐檔SHA核對；待跑739小＋7大＋2已知OOM，共748，與保留結果互斥覆蓋951。新增執行順序測試，確保 driver 實際依 plan 順序而非原資料順序；6測試通過，所有Python及內嵌遠端啟動程式語法檢查通過。原始推論條件與停止規則未改。

準備時 SSH Connection refused，尚未把「排定」當作 GPU 已啟動；啟動程式必須先通過遠端磁碟／四GPU／SHA檢查。待 launch_events.jsonl 與 job.json 記錄實際狀態。

2026-12-09: source commit61db26d1 pushed. Local finite launcher PID50955 waits for SSH; local collection monitor replaced50956 ->51380 to correct controller proc cmdline path, no GPU job changed. Added regression check; 7 tests and separate synthetic full951 integration check pass. Synthetic files remain outside formal experiment. Actual GPU launch is proven only by job.json; currently no receipt, SSH refused.

2026-12-09T21:56:08Z: User requested proceed with current settings. Verified existing launcher50955 and collector51380 alive, no duplicate process launched. SSH still Connection refused; no remote job receipt and no new GPU inference confirmed.739 small ->7 large ->2 known OOM,203 clean retained. Launcher continues finite connection recovery; disk/GPU/SHA guards must pass before any model start.

2026-12-09T22:34:44Z: SSH recovered; existing finite launcher started controller3016799 at22:33:41UTC (17:33:41EST), first batch small_01/server3016815 at22:33:46UTC. Remote launch guard verified812 retained evidence files + source hashes,203+748=951,318248198144 free bytes,4GPU0MiB/0% and no compute PID. TP4/0.85 flags unchanged. Collector51380 monitoring controller. Startup checkpoint saved; model not yet declared ready and no new response counted.

2026-12-09 18:38:42EST (23:38:42UTC): first5 small batches completed250 new clean calls; retained203 +250 =453/951 clean,498 remain (489 small+7 large+2 knownOOM). Current small_06 server warming up since23:34:18UTC, all4 GPU74401MiB/100%. All250 formats valid/input tokens match (5810..13682); OOM lines0 across6 launched batches. small_01/04 EngineDeadError/Traceback only after deliberate SIGTERM shutdown; surrounding shutdown log saved in checkpoint, not inference/OOM failure. Controller and local collector remain active; no launch/inference setting changed.

本次分批controller終態：stopped；raw/CSV/report已生成並SHA256驗證。原始已完成結果未修改，GPU錯誤沒有自動重試。

2026-12-10T06:36:26Z: Checked terminal evidence. Stopped2026-12-09 19:28:54EST atsmall_09 call48 cc4d-26_46__step10,21146 inputtokens exactly expected,validJSONbutfour allocatorOOMwarnings (830472192B allocation/free751960064B). New448 responses,447clean; retained203 ->650clean/951,301pending=298never-run+3knownOOM. All transferSHA verified; formats0/token mismatches0. No new GPU run; latestSSHrefused so no freshGPUidle claim. Prior execution.json interim250/453fields were stale; stopped_verification.json and results/call_validity.csv give audited final counts.
