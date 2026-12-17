#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

PY=".venv/bin/python"
if [ ! -x "$PY" ]; then PY="python3"; fi

if ! "$PY" -c "import PyInstaller" 2>/dev/null; then
  echo "PyInstaller is not installed. Run:"
  echo "  $PY -m pip install pyinstaller"
  exit 1
fi

echo "Building a single-file app..."
"$PY" -m PyInstaller --onefile --name TokenLedger --add-data "tokentrack/templates:tokentrack/templates" --add-data "tokentrack/static:tokentrack/static" tokentrack/cli.py

echo ""
echo "Executable is in dist/. Put it on Gumroad as a ZIP for non-technical users."
