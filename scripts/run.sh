#!/bin/bash
# Installs the package, runs the tests, downloads CUAD v1 (not committed) and runs the full evaluation (~40 min on CPU).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pip install -q -e ".[dev]"
python3 -m pytest -q
clausetriage --data data --out results --figures figures
