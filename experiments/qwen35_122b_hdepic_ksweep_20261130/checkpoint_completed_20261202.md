# 2026-12-02 完成 checkpoint

已完成6862calls（3431video、3431novideo，含37pilot重用），23,360逐題預測。full最後呼叫2026-12-01T06:06:44-05:00；所有GPU已0MiB/0%。格式錯誤/not_visible/棄答/OOM/servererror全0。

結果：122B video gain k8=18.3219pp，k32=14.1695pp；k32−k8 −4.1524pp，95%CI[-6.8065,-1.4983]。Argon對應−10.7021pp[-13.7414,-7.7055]。k8−k1 gain +0.3425pp[-2.3545,3.1678]。支持大k時增益下降，不識別內部注意力機制。

先前完成監控於12/1讀到completed，但回收tar時SSH中斷；沒有模型重試。本次使用既有bigpurple SSH master作ProxyCommand，恢復98,957,225-byte完整archive到新檔，原29MB中斷檔保留未刪。全部原始回應/metadata/metrics/logs已取回；僅runtime caches未納入證據bundle。遠端原檔不變。

驗證：全6862raw responses獨立解析、stop/no-thinking/鍵值/凍結文字題序/無影片payload SHA/媒體metadata/正式k順序均通過。全部5k×3outcome Argon點估計/CI精確重現；10,000次video bootstrap/seed20261027/shared indices。2個protocol測試通過；圖已目視檢查。獨立raw-response hash集合與分析匯出完全一致。

report.md、兩張格式的同一並排圖、準確率/contrast/偏向/位置/錯誤CSV、per-field/per-call/per-video、bootstrap_indices.npy、completion_audit.json與rawhashes均已產生。122B實際日期11/30–12/1；32B僅匹配有影片5k、無匹配novideo；Argon比較差異列於報告。

本次未啟動任何GPU、未重跑模型、未下載權重、未更動既有環境、未刪除檔案或修改既有baseline結果。下一步僅commit/push新branch與確認遠端ref。
