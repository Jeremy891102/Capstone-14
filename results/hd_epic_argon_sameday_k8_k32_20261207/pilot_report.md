試跑完成 20/20 calls、格式有效 20/20；未抵扣費用 US$1.423975。第3步未啟動，成功結果將沿用，不重跑。

# 20-call 試跑報告

兩部影片 hdepic-dense-035、hdepic-dense-024，seed20261027。每部依序 video k8×4 → video k32×1 → no-video k8×4 → no-video k32×1。全部實際送出完整body hash與預期一致。每個條件×k最多64題；下表僅代表這兩部影片，不能推論73部正式結果或主結論。

## 格式、tokens、費用與延遲

| 序號 | 條件 | k | call_id | input | cached | output | thinking | 未抵扣 US$ | 延遲秒 | implicit cache | 格式 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | video | 8 | hdepic-dense-035::batch=1 | 37266 | 0 | 111 | 588 | 0.163044 | 22.152 | 未命中 | 有效 |
| 2 | video | 8 | hdepic-dense-035::batch=2 | 37264 | 0 | 110 | 0 | 0.151256 | 18.199 | 未命中 | 有效 |
| 3 | video | 8 | hdepic-dense-035::batch=3 | 37265 | 0 | 110 | 0 | 0.151260 | 19.771 | 未命中 | 有效 |
| 4 | video | 8 | hdepic-dense-035::batch=4 | 37257 | 35171 | 109 | 470 | 0.026958 | 16.665 | 命中 | 有效 |
| 5 | video | 32 | hdepic-dense-035::batch=1 | 43374 | 0 | 419 | 0 | 0.181876 | 10.829 | 未命中 | 有效 |
| 6 | no_video | 8 | hdepic-dense-035::batch=1 | 2263 | 0 | 111 | 0 | 0.011272 | 4.569 | 未命中 | 有效 |
| 7 | no_video | 8 | hdepic-dense-035::batch=2 | 2261 | 0 | 110 | 530 | 0.021844 | 9.700 | 未命中 | 有效 |
| 8 | no_video | 8 | hdepic-dense-035::batch=3 | 2262 | 0 | 110 | 0 | 0.011248 | 3.623 | 未命中 | 有效 |
| 9 | no_video | 8 | hdepic-dense-035::batch=4 | 2254 | 0 | 109 | 0 | 0.011196 | 3.389 | 未命中 | 有效 |
| 10 | no_video | 32 | hdepic-dense-035::batch=1 | 8371 | 0 | 419 | 0 | 0.041864 | 7.112 | 未命中 | 有效 |
| 11 | video | 8 | hdepic-dense-024::batch=1 | 31016 | 0 | 111 | 0 | 0.126284 | 11.685 | 未命中 | 有效 |
| 12 | video | 8 | hdepic-dense-024::batch=2 | 31015 | 0 | 111 | 0 | 0.126280 | 11.111 | 未命中 | 有效 |
| 13 | video | 8 | hdepic-dense-024::batch=3 | 31012 | 28923 | 110 | 0 | 0.016341 | 6.658 | 命中 | 有效 |
| 14 | video | 8 | hdepic-dense-024::batch=4 | 31013 | 0 | 110 | 661 | 0.139472 | 17.415 | 未命中 | 有效 |
| 15 | video | 32 | hdepic-dense-024::batch=1 | 37122 | 0 | 421 | 0 | 0.156908 | 15.034 | 未命中 | 有效 |
| 16 | no_video | 8 | hdepic-dense-024::batch=1 | 2261 | 0 | 111 | 0 | 0.011264 | 3.497 | 未命中 | 有效 |
| 17 | no_video | 8 | hdepic-dense-024::batch=2 | 2260 | 0 | 111 | 0 | 0.011260 | 3.931 | 未命中 | 有效 |
| 18 | no_video | 8 | hdepic-dense-024::batch=3 | 2257 | 0 | 110 | 0 | 0.011228 | 3.967 | 未命中 | 有效 |
| 19 | no_video | 8 | hdepic-dense-024::batch=4 | 2258 | 0 | 110 | 0 | 0.011232 | 6.208 | 未命中 | 有效 |
| 20 | no_video | 32 | hdepic-dense-024::batch=1 | 8367 | 0 | 421 | 0 | 0.041888 | 7.358 | 未命中 | 有效 |

output為可見答案，不含thinking；費用已將兩者加總一次。request未設定explicit cachedContent，故cached tokens>0視為implicit cache命中。

## 與原 run 的逐題比較

| 條件 | k | 題數 | 新準確率 % | 舊準確率 % | 新−舊 pp | 答案一致率 % | 新 thinking tokens | 舊 thinking tokens | 差值 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no_video | 8 | 64 | 34.375 | 42.188 | -7.812 | 54.688 | 530 | 0 | 530 |
| no_video | 32 | 64 | 39.062 | 45.312 | -6.250 | 53.125 | 0 | 0 | 0 |
| video | 8 | 64 | 70.312 | 75.000 | -4.688 | 85.938 | 1719 | 3708 | -1989 |
| video | 32 | 64 | 65.625 | 65.625 | 0.000 | 84.375 | 0 | 0 | 0 |

相同20個原calls按今日費率推估US$1.208936；本次差US$+0.215038。全730calls按本試跑分條件×k平均成本外推約US$51.975，僅兩部影片，受影片長度、thinking與cache差異影響；不是保證或帳單。原730calls歷史估算未抵扣$44.993701（原cache命中量）／$68.690824（無cache）。

原始回應在calls/*.json；逐題答案、逐call tokens/費用/延遲、執行時間與hash見pilot_per_field.csv、pilot_per_call.csv及pilot_execution_log.csv。正式73影片的bootstrap、漂移CI與rescue分析尚未執行，須完成其餘71部後計算。

收集窗口204.731秒；總input388,418／cached64,094／可見output3,444／thinking2,249。獨立GT評分、Decimal費用重算與Azure原始紀錄hash比對通過。
