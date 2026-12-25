# 设计说明

## 数据流

```
文件 (JSON / JSONL)
   └─ parser.iter_file_records ──> [UsageRecord]
                                     └─ report.summarize(prices) ──> [ModelSummary] + unpriced
                                                                        └─ cli 输出 / 预算判定
```

## 关键决策

### 1. 以 usage 字段为准，不做 tokenizer 计数

API 返回的 `usage` 是计费口径。项目不对文本重新分词，避免引入 tiktoken 等依赖以及口径不一致。

### 2. 零运行时依赖

只使用标准库，便于在 CI、离线环境、单文件分发场景使用。代价是 JSON 解析只支持结构良好的输入；报错带行号，够用。

### 3. 模型名规范化与价格匹配

- `normalize_model`：小写、去掉 `provider/` 前缀；
- 价格查找：精确匹配优先，其次取最长前缀匹配，因此 `gpt-4o-2024-08-06` 会命中 `gpt-4o` 的价格；
- 聚合按规范化后的实际模型名分组，保留日期后缀差异，便于发现具体版本的费用。

### 4. 未定价模型按 0 计并在 stderr 提示

宁可显式提示，也不静默猜测价格。`--prices` 可随时补充自定义模型。

### 5. 预算检查使用退出码

`--budget` 超出时返回 2，便于在脚本或 CI 中直接判断。

### 6. 未知字段宽容处理

解析器只要求 `model` 与 `usage`（或平铺 token 字段），其余字段忽略，因此兼容 OpenAI、兼容网关以及 Anthropic 风格的 `input_tokens` / `output_tokens`。
