#!/usr/bin/env bash
# One command to run Pathways: ./run.sh
# Optional: PATHWAYS_TODAY=2026-11-15 ./run.sh   (pin "today" for demos)
source "$(dirname "$0")/_venv.sh"
exec .venv/bin/streamlit run app.py "$@"
