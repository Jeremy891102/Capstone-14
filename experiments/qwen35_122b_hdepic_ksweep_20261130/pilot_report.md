# 單影片試跑（正式結果重用）

hdepic-dense-038：997幀，480×480、2fps，全幀、原始窗口、Case D do_resize=false。37個call均有效JSON，無OOM、格式錯誤、not_visible或棄答。server log已檢查，原始回應重新解析與record逐筆一致。

| k | call_id | 延遲秒 | prompt tokens | output tokens |
|---:|---|---:|---:|---:|
| 1 | hdepic-dense-038::field=loc_3 | 44.415 | 117536 | 14 |
| 1 | hdepic-dense-038::field=loc_426 | 3.780 | 117541 | 16 |
| 1 | hdepic-dense-038::field=loc_494 | 3.040 | 117542 | 16 |
| 1 | hdepic-dense-038::field=loc_612 | 3.016 | 117542 | 16 |
| 1 | hdepic-dense-038::field=loc_684 | 3.089 | 117543 | 16 |
| 1 | hdepic-dense-038::field=loc_747 | 3.093 | 117544 | 16 |
| 1 | hdepic-dense-038::field=loc_795 | 3.049 | 117541 | 16 |
| 1 | hdepic-dense-038::field=loc_1164 | 3.108 | 117545 | 17 |
| 1 | hdepic-dense-038::field=loc_1226 | 3.170 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_1235 | 3.167 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_1248 | 3.182 | 117545 | 17 |
| 1 | hdepic-dense-038::field=loc_1321 | 3.103 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_1842 | 3.183 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_1940 | 3.140 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_2024 | 3.137 | 117545 | 17 |
| 1 | hdepic-dense-038::field=loc_2314 | 3.230 | 117547 | 17 |
| 1 | hdepic-dense-038::field=loc_2523 | 3.132 | 117545 | 17 |
| 1 | hdepic-dense-038::field=loc_3165 | 3.129 | 117545 | 17 |
| 1 | hdepic-dense-038::field=loc_3172 | 3.106 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_3249 | 3.123 | 117545 | 17 |
| 1 | hdepic-dense-038::field=loc_3326 | 3.144 | 117547 | 17 |
| 1 | hdepic-dense-038::field=loc_3397 | 3.165 | 117547 | 17 |
| 1 | hdepic-dense-038::field=loc_3442 | 3.102 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_3851 | 3.127 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_4224 | 3.182 | 117545 | 17 |
| 1 | hdepic-dense-038::field=loc_4664 | 3.161 | 117545 | 17 |
| 1 | hdepic-dense-038::field=loc_5546 | 3.092 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_6643 | 3.089 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_6765 | 3.220 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_8357 | 3.143 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_9583 | 3.096 | 117546 | 17 |
| 1 | hdepic-dense-038::field=loc_9703 | 3.163 | 117546 | 17 |
| 8 | hdepic-dense-038::batch=1 | 12.904 | 119278 | 104 |
| 8 | hdepic-dense-038::batch=2 | 12.887 | 119282 | 104 |
| 8 | hdepic-dense-038::batch=3 | 13.319 | 119296 | 108 |
| 8 | hdepic-dense-038::batch=4 | 13.067 | 119290 | 107 |
| 32 | hdepic-dense-038::batch=1 | 46.277 | 125282 | 411 |

Prefix cache累計hits=4,219,776 / queries=4,363,862，96.6982%。k1冷啟動44.415秒，後續31call平均3.150秒；k8平均13.044秒；k32一call46.277秒。每call完整metrics before/after保留於pilot/calls。

第一次外推pilot_estimate.json保留供稽核；目前採用pilot_estimate_v2.json：把一次影片prefill額外成本（44.415−3.150秒）與各k解碼成本分開，k4/16線性內插，按全體平均幀數/試跑幀數校正。完整video點估計10.7458小時，4卡共42.9831 GPU-hours；1.5倍情境16.1187小時（非CI）。未扣除37個重用calls，未計server startup。單影片外推不提供影片間耗時變異CI。
