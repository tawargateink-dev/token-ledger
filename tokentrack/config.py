from __future__ import annotations

import os
from pathlib import Path


def home() -> Path:
    """Where TokenLedger keeps its database and user config."""
    return Path(os.environ.get("TOKENLEDGER_HOME", Path.home() / ".tokenledger")).expanduser()


def db_path() -> Path:
    return home() / "ledger.sqlite3"


def pricing_path() -> Path:
    return home() / "pricing.json"


def default_scan_paths() -> list[Path]:
    paths = [Path.home() / ".claude" / "projects"]
    extra = os.environ.get("TOKENLEDGER_SCAN_PATHS", "")
    for item in extra.split(os.pathsep):
        if item.strip():
            paths.append(Path(item).expanduser())
    return [p for p in paths if p.exists()]
