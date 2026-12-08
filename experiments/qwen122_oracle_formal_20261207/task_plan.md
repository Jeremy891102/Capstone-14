# 122B正式841步

使用者授權：跑正式的（122B）。

1. 已核對來源SHA、951 IDs及100重用＋10試跑＋841新步驟互斥且完整；VM空間>30GB、四GPU空閒。
2. 進行中：原Gate2 attempt6設定、0.60、allocator及enable_thinking=false；OOM/格式錯誤率>2%/tokens不符即停。
3. 完成後回存raw，合併951步；同Argon bootstrap2000、seed20261124，共用錄影抽樣，完成122B對k8/kall/Argon分析及Q2。
4. 驗證、commit/push codex/qwen-oracle-single-20261207。

不啟動32B；不刪檔、不下載權重、不改環境或既有已完成結果。

最終狀態（已驗證）：122B951步、分析、raw/CSV/report、commit/push全部完成；先前SSH中斷為歷史事件，不代表推論失敗。詳細完成證據見completion_verified.json。32B不在本次續跑範圍，仍未完成。
