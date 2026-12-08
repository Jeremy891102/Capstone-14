2026-12-08：完成日期與成本稽核。12格/固定2336題/HD四格逐題預測/CC4D Qwen6112原始成功attempts/73部媒體SHA通過離線核對。HD四格9344calls估價：760.728660美元（無cache）、380.100539美元（歷史cache量）；50%情境380.364330/190.050270美元。實際推論0，費用0。兩VM唯讀SSH連線拒絕；H2原始首末call缺失，Qwen revision及歷史server版本未保存。

解析更正：historical_single_predictions含3212筆，只依full73既定2336題cohort取子集；novideo usage欄名為completion_including_reasoning，不是baseline的completion_tokens_including_reasoning。未更動原檔。

下一步：commit/push本目錄；只交付時間與成本，不重跑。

CSV初版使用csv模組預設CRLF造成git whitespace check失敗；已改LF，資料內容不變。
