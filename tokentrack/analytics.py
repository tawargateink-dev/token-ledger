from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total_cost = sum(float(r["cost"]) for r in rows)
    input_tokens = sum(int(r["input_tokens"]) for r in rows)
    output_tokens = sum(int(r["output_tokens"]) for r in rows)
    cache_write = sum(int(r["cache_write_tokens"]) for r in rows)
    cache_read = sum(int(r["cache_read_tokens"]) for r in rows)
    prompt_total = input_tokens + cache_write + cache_read
    return {
        "cost": round(total_cost, 4),
        "requests": len(rows),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_write_tokens": cache_write,
        "cache_read_tokens": cache_read,
        "total_tokens": input_tokens + output_tokens + cache_write + cache_read,
        "cache_hit_rate": round(cache_read / prompt_total * 100, 1) if prompt_total else 0.0,
        "estimated_rows": sum(int(r["price_estimated"]) for r in rows),
    }


def daily_series(rows: list[dict[str, Any]], days: int = 30) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, float]] = defaultdict(lambda: {"cost": 0.0, "requests": 0})
    for row in rows:
        day = str(row["ts"])[:10]
        buckets[day]["cost"] += float(row["cost"])
        buckets[day]["requests"] += 1

    today = date.today()
    result = []
    for offset in range(days - 1, -1, -1):
        day = (today - timedelta(days=offset)).isoformat()
        result.append(
            {
                "day": day,
                "label": day[5:],
                "cost": round(buckets[day]["cost"], 4),
                "requests": int(buckets[day]["requests"]),
            }
        )
    return result


def breakdown(rows: list[dict[str, Any]], field: str) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"cost": 0.0, "requests": 0, "tokens": 0}
    )
    for row in rows:
        key = str(row.get(field) or "unknown")
        groups[key]["cost"] += float(row["cost"])
        groups[key]["requests"] += 1
        groups[key]["tokens"] += (
            int(row["input_tokens"])
            + int(row["output_tokens"])
            + int(row["cache_write_tokens"])
            + int(row["cache_read_tokens"])
        )
    result = [
        {"name": name, **values, "cost": round(values["cost"], 4)}
        for name, values in groups.items()
    ]
    return sorted(result, key=lambda item: item["cost"], reverse=True)


def forecast(rows: list[dict[str, Any]], budget: float, days: int = 30) -> dict[str, Any]:
    """Very simple projection: average of the last 7 days × days."""
    recent = daily_series(rows, min(7, days))
    average = round(sum(day["cost"] for day in recent) / len(recent), 4) if recent else 0.0
    spent = summary(rows)["cost"]
    remaining = budget - spent
    days_left = None
    if average > 0 and remaining > 0:
        days_left = int(remaining / average)
    return {
        "average_daily": average,
        "projected": round(average * days, 4),
        "spent": round(spent, 4),
        "remaining": round(remaining, 4),
        "days_left": days_left,
    }


def budget_status(spent: float, budget: float) -> dict[str, Any]:
    if budget <= 0:
        return {"budget": 0.0, "spent": spent, "percent": 0.0, "remaining": 0.0, "over": False}
    return {
        "budget": budget,
        "spent": spent,
        "percent": min(round(spent / budget * 100, 1), 100.0),
        "remaining": round(budget - spent, 4),
        "over": spent > budget,
    }
