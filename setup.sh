#!/usr/bin/env bash
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then exec .venv/bin/python setup_cli.py; fi
exec python3 setup_cli.py
