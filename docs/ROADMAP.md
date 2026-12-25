# Roadmap

目标：保持零依赖、易接入，把「日志 → 用量 → 费用 → 预算」这条链路做扎实。

## v0.2（近期）

- [ ] 支持 OpenAI 流式响应的 usage 块（`stream_options.include_usage`）
- [ ] 按日期/会话分组统计（`--by day`、`--by session`）
- [ ] 缓存 token 单独计价（`prompt_tokens_details.cached_tokens`）
- [ ] `--prices` 支持内置命名价格表（如 `--prices official-2026-12`）

## v0.3（中期）

- [ ] 从 HTTP 代理抓取 usage 的示例脚本（仅本地调试）
- [ ] 输出 Markdown 报告，便于贴进 issue / 周报
- [ ] 价格表 JSON Schema 与校验命令 `tokencost validate-prices`
- [ ] GitHub Action：在 PR 中评论本次调用费用估算

## 非目标

- 不做网络请求、不上传日志、不托管密钥；
- 不做 tokenizer 级别的精确计数（以 API 返回的 usage 为准）。

欢迎在 issue 中补充你需要的功能并参与投票。
