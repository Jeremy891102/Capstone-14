# 32B OOM單步重試

使用者授權：原OOM步驟重試一次。

1. 已查VM剩318.96GB、四GPU空閒。
2. 已完成：原argv（TP4、0.85）、原prompt/片段SHA256、fresh CPU70894，再單獨重試一次；僅cache新路徑。
3. 已保存原始response、OOM/log、延遲/顯存與報告；commit/push同分支。

禁止調參、改環境、刪檔或自動續跑全批。

結果：重試通過；input70894、26.32秒，OOM/error/格式錯誤0。所有證據已回存並驗證SHA256。全批未續跑。
