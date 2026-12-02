"""Which programs fit a persona profile (SPEC Section 4a). Rules in code, not model judgment.

Filters only use fields that exist in the records. We never label a program with
attributes the records don't state (e.g. "hands-on").
"""
from __future__ import annotations

from .records import all_records

# Used only to compare against a profile's max_duration_months filter. The records
# keep durations as stated ("3 quarters"); this conversion never reaches the user.
_MONTHS_PER_UNIT = {"weeks": 12 / 52, "quarters": 3, "years": 12}


def _approx_months(rec: dict) -> float | None:
    unit, value = rec.get("duration_unit"), rec.get("duration_value")
    if unit in _MONTHS_PER_UNIT and value is not None:
        return value * _MONTHS_PER_UNIT[unit]
    return None


def _passes_filters(rec: dict, filters: dict) -> bool:
    schedule_any = filters.get("schedule_any")
    if schedule_any and not set(schedule_any) & set(rec.get("schedule") or []):
        return False
    if filters.get("paid_required") and rec.get("paid") is not True:
        return False  # paid=None means unknown, so it doesn't pass a "must be paid" filter
    max_months = filters.get("max_duration_months")
    if max_months is not None:
        months = _approx_months(rec)
        if months is None or months > max_months:
            return False
    return True


def matched_program_ids(profile: dict) -> list[str]:
    """Programs in the profile's categories that pass its filters, in category order then ID."""
    order = profile["consider"]["categories"]
    recs = [
        r for r in all_records().values()
        if r["type"] == "program" and r.get("category") in order and _passes_filters(r, profile.get("filters", {}))
    ]
    recs.sort(key=lambda r: (order.index(r["category"]), r["id"]))
    return [r["id"] for r in recs]
