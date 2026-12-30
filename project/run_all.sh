#!/usr/bin/env bash
# Rebuild everything from the seed. Takes under a minute.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p reports outputs images
python src/generate_data.py
python src/analyze.py > /dev/null
python src/validate.py
python src/build_dashboard.py
python src/build_report.py
python src/build_notebook.py
