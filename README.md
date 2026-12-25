# tokencost

零依赖的 LLM token 用量与费用统计 CLI：读取 OpenAI 兼容格式的响应或日志（JSON / JSONL），按模型汇总 token 数并估算花销。

## 为什么需要它

- 调用了多少 token、花了多少钱，往往散落在日志里，难以复盘；
- 需要一个能直接接入现有日志、不引入任何第三方依赖的轻量工具；
- 既支持单条响应 JSON，也支持 JSONL 日志和嵌套 JSON。

## 功能

- 解析 `model` + `usage`（`prompt_tokens` / `completion_tokens`，也兼容 `input_tokens` / `output_tokens`）
- 支持整文件 JSON、JSONL、以及嵌套在数组/对象里的响应
- 按模型聚合调用次数、输入/输出 token、估算费用
- 支持模型名带日期后缀的前缀匹配（如 `gpt-4o-2024-08-06`）
- 自定义价格表、预算上限（超出返回退出码 2）
- 输出格式：表格 / JSON / CSV

## 安装

无需安装即可直接运行：

```bash
python -m tokencost report examples/sample_usage.jsonl
```

也可以作为命令安装（可编辑安装）：

```bash
pip install -e .
tokencost report examples/sample_usage.jsonl
```

要求 Python 3.9+。

## 用法

```bash
# 表格报告
tokencost report examples/sample_usage.jsonl

# 使用自定义价格表（USD / 1M tokens）
tokencost report examples/sample_usage.jsonl --prices examples/prices.json

# JSON 输出
tokencost report examples/sample_usage.jsonl --json

# CSV 输出
tokencost report examples/sample_usage.jsonl --csv

# 预算上限：估算费用超出 $5 时退出码为 2
tokencost report examples/sample_usage.jsonl --budget 5
```

输出示例：

```
Model              Calls  Input tok  Output tok  Cost (USD)
-----------------------------------------------------------
gpt-4o                 1      1,200         350    0.006500
gpt-4o-2024-08-06      1      2,000         600    0.011000
gpt-4o-mini            1        800         200    0.000240
-----------------------------------------------------------
TOTAL                  3      4,000       1,150    0.017740
```

## 输入格式

单条 OpenAI 风格响应：

```json
{"model": "gpt-4o", "usage": {"prompt_tokens": 100, "completion_tokens": 50}}
```

JSONL 日志（每行一条）：

```json
{"model":"gpt-4o","usage":{"prompt_tokens":1200,"completion_tokens":350}}
{"model":"gpt-4o-mini","usage":{"prompt_tokens":800,"completion_tokens":200}}
```

价格表文件：

```json
{
  "gpt-4o": [2.50, 10.00],
  "gpt-4o-mini": [0.15, 0.60]
}
```

## 价格表

`tokencost/pricing.py` 中的 `DEFAULT_PRICES` 为示例价格，会随厂商调价而过时，请以官方定价页为准并通过 `--prices` 覆盖或直接更新该文件。找不到价格的模型费用按 0 计，并在 stderr 给出提示。

## 开发与测试

```bash
python -m unittest discover -s tests -v
python -m tokencost report examples/sample_usage.jsonl
```

## 参与贡献

欢迎 issue 和 PR，详见 [CONTRIBUTING.md](CONTRIBUTING.md)。安全问题请按 [SECURITY.md](SECURITY.md) 私下反馈。参与即表示你同意遵守 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 更多文档

- [设计说明](docs/DESIGN.md)：数据流与关键取舍
- [路线图](docs/ROADMAP.md)：后续版本计划

## English

A zero-dependency CLI that aggregates LLM token usage from OpenAI-style responses and JSON/JSONL logs, estimates cost per model, supports custom price tables and a budget cap, and renders table / JSON / CSV reports.

```bash
python -m tokencost report examples/sample_usage.jsonl
python -m unittest discover -s tests -v
```

## 许可证

[MIT](LICENSE)
