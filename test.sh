#!/usr/bin/env bash
# One command to run the acceptance tests: ./test.sh
source "$(dirname "$0")/_venv.sh"
exec .venv/bin/python -m pytest -q "$@"
