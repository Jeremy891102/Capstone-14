32B本次續跑第92步再次出現allocator OOM，已停止；目前可保留185個乾淨步驟，仍缺766步，未發布不完整951步指標。

- 步驟：cc4d-18_101__step12；實際/預期input均76304，格式錯誤0。
- 四GPU各配置3,036,676,096 bytes時僅剩1,502,740,480 bytes；皆有allocator OOM警告。
- 本次收到92回應，前91步無OOM；最後一步raw保留但不列乾淨完成。此前94乾淨步驟未變；合計185。
- 新批次所有92步格式錯誤0、input mismatch0；停止後四GPU0MiB/0%、無compute PID。
- 原始報告及raw不修改；本補充的有效性標記見results/call_validity.csv。所有回存原始檔已再次SHA256驗證。
- 122B951已完成；32B仍維持原TP4/0.85、未新增allocator override，也未自動重試。下一步需先驗證32B記憶體管理設定再續跑；完整三模型分析仍待32B齊951。
