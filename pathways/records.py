"""Records store: the only source of facts (SPEC C1, Section 4)."""
from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "records.jsonl"


@lru_cache(maxsize=None)
def _load(path: str) -> dict[str, dict]:
    records: dict[str, dict] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rec = json.loads(line)
                records[rec["id"]] = rec
    return records


def all_records(path: Path = DATA_PATH) -> dict[str, dict]:
    """All records keyed by ID. Returns a copy so callers can't mutate the store."""
    return {k: dict(v) for k, v in _load(str(path)).items()}


def get(record_id: str, path: Path = DATA_PATH) -> dict:
    """One record by ID. Raises KeyError for unknown IDs: unknown means unknown."""
    return dict(_load(str(path))[record_id])


def format_date(iso: str) -> str:
    """'2026-10-20' -> 'Oct 20, 2026' (no zero padding)."""
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}, {d.year}"


def source_tag(rec: dict) -> str:
    """'[<ID> · checked Oct 20, 2026]', or '[ADV-01]' when last_checked is n/a."""
    if rec.get("last_checked"):
        return f"[{rec['id']} · checked {format_date(rec['last_checked'])}]"
    return f"[{rec['id']}]"


def display_name(rec: dict) -> str:
    """'Cascade Community College, IT Support Certificate'; avoids 'Northline, Northline ...'."""
    provider, name = rec.get("provider"), rec["name"]
    if not provider or provider == "State" or name.startswith(provider):
        return name
    return f"{provider}, {name}"
