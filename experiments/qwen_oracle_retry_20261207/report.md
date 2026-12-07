以原設定、fresh server單獨重試通過，未觀察到OOM／格式錯誤或input tokens差異。

- 模型：Qwen3-VL-32B-Instruct；步驟：`cc4d-15_29__step11`。
- 原argv逐項完全相同：TP4、gpu_memory_utilization0.85、max_model_len262144；未加入allocator override。僅cache/output改到新資料夾。
- 原prompt逐字保留，片段bytes/base64 SHA256一致；340幀、854×480（寬×高）、2fps，片段範圍196–365秒；temperature0、max_tokens8192、JSON object。
- fresh CPU input預檢70894。
- 實際input 70894，output 18 tokens；input符合預期：True。
- 單次延遲26.32秒；載入555.22秒另計；格式錯誤0。
- 請求期間NVML device used峰值（包含權重/KV/workspaces；100ms取樣）GiB：52.92, 52.92, 52.92, 52.92。
- 關機前OOM/error紀錄：0；server退出當下的即時idle檢查為False，後續獨立複查已確認四GPU均0MiB／0%、無compute PID（post_shutdown_check.json）。
- 原OOM與原始回應均保留，不覆寫。原批次停止報告見`../qwen_oracle_single_20261207/report.md`。
- 這次是fresh server的單一步驟，與先前連跑83步後的記憶體狀態不同；若單次通過，仍不能證明長序列的OOM問題已消除。未自行恢復951步或啟動122B正式批次。
- 證據：raw/identity.json、launch.json、request_audit.json、response.raw.txt、result.json、summary.json、server.log；轉移SHA256見transfer_manifest.json。
