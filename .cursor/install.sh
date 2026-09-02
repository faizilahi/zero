#!/usr/bin/env bash
# Idempotent Cloud Agent install for the zero dbt project + web gallery.
# Safe to run repeatedly: it refreshes the venv, dbt deps, and the dbt profile.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# 1. Python virtualenv with dbt (Ubuntu's system Python is externally managed).
# ensurepip/venv needs the python3-venv package, which is not in the base image.
if ! python3 -c "import ensurepip" >/dev/null 2>&1; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq "python3-venv" || sudo apt-get install -y -qq "python$(python3 -c 'import sys;print(f"{sys.version_info.major}.{sys.version_info.minor}")')-venv"
fi
if [ ! -x "dbt_venv/bin/python" ]; then
  python3 -m venv dbt_venv
fi
dbt_venv/bin/python -m pip install --upgrade pip
dbt_venv/bin/python -m pip install -r requirements.txt

# 2. dbt connection profile (DuckDB, fully local).
mkdir -p "$HOME/.dbt"
cp .cursor/profiles.yml "$HOME/.dbt/profiles.yml"

# 3. Resolve dbt packages if any are declared.
if [ -f packages.yml ] || [ -f dependencies.yml ]; then
  dbt_venv/bin/dbt deps
fi

echo "Install complete. Activate dbt with: source dbt_venv/bin/activate"
