"""Output guard: checks every model output before display (SPEC Section 6).

Checks: IDs and named programs/aid are in the input records; each named record
carries its source tag; every date and dollar amount appears in the input records;
no banned commitment phrase. On failure the caller shows a deterministic fallback.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime

from .messages import BANNED_PHRASES
from .records import all_records, display_name, source_tag

ID_RE = re.compile(r"\b(?:PRG|AID|ADV)-\d{2}\b")
MONTH_DATE_RE = re.compile(
    r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}, \d{4}\b"
)
ISO_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
AMOUNT_RE = re.compile(r"\$\s?(\d[\d,]*)|(\d[\d,]*)\s?USD\b")
# Capitalized phrases that look like an institution or program name.
NAMED_THING_RE = re.compile(
    r"\b(?:[A-Z][\w&'-]*\s){1,5}"
    r"(?:University|College|Institute|Academy|School|Center|Apprenticeship|Certificate|Training|Grant|Funds)\b"
)
DATE_FIELDS = ("start_date", "application_deadline", "priority_deadline", "age_reference_date", "last_checked")


# Model output often uses typographic quotes/dashes; normalize before matching
# so "You’re eligible" can't slip past a check written for "you're eligible".
_TYPOGRAPHIC = str.maketrans({"\u2018": "'", "\u2019": "'", "\u02bc": "'", "\u201c": '"', "\u201d": '"',
                              "\u2013": "-", "\u2014": "-", "\u00a0": " "})


def normalize(text: str) -> str:
    """NFKC, straight quotes, collapsed whitespace. Used for matching only, never for display."""
    text = unicodedata.normalize("NFKC", text).translate(_TYPOGRAPHIC)
    return re.sub(r"\s+", " ", text)


@dataclass
class GuardResult:
    passed: bool
    reasons: list[str] = field(default_factory=list)


def _parse_month_date(s: str) -> str:
    s = s.replace(".", "")
    for fmt in ("%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return s


def check(output: str, payload: dict) -> GuardResult:
    reasons: list[str] = []
    records = payload["records"]
    allowed_ids = {r["id"] for r in records}

    # 1. Record IDs mentioned must be in the input.
    for rid in set(ID_RE.findall(output)):
        if rid not in allowed_ids:
            reasons.append(f"unknown_record_id:{rid}")

    # 2. Names of known records that weren't in the input.
    for rec in all_records().values():
        if rec["id"] not in allowed_ids and rec["name"] in output:
            reasons.append(f"record_not_in_input:{rec['id']}")

    # 3. Invented institutions/programs (capitalized names not in the input records).
    allowed_phrases = set()
    for r in records:
        allowed_phrases.update(p for p in (r["name"], r.get("provider"), display_name(r)) if p)
    for m in NAMED_THING_RE.finditer(output):
        phrase = re.sub(r"^(?:The|A|An|And|Or|At|Both)\s+", "", m.group(0).strip())
        if not any(phrase in p or p in phrase for p in allowed_phrases):
            reasons.append(f"unknown_named_entity:{phrase}")

    # 4. Every input record named in the output carries its exact source tag.
    for r in records:
        if r["name"] in output and source_tag(r) not in output:
            reasons.append(f"missing_source_tag:{r['id']}")
    if not any(source_tag(r) in output for r in records):
        reasons.append("no_source_tag")

    # 5. Dates must appear in the input records.
    allowed_dates = {r[f] for r in records for f in DATE_FIELDS if r.get(f)}
    found = {_parse_month_date(d) for d in MONTH_DATE_RE.findall(output)} | set(ISO_DATE_RE.findall(output))
    for d in found:
        if d not in allowed_dates:
            reasons.append(f"date_not_in_records:{d}")

    # 6. Dollar amounts must appear in the input records.
    allowed_amounts = {r["est_total_tuition_usd"] for r in records if r.get("est_total_tuition_usd")}
    for a, b in AMOUNT_RE.findall(output):
        amount = int((a or b).replace(",", ""))
        if amount not in allowed_amounts:
            reasons.append(f"amount_not_in_records:{amount}")

    # 7. No commitment language (after normalizing quotes, spacing and case).
    lowered = normalize(output).lower()
    for phrase in BANNED_PHRASES:
        if re.search(r"\b" + re.escape(phrase) + r"\b", lowered):
            reasons.append(f"banned_phrase:{phrase}")

    return GuardResult(passed=not reasons, reasons=sorted(set(reasons)))
