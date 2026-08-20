#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env — edit it before enabling notifications."
fi
python -m app.main init
python -m app.main parse-resume
echo "Setup complete. Next: python -m app.main search --dry-run"
