# Qwen oracle 同步驟分析

2026-11-28：完成；只下載三份既有 field_scores，未重跑模型、未使用 GPU。直連 SSH reset，改用既有 bigpurple multiplex socket 跳板成功。

在 oracle-order-scoring 核對 Qwen oracle 和 Argon paired_bool.json：951 IDs 逐一相同、差集 0，GT／分組相同，三條件都有答案；排除含 Order 後 753 步。沿用 Argon seed 20261124、64 錄影共用 2,000 次抽樣。CPU 分析入口 results/cc4d_qwen_matched.py，輸出在 results/cc4d_oracle_order_20261125/qwen_matched_*，report.md 已新增段落。

獨立逐錄影重抽核算全部 10 個 BA CI 通過，舊版點估計不變；既有分類測試及新 bootstrap multiplicity／pairing 測試通過。系統 Python 缺 pytest，改用 Anaconda Python 加 PYTHONPATH=src。NumPy BLAS matmul 出現浮點警告，改為整數權重逐項乘加；結果與獨立迴圈一致。

全部951：oracle/k8/kall BA 53.04/53.54/51.49%；非Order753：53.84/53.70/52.03%。四個 oracle 配對 BA 差異 CI 均含0。逐步 CSV 和來源 SHA256 已保存；下一步無需模型工作。
