Argon 原始 HTTP request 保存 inlineData.data.base64_sha256，可用重建片段 base64 的 SHA256 核對實際送出 bytes。F 已保存 100 clips/request audits/cpu counts；32B 亦跑過 100，但使用者僅明確允許 122B F 重用，32B 全部重跑。

已授權刪除僅兩Qwen3.8 cache；釋放297254260736bytes，剩320756817920bytes。GPU idle驗證通過。最大CPU input含8192輸出仍低於262144。
