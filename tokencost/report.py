"""聚合 token 用量并计算费用。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Set, Tuple

from .parser import UsageRecord
from .pricing import cost_for_model, normalize_model


@dataclass
class ModelSummary:
    model: str
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def as_dict(self) -> dict:
        return {
            "model": self.model,
            "calls": self.calls,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "cost_usd": round(self.cost, 6),
        }


def summarize(
    records: Iterable[UsageRecord],
    prices: Mapping[str, Tuple[float, float]],
) -> Tuple[List[ModelSummary], Set[str]]:
    """按模型汇总。返回 (按模型名排序的摘要列表, 无价格的模型集合)。"""
    models: Dict[str, ModelSummary] = {}
    unpriced: Set[str] = set()

    for record in records:
        key = normalize_model(record.model)
        summary = models.get(key)
        if summary is None:
            summary = models[key] = ModelSummary(key)
        summary.calls += 1
        summary.prompt_tokens += record.prompt_tokens
        summary.completion_tokens += record.completion_tokens

        cost = cost_for_model(
            key, record.prompt_tokens, record.completion_tokens, prices
        )
        if cost is None:
            unpriced.add(key)
        else:
            summary.cost += cost

    return [models[name] for name in sorted(models)], unpriced


def total_of(summaries: Iterable[ModelSummary]) -> ModelSummary:
    total = ModelSummary("TOTAL")
    for item in summaries:
        total.calls += item.calls
        total.prompt_tokens += item.prompt_tokens
        total.completion_tokens += item.completion_tokens
        total.cost += item.cost
    return total
