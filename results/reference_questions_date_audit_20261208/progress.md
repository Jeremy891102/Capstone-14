2026-12-08：完成日期與成本稽核。12格/固定2336題/HD四格逐題預測/CC4D Qwen6112原始成功attempts/73部媒體SHA通過離線核對。HD四格9344calls估價：760.728660美元（無cache）、380.100539美元（歷史cache量）；50%情境380.364330/190.050270美元。實際推論0，費用0。兩VM唯讀SSH連線拒絕；H2原始首末call缺失，Qwen revision及歷史server版本未保存。

解析更正：historical_single_predictions含3212筆，只依full73既定2336題cohort取子集；novideo usage欄名為completion_including_reasoning，不是baseline的completion_tokens_including_reasoning。未更動原檔。

下一步：commit/push本目錄；只交付時間與成本，不重跑。

CSV初版使用csv模組預設CRLF造成git whitespace check失敗；已改LF，資料內容不變。

Follow-up 2026-12-08：追查H2時間。Azure現在可達但預設SSH認證失敗；本機無gcloud安裝/config。發現full completion artifacts mtime為11/03 18:43 UTC，僅間接上界；pilot原call有started_unix，將用retained hash核對是否屬full73後保留實際時間證據。

H2補查完成：8筆pilot context7原始response createTime為2026-10-28 19:54:47.005195至19:59:20.047846 UTC；依原runner僅加入reused_from後重建SHA，8/8吻合full73 retained manifest，並逐筆比對prediction與三種token數。full completion artifacts birthtime/mtime為11/03 18:43:25.912 UTC，僅間接完成日期。全2336首末仍未知。Azure認證失敗；Cloud Console被ToS畫面擋住未接受，無billing/logging讀取。未推論、未花費；已補報告與CSV，待commit/push。
