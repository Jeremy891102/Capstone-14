# 稽核發現

影片來源：/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/vertex_argon_full_size{8,32}_20261028。
無影片來源：Capstone/argon_novideo/frozen、results/hd_epic_argon_novideo_batching_20261125/inputs。
原影片快照以 sha256/bytes/path 代替 inlineData.data；不能視為實際 HTTP body hash。

已驗證 730 筆快照完全一致、365 對只差影片 part。原 wire hash、runtime 版本、後端預設／revision 及影片 width 證據有缺口。73 個本機凍結路徑皆不存在，未查遠端。價格以 12/7 官方頁重查：4/.2/20；全跑歷史 cache 估算 $44.993701、無 cache $68.690824（均未抵扣）。見 report.md。

補查：找到較早 Python3.12.3/httpx0.28.1 證據，但不能證明10/28 runtime。Azure 172.191.169.231 SSH認證遭拒。三份既有evidence archives不含影片。詳見 followup_evidence_20261207.json。

遠端補查通過：73部SHA/bytes原檔全部一致、480×480/2fps/無音軌，365個影片完整wire hash已重建，原runner/plan/CSV hashes全一致。Azure目前Python3.12.3 build11/25、httpx0.28.1；本機Python3.9.6。原runtime完整版本未凍結，具體沿用值已詢問使用者核定。

20-call試跑完成：全部成功／有效／wire hashes一致，input388418（與舊同20calls相同）/cached64094/output3444/thinking2249，gross$1.4239748。兩片收集窗口204.73秒。k8/k32 video新acc70.3125/65.625%、novideo34.375/39.0625%；一致率video85.9375/84.375%、novideo54.6875/53.125%。僅2片不能判主結論。

正式階段啟動被外部連線阻擋：172.191.169.231:22 Connection refused，發生於等待首個SSH密碼提示前；沒有交付worker payload、沒有新模型請求。直接socket與BatchMode SSH重查同樣拒絕。原20筆與費用$1.4239748不變。已準備run_remaining_after_network_review.py，保留舊marker並採新journal suffix；AST比較確認所有API呼叫與其他執行邏輯不變。
