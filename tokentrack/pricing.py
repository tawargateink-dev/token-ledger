from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# USD per 1,000,000 tokens. Edit ~/.tokenledger/pricing.json to override.
BUILTIN_PRICING: dict[str, dict[str, float]] = {
    "claude-opus-4-1": {"input": 15.0, "output": 75.0},
    "claude-opus-4": {"input": 15.0, "output": 75.0},
    "claude-sonnet-4-5": {"input": 3.0, "output": 15.0},
    "claude-sonnet-4": {"input": 3.0, "output": 15.0},
    "claude-haiku-4-5": {"input": 1.0, "output": 5.0},
    "claude-3-7-sonnet": {"input": 3.0, "output": 15.0},
    "claude-3-5-haiku": {"input": 0.8, "output": 4.0},
    "gpt-4o": {"input": 2.5, "output": 10.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.6},
    "gpt-4.1": {"input": 2.0, "output": 8.0},
    "gpt-4.1-mini": {"input": 0.4, "output": 1.6},
    "o3": {"input": 2.0, "output": 8.0},
    "o4-mini": {"input": 1.1, "output": 4.4},
    "gemini-2.5-pro": {"input": 1.25, "output": 10.0},
    "gemini-2.5-flash": {"input": 0.3, "output": 2.5},
    "deepseek-chat": {"input": 0.27, "output": 1.1},
    "deepseek-reasoner": {"input": 0.55, "output": 2.19},
}


@dataclass(frozen=True)
class Price:
    input: float
    output: float
    cache_write: float
    cache_read: float
    matched: str
    estimated: bool = False


def load_pricing(path: Path | str | None = None) -> dict[str, dict[str, float]]:
    pricing: dict[str, dict[str, float]] = {
        key: dict(value) for key, value in BUILTIN_PRICING.items()
    }
    if path is None:
        return pricing
    file = Path(path)
    if not file.exists():
        return pricing
    data: Any = json.loads(file.read_text(encoding="utf-8"))
    models = data.get("models", data) if isinstance(data, dict) else {}
    if not isinstance(models, dict):
        return pricing
    for name, entry in models.items():
        if isinstance(entry, dict):
            pricing[str(name).lower()] = {str(k): float(v) for k, v in entry.items()}
    return pricing


def resolve(model: str | None, pricing: dict[str, dict[str, float]]) -> Price:
    key = (model or "").strip().lower()
    if not key:
        return Price(0, 0, 0, 0, "unknown", True)

    entry = pricing.get(key)
    matched = key
    if entry is None:
        matched = ""
        for candidate in sorted(pricing, key=len, reverse=True):
            if candidate == "default":
                continue
            if key.startswith(candidate):
                entry, matched = pricing[candidate], candidate
                break

    if entry is None:
        entry = pricing.get("default", {"input": 0.0, "output": 0.0})
        return Price(
            float(entry.get("input", 0)),
            float(entry.get("output", 0)),
            float(entry.get("cache_write", float(entry.get("input", 0)) * 1.25)),
            float(entry.get("cache_read", float(entry.get("input", 0)) * 0.1)),
            "default",
            True,
        )

    in_rate = float(entry.get("input", 0))
    out_rate = float(entry.get("output", 0))
    cw = round(float(entry.get("cache_write", in_rate * 1.25)), 6)
    cr = round(float(entry.get("cache_read", in_rate * 0.1)), 6)
    return Price(in_rate, out_rate, cw, cr, matched)


def cost_for(
    model: str | None,
    tokens: dict[str, int],
    pricing: dict[str, dict[str, float]],
) -> tuple[float, Price]:
    price = resolve(model, pricing)
    total = (
        tokens.get("input_tokens", 0) * price.input
        + tokens.get("output_tokens", 0) * price.output
        + tokens.get("cache_write_tokens", 0) * price.cache_write
        + tokens.get("cache_read_tokens", 0) * price.cache_read
    ) / 1_000_000
    return round(total, 8), price
