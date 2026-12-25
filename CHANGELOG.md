# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 风格，版本号遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## [0.1.0] - 2026-12-25

### Added

- 从 JSON / JSONL 响应与日志中提取 token 用量（兼容 `prompt_tokens` / `completion_tokens` 与 `input_tokens` / `output_tokens`）
- 按模型汇总调用次数、输入/输出 token 与估算费用
- 模型名前缀匹配（兼容带日期后缀的模型名）
- 自定义价格表、预算上限检查
- 表格 / JSON / CSV 三种输出格式
