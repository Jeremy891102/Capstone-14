# 進度

2026-12-10：依本次「失敗先跳過、最後補跑」授權建立新run。保留650步／2600檔SHA驗證通過；298未跑＋3已知OOM待補，總951且互斥。新controller依driver回報的乾淨前綴保留成功、隔離失敗，再跑後綴；最後逐筆冷啟動補一次。

16個測試通過：包含真實driver在模擬HTTP回應下的OOM有效JSON、HTTP OOM、OOM與tokens不符同時發生時仍全停，以及controller端後綴續跑、只補失敗筆、不無限重試、全域guard不被略過。另以獨立temporary資料夾執行synthetic全951答案分析自檢通過，測試資料不混入正式結果。所有Python與內嵌遠端啟動程式語法檢查通過。

準備期間SSH Connection refused；未宣稱GPU已啟動。實際啟動以job.json與launch_events.jsonl為準，遠端必須通過磁碟≥30GB、四卡空閒與原始證據SHA檢查。原始模型／prompt／影片／生成設定與既有環境不修改。

2026-12-10T06:48:43Z: SSH recovered. Existing finite launcher started controller3086771 at06:48:13UTC/01:48:13EST after checking2600 retained fileSHA,sourceSHA,316362571776 free bytes and4GPU0MiB/0%/no compute PID. New quarantine/continue/final-singleton-retry controller active;650 retained,298 unrun+3knownOOM. Original inference flags unchanged; no duplicate job. Startup snapshot saved; no new completion claimed.

2026-12-10T06:52:58Z: User requested last failed call be attached for one retry. Verified cc4d-26_46__step10/21146tokens already in original3 known_oom_ids and excluded from unrun first pass; original request/prompt and clipSHA match. Existing controller will run it once as isolated_retry with fresh server after first pass; no duplicate retry or job added. Current firstattempt warming up, fourGPU74401MiB/100%, no new response yet.

2026-12-10T13:59:36Z: Controller terminal completed; clean951/951; evidence SHA verified. All original results preserved.
