import json
import sys
from datetime import date
from pathlib import Path

import pytest

# Keep test runs from writing __pycache__ into the package.
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for p in (str(ROOT), str(TESTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

CLOSED_DAY = date(2026, 12, 2)   # after PRG-02's Nov 30, 2026 deadline
OPEN_DAY = date(2026, 11, 15)    # before it


@pytest.fixture(autouse=True)
def model_log(tmp_path, monkeypatch):
    """Every test gets its own model log, never the repo's logs/ folder."""
    path = tmp_path / "model_calls.jsonl"
    monkeypatch.setenv("PATHWAYS_LOG_PATH", str(path))
    # A far-off "today" in the env: library code must use the `today`
    # argument it is given, so this should never change a result.
    monkeypatch.setenv("PATHWAYS_TODAY", "2031-01-01")
    return path


@pytest.fixture
def closed_day():
    return CLOSED_DAY


@pytest.fixture
def open_day():
    return OPEN_DAY


@pytest.fixture
def dani_raw():
    return json.loads((ROOT / "data" / "personas" / "dani.json").read_text(encoding="utf-8"))


@pytest.fixture
def dani():
    from pathways import personas

    return personas.load("dani")


@pytest.fixture
def out_dir(tmp_path):
    d = tmp_path / "out"
    d.mkdir()
    return d
