32B續跑準備完成：原乾淨10pilot+83正式+1授權單步重試=94，排除原OOM回應，剩857。初次檢查VM318.70GB且4GPU空閒；上傳前SSH又Connection refused，當時未啟動新batch。start32.py以單次啟動鎖/持久job receipt避免重複，在連線恢復且空間/GPU/376個retained證據SHA與來源hash全部通過後才啟動；不改原32B TP4/0.85/allocator、prompt/片段/生成參數。若OOM/格式>2%/input不符即停，無自動GPU重試。
聯合分析5個單元測試及獨立synthetic perfect-answer全流程自檢通過；synthetic資料僅在獨立/tmp，正式結果尚無。finisher只收集本次857並組成951真實唯一IDs，再與已完成122B比較，不修改來源raw。

16:00:54 UTC連線恢復，attempt1在遠端Python語法解析時失敗（embedded字串的\n被展開），因此未執行mkdir、驗證、Popen或GPU工作。原始失敗status/log保留。attempt2改用raw模板並對完整生成腳本ast.parse通過；新starter/finisher使用獨立attempt2 logs/status，仍持久鎖/marker保證單次啟動、原設定及857步。

2026-12-08 16:03:19 UTC：attempt2成功啟動唯一857步job，supervisor2974923、server2974929。實際TP4、utilization0.85、allocator override空；376個保留證據檔與原來源hash已在遠端啟動前驗證。16:05:56仍在載入，尚無新回應。read-only傳輸遇SSH中斷可保留每次archive後重試，不重啟推論。

32B本次續跑終態：stopped；raw及報告已回存。未變更既有結果、未刪檔或下載權重。

2026-12-08 16:23:26 UTC四GPU再出allocator OOM；新call92 cc4d-18_101__step12仍有效JSON、tokens76304符合預期，16:23:52停止。已回存並push0971fd1d。新91乾淨+原94=185，剩766；最後OOM raw保留但不採用。四GPU已釋放。未調參、未重試，未執行不完整951分析。額外有效性CSV及stopped_verification.json保存本次核對。

2026-12-08唯讀OOM診斷：最強假說為變長影片下native allocator保留／碎片化加上KV/activation頭寸；未證實memory leak。首個失敗70894tokens，fresh同片段峰值52.92GiB/GPU通過；續跑失敗76304tokens。兩次均HTTP有效JSON/output18，無fatal OutOfMemoryError；為allocator OOM警告後依規則停。32B權重15.89GiB、KV22.43GiB、profile activation28.81GiB、graph0.37GiB；KV使用率紀錄最高24.6%／14.5%。已核對PyTorch2.14與vLLM0.33官方文件；建議下一階段只試allocator並記錄allocated/reserved，再視結果調KV，未執行任何GPU或設定變更。詳細證據與不確定性見oom_diagnosis_20261208.json。
