#!/usr/bin/env bash
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8
uv run python main.py "$@"
