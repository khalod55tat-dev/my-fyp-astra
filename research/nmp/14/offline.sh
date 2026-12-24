#!/bin/bash
set -euo pipefail
python -B check.py >summary.txt
python -B service.py >>summary.txt
python -B retire.py
python -B paper.py >page_ends.txt
python -B validate.py >verified.txt
sha256sum -c SHA256SUMS
