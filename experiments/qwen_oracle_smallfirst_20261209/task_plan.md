# 32B 小輸入優先續跑

使用者於 2026-12-09 授權：先跑小片段，大的跳過留最後。

1. 保留 203 個乾淨結果，812 個證據檔逐一驗證 SHA256；與待跑 748 步互斥，聯集為原 Argon 951 步。
2. 以既有 F100 的最大 32B input tokens 97,485 為暫定小輸入上限，739 步按 CPU 預計 input tokens 遞增，15 批、每批最多 50 步。此分組僅影響執行順序，不改樣本或計分。
3. 7 個更大且未跑的輸入由小到大，各用全新 server；最後 2 個已知 allocator OOM call 亦逐筆用全新 server（76,304 後 207,449 tokens）。每批間確認四卡 0 MiB、0%、無 compute PID 兩次。
4. 沿用 32B 原環境、TP4、0.85、原 allocator／CUDA graphs 設定；不改 prompt、影片、480px／2fps、temperature0、max_tokens8192、JSON object。遇 OOM 警告、格式錯誤率 >2%、tokens 不符照原規則停，不自動重試 GPU call。
5. VM 連線恢復後先驗證剩餘空間 ≥30GB、四卡空閒、來源與保留結果 SHA，再啟動。SSH 恢復重試有上限，且透過 job receipt／lock 避免重複 GPU 啟動；不是 OOM 自動重試。
6. 終態回存新資料夾、SHA256 驗證、CSV／raw／報告；只有全 951 步齊備才發布完整32B指標，沿用已驗證的聯合分析（bootstrap2000、seed20261124）。commit／push 原授權分支。

兩模型記憶體設定實際不同，完整 argv/env 見 settings_comparison.json：32B 0.85／無 allocator override／CUDA graphs；122B 0.60／expandable_segments:True,garbage_collection_threshold:0.75／eager／max_num_seqs1／max_num_batched_tokens8192／GPTQ-Int4。相同的是 TP4、輸入評估條件與生成設定，而非所有啟動參數。此次不調參，避免把執行順序與記憶體策略一起改動。
