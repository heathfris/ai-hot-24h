# Examples

运行产出的日报默认写入仓库外观的 `reports/` 目录。这个目录被 `.gitignore` 忽略，避免把实时数据和个人运行日志提交到仓库。

测试使用内置的脱机 fixture 和 monkeypatch，不调用真实 API。
