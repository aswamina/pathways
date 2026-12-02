"""Free-text routing, local only (SPEC Section 8). Text NEVER reaches the model."""
from __future__ import annotations

import re

from .matcher import matched_program_ids
from .messages import CANT_CONFIRM, advisor_offer
from .records import format_date, get, source_tag

# Order matters: "when will I get accepted?" is an eligibility question, not a dates one.
INTENT_KEYWORDS: list[tuple[str, list[str]]] = [
    ("seats", ["seat", "seats", "spot", "spots", "space", "room"]),
    ("aid_amount", ["how much", "amount", "exact", "money", "cost covered"]),
    ("my_eligibility", ["eligible", "qualify", "get in", "accepted"]),
    ("advisor", ["advisor", "human", "person"]),
    ("dates", ["when", "date", "dates", "deadline", "start"]),
]
DATE_LABELS = {
    "application_deadline": "applications close",
    "priority_deadline": "priority deadline",
    "start_date": "next start",
}


def classify(text: str) -> str:
    t = text.lower()
    for intent, words in INTENT_KEYWORDS:
        for w in words:
            if re.search(r"\b" + re.escape(w) + r"\b", t):
                return intent
    return "unmatched"


def _known_dates(profile: dict) -> list[str]:
    lines = []
    for pid in matched_program_ids(profile):
        r = get(pid)
        for f, label in DATE_LABELS.items():
            if r.get(f):
                lines.append(f"{r['name']}: {label} {format_date(r[f])} {source_tag(r)}")
    return lines


def respond(text: str, profile: dict) -> tuple[str, list[str]]:
    """Returns (intent, user-facing lines). Deterministic; no model involved."""
    intent = classify(text)
    if intent == "dates":
        lines = ["These are the dates the records list:"] + _known_dates(profile)
        lines.append("For any other date, " + CANT_CONFIRM[0].lower() + CANT_CONFIRM[1:])
        return intent, lines + [advisor_offer()]
    if intent == "advisor":
        return intent, [advisor_offer()]
    return intent, [CANT_CONFIRM, advisor_offer()]  # seats, aid_amount, my_eligibility, unmatched
