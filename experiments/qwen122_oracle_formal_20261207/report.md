122B同prompt單步oracle的951步Q1平衡準確率為54.01%，排除Order後753步為55.12%，答「做對了」比例90.96%；完整32B新oracle仍待完成。

| 分母 | 新oracle BA % [95% CI] | 既有k8 BA % [95% CI] | 既有kall BA % [95% CI] |
|---|---|---|---|
| all951 | 54.01 [52.14, 56.13] | 49.96 [47.55, 52.35] | 50.69 [48.74, 52.74] |
| no_order753 | 55.12 [52.61, 57.87] | 49.59 [47.35, 52.08] | 51.64 [49.01, 54.51] |

## 配對差異

| 差異 | 951 BA Δ pp [95% CI] | 753 BA Δ pp [95% CI] |
|---|---|---|
| oracle−k8 | 4.05 [1.32, 7.09] | 5.53 [2.41, 8.77] |
| oracle−kall | 3.32 [1.12, 5.78] | 3.48 [0.51, 6.37] |

## 與Argon同prompt比較

| 模型 | 951 BA % [95% CI] | 753 BA % [95% CI] | 答做對 % [95% CI] |
|---|---|---|---|
| Argon_oracle | 69.96 [67.04, 72.82] | 72.53 [69.40, 75.77] | 58.04 [54.34, 61.35] |
| 122B_oracle | 54.01 [52.14, 56.13] | 55.12 [52.61, 57.87] | 90.96 [88.59, 93.10] |

## 各步驟類型Q1準確率

| 步驟類型 | n | 122B % [95% CI] | Argon % [95% CI] |
|---|---|---|---|
| done correctly | 411 | 95.62 [93.37, 97.57] | 81.02 [77.62, 84.27] |
| no Order | 342 | 14.62 [10.16, 19.55] | 64.04 [58.73, 69.38] |
| Order + other | 94 | 12.77 [5.75, 20.00] | 70.21 [57.55, 81.98] |
| Order only | 104 | 4.81 [1.20, 9.20] | 31.73 [22.69, 42.11] |

## Q2 A–E exact match

| 條件 | n | exact match % [95% CI] |
|---|---|---|
| 122B_oracle | 950 | 54.74 [51.40, 57.88] |
| Argon_oracle | 950 | 60.00 [57.07, 62.97] |
| always_empty | 950 | 54.21 [51.01, 57.14] |

## Q2各類型Recall與FPR

| 類型 | Recall % [95% CI] | FPR % [95% CI] |
|---|---|---|
| A Preparation | 5.84 [1.38, 11.63] | 0.49 [0.12, 1.01] |
| B Measurement | 11.93 [5.71, 19.00] | 0.83 [0.24, 1.57] |
| C Technique | 8.93 [4.29, 13.86] | 3.58 [2.05, 5.37] |
| D Timing | 11.86 [4.61, 21.28] | 0.34 [0.00, 0.78] |
| E Temperature | 10.00 [0.00, 26.32] | 0.11 [0.00, 0.33] |

## not_visible、棄答與格式

| 條件 | Q1 not_visible | Q1其他棄答/無效 | Q2 not_visible | Q2其他棄答/無效 |
|---|---|---|---|---|
| 122B_oracle | 1 | 0 | 0 | 0 |
| Argon_oracle | 4 | 0 | 4 | 0 |

- 122B所有951 calls格式錯誤：0；本次正式841＋試跑10＋重用100=951。
- Q1 not_visible及其他棄答/無效計錯，保留分母；Q2 not_visible/無效的exact match計錯。Recall/FPR沿Argon方法，未選中的類別視為未預測陽性；棄答會降低Recall，不增加FPR。
- Q2分母950：一個performed step原本沒有Q2標註，不補造。

## 方法、執行與來源

- 完全沿用Argon Cluster方法：64錄影bootstrap2000次、seed20261124；所有條件與Q2共用draws，95% percentile CI；oracle−k8/kall為每次draw的配對差異。
- 正式841步＋已完成試跑10步＋核對可重用F100步互斥且完整等於951 IDs。重用清單見../qwen_oracle_single_20261207/reuse_audit.json；本次raw/reused_F保存完整原始回應與audit。
- prompt逐字與Argon原HTTP request相同；原影片base64 SHA256/長度及MP4 SHA256逐一核對，標註±5秒、480px、2fps。CPU全幀tokens與所有實際usage逐一相符，見per_call.csv。
- Qwen3.5-122B-A10B GPTQ-Int4，Gate2 attempt6設定：TP4、gpu_memory_utilization0.60、expandable_segments:True及garbage_collection_threshold:0.75（兩個allocator環境變數同值）、enable_thinking=false、temperature0、max_tokens8192、JSON object。完整argv/env見raw/full/launch.json。
- raw/full/summary.json的total_steps為formal841＋F100=941，不含獨立pilot10；本分析以已核對的951個唯一report IDs合併，不依該階段小計當總分母。
- 比較答案凍結於../qwen_oracle_single_20261207/frozen_comparators.json，原來源SHA256亦在該檔；已重現Argon BA69.96%/Q2 EM60.00%與122B k8/kall BA49.96%/50.69%。
- 本次只完成122B；32B完整新oracle及其與舊A–G prompt14.6%答做對率的完整比較仍待完成，不用部分樣本取代。舊停止報告與單步重試均保留不改。
- 原始response/audit/result、啟動與server logs保存在raw/；transfer_manifest.json保存全部回存檔SHA256；results/raw_index.json列951個response來源及重用標記。
- 不下載權重、不改既有環境、不刪檔、不更改既有已完成結果。
