#!/usr/bin/env bash
# One command to run the acceptance tests: ./test.sh
# Prints a pass/fail line per acceptance criterion and writes model-calls.log:
# the exact payload sent to the model and what came back, for every call in this run.
source "$(dirname "$0")/_venv.sh"
cat > model-calls.log <<'HDR'
# model-calls.log: every model call made during ./test.sh
# Model: mock-v1 (deterministic, offline, clearly labeled; no API key or paid service).
# Each block shows the exact payload sent to the model (built only by privacy.build_model_input)
# and exactly what came back. Calls marked guard=FAIL are deliberate: the output-guard tests
# inject bad model output (invented programs, wrong dates/amounts, "you're eligible") to prove
# it is blocked; for those, the block also shows the fallback text the user saw instead.

HDR
export PATHWAYS_RUN_LOG="$PWD/model-calls.log"
exec .venv/bin/python -m pytest -q -p pytest_ac_report "$@"
