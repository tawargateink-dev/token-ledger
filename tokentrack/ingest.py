from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Iterator

from .pricing import cost_for, load_pricing

TOKEN_KEYS = (
    "input_tokens",
    "output_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
    "prompt_tokens",
    "completion_tokens",
)


def _as_int(value: Any) -> int:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value)
    return 0


def _tokens(usage: dict[str, Any]) -> dict[str, int]:
    return {
        "input_tokens": _as_int(
            usage.get("input_tokens", usage.get("prompt_tokens", usage.get("promptTokens")))
        ),
        "output_tokens": _as_int(
            usage.get("output_tokens", usage.get("completion_tokens", usage.get("completionTokens")))
        ),
        "cache_write_tokens": _as_int(
            usage.get("cache_creation_input_tokens", usage.get("cache_creation_tokens", usage.get("cache_write_tokens")))
        ),
        "cache_read_tokens": _as_int(
            usage.get("cache_read_input_tokens", usage.get("cache_read_tokens", usage.get("cached_prompt_tokens")))
        ),
    }


def _model_name(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("slug", "id", "name", "model"):
            if isinstance(value.get(key), str):
                return value[key]
    return ""


def events_from_object(
    obj: Any,
    *,
    source: str,
    project: str,
    seed: str,
    default_model: str = "",
    default_ts: str = "",
) -> list[dict[str, Any]]:
    """Recursively find usage blocks in arbitrary agent transcripts."""
    found: list[dict[str, Any]] = []

    def walk(node: Any, model: str, ts: str) -> None:
        if isinstance(node, dict):
            model = _model_name(node.get("model")) or model
            ts = str(node.get("timestamp") or node.get("created_at") or node.get("created") or ts)
            usage = node.get("usage")
            if isinstance(usage, dict) and any(k in usage for k in TOKEN_KEYS):
                tokens = _tokens(usage)
                if sum(tokens.values()) > 0:
                    raw_model = _model_name(usage.get("model")) or model
                    identity = node.get("id") or node.get("message_id")
                    key = (
                        f"{source}:{identity}"
                        if identity
                        else hashlib.sha256(
                            f"{seed}|{raw_model}|{json.dumps(tokens, sort_keys=True)}".encode()
                        ).hexdigest()
                    )
                    found.append(
                        {
                            "event_key": key,
                            "ts": ts or "1970-01-01T00:00:00Z",
                            "source": source,
                            "project": project,
                            "model": raw_model or "unknown",
                            **tokens,
                            "raw": json.dumps(usage, separators=(",", ":"))[:2000],
                        }
                    )
            for key, value in node.items():
                if key == "usage":
                    continue
                walk(value, model, ts)
        elif isinstance(node, list):
            for item in node:
                walk(item, model, ts)

    walk(obj, default_model, default_ts)
    return found


def _guess_source(path: Path) -> str:
    parts = {p.lower() for p in path.parts}
    if ".claude" in parts:
        return "claude-code"
    if ".opencode" in parts:
        return "opencode"
    if ".codex" in parts:
        return "codex"
    return "generic"


def _price_events(events: list[dict[str, Any]], pricing: dict[str, dict[str, float]]) -> list[dict[str, Any]]:
    for event in events:
        cost, price = cost_for(event["model"], event, pricing)
        event["cost"] = cost
        event["price_matched"] = price.matched
        event["price_estimated"] = int(price.estimated)
    return events


def scan_jsonl(path: Path, *, source: str | None = None, pricing: dict[str, dict[str, float]] | None = None) -> list[dict[str, Any]]:
    pricing = pricing or load_pricing()
    source = source or _guess_source(path)
    project = path.parent.name or "root"
    events: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line_no, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            events.extend(
                events_from_object(obj, source=source, project=project, seed=f"{path}:{line_no}")
            )
    return _price_events(events, pricing)


def scan_csv(path: Path, *, source: str | None = None, pricing: dict[str, dict[str, float]] | None = None) -> list[dict[str, Any]]:
    pricing = pricing or load_pricing()
    source = source or "csv"
    events: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row_no, row in enumerate(csv.DictReader(handle), 1):
            clean = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            usage = {
                "input_tokens": clean.get("input_tokens", "0"),
                "output_tokens": clean.get("output_tokens", "0"),
                "cache_creation_input_tokens": clean.get("cache_write_tokens", "0"),
                "cache_read_input_tokens": clean.get("cache_read_tokens", "0"),
            }
            tokens = _tokens(usage)
            if not sum(tokens.values()):
                continue
            model = clean.get("model", "unknown")
            ts = clean.get("timestamp") or clean.get("date") or "1970-01-01T00:00:00Z"
            events.append(
                {
                    "event_key": f"csv:{path.name}:{row_no}",
                    "ts": ts,
                    "source": source,
                    "project": clean.get("project") or path.parent.name or "root",
                    "model": model,
                    **tokens,
                    "raw": json.dumps(row, separators=(",", ":"))[:2000],
                }
            )
    return _price_events(events, pricing)


def scan_path(
    path: Path | str,
    *,
    source: str | None = None,
    pricing_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    target = Path(path).expanduser()
    pricing = load_pricing(pricing_path)
    files: Iterator[Path]
    if target.is_file():
        files = iter([target])
    elif target.is_dir():
        files = (p for p in target.rglob("*") if p.suffix.lower() in {".jsonl", ".json", ".csv"})
    else:
        return []

    events: list[dict[str, Any]] = []
    for file in files:
        try:
            if file.suffix.lower() == ".csv":
                events.extend(scan_csv(file, source=source, pricing=pricing))
            else:
                events.extend(scan_jsonl(file, source=source, pricing=pricing))
        except OSError:
            continue
    return events
