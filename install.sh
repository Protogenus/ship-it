#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 --version
python3 -m pip install --user -e . || python3 -m pip install --user --break-system-packages -e .
echo "Installed. Run: shipit doctor"
shipit doctor || PYTHONPATH=src python3 -m shipit.cli doctor
