"""命令行入口: tokencost report FILE..."""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from typing import List, Sequence

from . import __version__
from .parser import iter_records
from .pricing import load_prices, resolve_prices
from .report import ModelSummary, summarize, total_of


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tokencost",
        description="统计 LLM token 用量并估算费用（零依赖，支持 JSON / JSONL 日志）",
    )
    parser.add_argument("--version", action="version", version=f"tokencost {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)
    report = sub.add_parser("report", help="从响应/日志文件生成费用报告")
    report.add_argument("files", nargs="+", help="JSON 或 JSONL 文件路径")
    report.add_argument(
        "--prices",
        help='自定义价格表 JSON 文件，例如 {"gpt-4o": [2.5, 10.0]}（USD / 1M tokens）',
    )
    report.add_argument("--budget", type=float, help="预算上限（USD），超出时退出码为 2")
    group = report.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true", help="输出 JSON")
    group.add_argument("--csv", action="store_true", help="输出 CSV")
    return parser


def _print_table(summaries: List[ModelSummary], total: ModelSummary) -> None:
    header = ("Model", "Calls", "Input tok", "Output tok", "Cost (USD)")
    rows = [
        (
            s.model,
            str(s.calls),
            f"{s.prompt_tokens:,}",
            f"{s.completion_tokens:,}",
            f"{s.cost:.6f}",
        )
        for s in summaries
    ]
    rows.append(
        (
            "TOTAL",
            str(total.calls),
            f"{total.prompt_tokens:,}",
            f"{total.completion_tokens:,}",
            f"{total.cost:.6f}",
        )
    )
    widths = [len(header[i]) for i in range(len(header))]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def fmt(row: Sequence[str]) -> str:
        cells = []
        for i, cell in enumerate(row):
            cells.append(cell.ljust(widths[i]) if i == 0 else cell.rjust(widths[i]))
        return "  ".join(cells)

    line = "-" * (sum(widths) + 2 * (len(widths) - 1))
    print(fmt(header))
    print(line)
    for row in rows[:-1]:
        print(fmt(row))
    print(line)
    print(fmt(rows[-1]))


def _render_json(summaries: List[ModelSummary], total: ModelSummary, unpriced, budget) -> str:
    payload = {
        "models": [s.as_dict() for s in summaries],
        "total": total.as_dict(),
        "unpriced_models": sorted(unpriced),
        "budget_usd": budget,
        "over_budget": bool(budget is not None and total.cost > budget),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _render_csv(summaries: List[ModelSummary], total: ModelSummary) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["model", "calls", "prompt_tokens", "completion_tokens", "cost_usd"])
    for s in summaries:
        writer.writerow([s.model, s.calls, s.prompt_tokens, s.completion_tokens, f"{s.cost:.6f}"])
    writer.writerow(
        ["TOTAL", total.calls, total.prompt_tokens, total.completion_tokens, f"{total.cost:.6f}"]
    )
    return buf.getvalue().rstrip("\n")


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command != "report":
        print(f"未知命令: {args.command}", file=sys.stderr)
        return 2

    try:
        prices = load_prices(args.prices) if args.prices else resolve_prices()
        summaries, unpriced = summarize(iter_records(args.files), prices)
    except (OSError, ValueError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1

    total = total_of(summaries)

    if args.json:
        print(_render_json(summaries, total, unpriced, args.budget))
    elif args.csv:
        print(_render_csv(summaries, total))
    else:
        _print_table(summaries, total)

    if unpriced:
        print(
            "提示: 以下模型没有价格，费用按 0 计: " + ", ".join(sorted(unpriced)),
            file=sys.stderr,
        )
    if total.calls == 0:
        print("提示: 没有找到任何用量记录（需包含 model 与 usage 字段）。", file=sys.stderr)

    if args.budget is not None and total.cost > args.budget:
        print(
            f"警告: 估算费用 ${total.cost:.4f} 超过预算上限 ${args.budget:.4f}",
            file=sys.stderr,
        )
        return 2
    return 0
