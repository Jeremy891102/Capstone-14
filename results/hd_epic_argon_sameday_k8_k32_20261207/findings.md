# 稽核發現

影片來源：/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/vertex_argon_full_size{8,32}_20261028。
無影片來源：Capstone/argon_novideo/frozen、results/hd_epic_argon_novideo_batching_20261125/inputs。
原影片快照以 sha256/bytes/path 代替 inlineData.data；不能視為實際 HTTP body hash。

已驗證 730 筆快照完全一致、365 對只差影片 part。原 wire hash、runtime 版本、後端預設／revision 及影片 width 證據有缺口。73 個本機凍結路徑皆不存在，未查遠端。價格以 12/7 官方頁重查：4/.2/20；全跑歷史 cache 估算 $44.993701、無 cache $68.690824（均未抵扣）。見 report.md。

補查：找到較早 Python3.12.3/httpx0.28.1 證據，但不能證明10/28 runtime。Azure 172.191.169.231 SSH認證遭拒。三份既有evidence archives不含影片。詳見 followup_evidence_20261207.json。
