#!/usr/bin/env bash
# Phase 1: one-command setup for every team member (macOS / Linux)
set -e
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python scripts/setup_check.py
.venv/bin/pytest -q
echo "Setup complete. Activate with: source .venv/bin/activate"
