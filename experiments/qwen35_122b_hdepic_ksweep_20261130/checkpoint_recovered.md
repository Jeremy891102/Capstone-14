# 2026-11-30 連線恢復與正式執行

使用者要求重試後，SSH恢復。原pilot已於15:22:01Z完成37call，自行釋放4張A100；原始回應全數取回並獨立解析/核對，無OOM/ERROR/Traceback、格式錯誤、not_visible或棄答。pilot/及pilot_raw_response_hashes.json、pilot_per_call.csv、pilot_report.md保存證據。

正式採用pilot_estimate_v2.json：各k解碼時間獨立計入（k4/16線性內插），同影片prefill額外成本約41.265s，完整video10.7458wall-hours/42.9831 A100GPU-hours；1.5倍情境16.1187wall-hours，非CI。原v1估算保留不改寫，但v1把k32暖call解碼成本混入cold估計，會低估完整大k成本，故決策與正式報告使用v2。兩者點估計均<=48h，依原授權繼續，不重跑pilot。

遠端full supervisor PID2211879/server2211889，2026-11-30T17:53:13Z啟動；17:56:19Z server ready，17:56:27Z首個novideo/k1成功，latency7.833s、valid JSON、無特殊答案。正式共6825新增call（3431novideo；3394video），加37pilot共6862。先novideo k1/4/8/16/32，再video k32/16/8/4/1。遠端watchdog/OOM/format/timeout guard生效，出現問題不會自行重試。

finish_when_complete.py為本任務的一次性完成監控器，只輪詢full/summary.json，不發模型呼叫；完整成功才回收證據、嚴格稽核server logs、執行analyze.py、核對完整cohort/Argon CI，產生表圖與report.md，commit/push指定branch。結果尚未完整時不產生正式統計。此本地監控器需要本機保持運作與網路，SSH短暫失敗只重試讀取；GPU任務本身獨立在遠端執行。來源或分析檢查失敗則停下，不發布完成結論。

驗證：2個protocol測試通過，37個raw responses重新解析/finish=stop/no-thinking通過，archive路徑穿越拒絕檢查通過。原始metrics HELP行末空白及server CRLF逐byte保留，未正規化證據；git whitespace檢查限程式、文件及結構化輸出。正式無影片初期40call成功，平均2.108s、格式錯誤0、server errors0。
