#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -c 'import markdown_it' 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt
exec .venv/bin/python app.py "$@"
