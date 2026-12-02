"""Privacy gate: the ONLY place model input is built (SPEC C5, Section 6).

Allowlist, not blocklist. Callers pass record IDs, not record objects; the gate
looks the records up itself, so nothing can be smuggled in inside a "record".
Any other argument (name, answers, eligibility result, free text, advisor note,
session IDs...) is dropped by construction: it is never read.
"""
from __future__ import annotations

from datetime import date

from .records import get

ALLOWED_SCREENS = {"options", "college_details"}
ALLOWED_INTENTS = {"compare", "before_deadline"}


def build_model_input(
    *,
    screen: str,
    record_ids: list[str],
    today: date,
    intent: str | None = None,
    **_dropped: object,  # accepted so callers can't crash the gate; never read
) -> dict:
    if screen not in ALLOWED_SCREENS:
        raise ValueError(f"screen not allowed: {screen!r}")
    if intent is not None and intent not in ALLOWED_INTENTS:
        raise ValueError(f"intent not allowed: {intent!r}")
    records = [get(rid) for rid in record_ids]  # KeyError on unknown IDs
    return {
        "screen": screen,
        "intent": intent,
        "records": records,
        "today": today.isoformat(),
    }
