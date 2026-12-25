"""模型价格表：USD / 1M tokens，(input, output)。

默认价格仅为示例，请以官方定价页为准，按需通过 --prices 覆盖或更新本文件。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Mapping, Optional, Tuple

# 示例价格：USD / 1M tokens (input, output)
DEFAULT_PRICES: Dict[str, Tuple[float, float]] = {
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1-nano": (0.10, 0.40),
    "o3": (2.00, 8.00),
    "o4-mini": (1.10, 4.40),
}


def normalize_model(name: str) -> str:
    """把模型名规范化为小写、去掉 provider 前缀。"""
    name = (name or "").strip().lower()
    if "/" in name:
        name = name.rsplit("/", 1)[-1]
    return name


def _coerce_price(name: str, value: object) -> Tuple[float, float]:
    if isinstance(value, dict):
        return (float(value.get("input", 0.0)), float(value.get("output", 0.0)))
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return (float(value[0]), float(value[1]))
    raise ValueError(
        f"价格格式错误: {name!r} -> {value!r}，"
        '应为 [input, output] 或 {"input": .., "output": ..}'
    )


def resolve_prices(prices: Optional[Mapping[str, object]] = None) -> Dict[str, Tuple[float, float]]:
    """合并默认价格与自定义价格（自定义同名项覆盖默认值）。"""
    merged: Dict[str, Tuple[float, float]] = dict(DEFAULT_PRICES)
    if prices:
        for key, value in prices.items():
            merged[normalize_model(key)] = _coerce_price(str(key), value)
    return merged


def load_prices(path: str | Path) -> Dict[str, Tuple[float, float]]:
    """从 JSON 文件读取自定义价格表，格式: {"gpt-4o": [2.5, 10.0]}。"""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"价格文件应为 JSON 对象: {path}")
    return resolve_prices(data)


def lookup_price(
    model: str, prices: Mapping[str, Tuple[float, float]]
) -> Optional[Tuple[float, float]]:
    """精确匹配，否则取最长前缀匹配（兼容带日期后缀的模型名）。"""
    name = normalize_model(model)
    if name in prices:
        return prices[name]
    candidates = [key for key in prices if name.startswith(key)]
    if candidates:
        return prices[max(candidates, key=len)]
    return None


def cost_for_model(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    prices: Mapping[str, Tuple[float, float]],
) -> Optional[float]:
    """计算一次调用的估算费用（USD）；找不到价格时返回 None。"""
    price = lookup_price(model, prices)
    if price is None:
        return None
    return (prompt_tokens / 1_000_000) * price[0] + (
        completion_tokens / 1_000_000
    ) * price[1]
