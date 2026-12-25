"""从 OpenAI 兼容格式的响应/日志中提取 token 用量记录。"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Iterable


@dataclass
class UsageRecord:
    model: str
    prompt_tokens: int
    completion_tokens: int
    source: str = ""

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def _to_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def record_from_object(obj: Any, source: str = "") -> UsageRecord | None:
    """若 obj 看起来像一条响应/日志记录，返回 UsageRecord，否则返回 None。"""
    if not isinstance(obj, dict):
        return None
    model = obj.get("model") or obj.get("model_name")
    if not isinstance(model, str) or not model:
        return None

    usage = obj.get("usage")
    if isinstance(usage, dict):
        prompt = usage.get("prompt_tokens", usage.get("input_tokens", 0))
        completion = usage.get("completion_tokens", usage.get("output_tokens", 0))
        return UsageRecord(model, _to_int(prompt), _to_int(completion), source)

    if "prompt_tokens" in obj or "input_tokens" in obj:
        prompt = obj.get("prompt_tokens", obj.get("input_tokens", 0))
        completion = obj.get("completion_tokens", obj.get("output_tokens", 0))
        return UsageRecord(model, _to_int(prompt), _to_int(completion), source)
    return None


def walk_records(obj: Any, source: str = "") -> Iterator[UsageRecord]:
    """递归遍历嵌套 JSON，找出所有用量记录。"""
    record = record_from_object(obj, source)
    if record is not None:
        yield record
        return
    if isinstance(obj, dict):
        for value in obj.values():
            yield from walk_records(value, source)
    elif isinstance(obj, list):
        for item in obj:
            yield from walk_records(item, source)


def iter_file_records(path: str | Path) -> Iterator[UsageRecord]:
    """支持整文件 JSON 或逐行 JSONL，报错时给出行号。"""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    stripped = text.strip()
    if not stripped:
        return

    try:
        data = json.loads(stripped)
    except json.JSONDecodeError:
        for lineno, line in enumerate(stripped.splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"{path}:{lineno}: 非法 JSON（{exc.msg}）"
                ) from exc
            yield from walk_records(data, source=f"{path}:{lineno}")
    else:
        yield from walk_records(data, source=str(path))


def iter_records(paths: Iterable[str | Path]) -> Iterator[UsageRecord]:
    for path in paths:
        yield from iter_file_records(path)
