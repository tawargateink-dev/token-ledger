#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

PY="../.venv/bin/python"
if [ ! -x "$PY" ]; then
  PY=".venv/bin/python"
fi
if [ ! -x "$PY" ]; then
  PY="python3"
fi

"$PY" -m tokentrack init
echo "Dashboard: http://127.0.0.1:${PORT:-7860}"
exec "$PY" -m tokentrack serve --port "${PORT:-7860}"
