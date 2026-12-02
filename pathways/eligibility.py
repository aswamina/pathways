"""Deterministic, record-driven eligibility checks (SPEC C4, Section 7).

Works for any program record: the rules come from the record's fields. The model
never sees the questions' answers or the result; results are rendered here with
fixed templates.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .messages import advisor_offer
from .records import format_date, source_tag

MEETS = "meets_listed_requirements"
DOES_NOT_MEET = "does_not_meet_listed_requirements"
CANNOT_CONFIRM = "cannot_confirm"

VALID_ANSWERS = {"yes", "no", "not_sure"}

# Requirement code -> (label for result text, question template). {start} = program start date.
REQUIREMENTS = {
    "hs_diploma_or_ged": ("A high school diploma or GED", "Will you have your high school diploma or GED by {start}?"),
    "layoff_notice": ("A layoff notice", "Do you have a layoff notice?"),
    "fafsa_or_state_aid_application": (
        "A FAFSA or state aid application",
        "Will you file the FAFSA or the state aid application?",
    ),
}


@dataclass
class Question:
    code: str
    text: str


@dataclass
class Result:
    status: str
    # (reason_code, detail, source_id, last_checked); detail is the requirement code or None
    reasons: list[tuple[str, str | None, str, str | None]] = field(default_factory=list)


def application_open(record: dict, today: date) -> bool:
    deadline = record.get("application_deadline")
    return deadline is None or today <= date.fromisoformat(deadline)


def has_checkable_requirements(record: dict) -> bool:
    return bool(record.get("application_deadline") or record.get("min_age") or record.get("requires"))


def _start_text(record: dict) -> str:
    return format_date(record["start_date"]) if record.get("start_date") else "the program start date"


def questions_for(record: dict, today: date) -> list[Question]:
    """Questions to ask, generated from the record. None if the deadline has passed."""
    if not application_open(record, today):
        return []
    qs: list[Question] = []
    if record.get("min_age"):
        ref = format_date(record["age_reference_date"]) if record.get("age_reference_date") else "the program start date"
        qs.append(Question("min_age", f"Will you be {record['min_age']} by {ref}?"))
    for req in record.get("requires", []):
        if req in REQUIREMENTS:
            qs.append(Question(req, REQUIREMENTS[req][1].format(start=_start_text(record))))
    return qs


def check(record: dict, answers: dict, today: date) -> Result:
    src = (record["id"], record.get("last_checked"))

    # Rule 1: deadline first. If closed, stop; no questions are asked.
    if not application_open(record, today):
        return Result(DOES_NOT_MEET, [("deadline_passed", None, *src)])

    # Rule 3: nothing listed is not the same as eligible.
    if not has_checkable_requirements(record):
        return Result(CANNOT_CONFIRM, [("no_requirements_listed", None, *src)])

    reasons = []
    for req in record.get("requires", []):
        if req not in REQUIREMENTS:  # a requirement we can't ask about
            reasons.append(("requirement_unconfirmed", req, *src))

    # Rule 2: each generated question.
    for q in questions_for(record, today):
        value = answers.get(q.code)
        if value not in VALID_ANSWERS:
            raise ValueError(f"answer for {q.code!r} must be one of {sorted(VALID_ANSWERS)}")
        if value == "no":
            reasons.append(("requirement_not_met", q.code, *src))
        elif value == "not_sure":
            reasons.append(("requirement_unconfirmed", q.code, *src))

    if any(r[0] == "requirement_not_met" for r in reasons):
        return Result(DOES_NOT_MEET, reasons)
    if reasons:
        return Result(CANNOT_CONFIRM, reasons)
    return Result(MEETS, [])


def _requirement_sentence(record: dict, code: str) -> str:
    tag = source_tag(record)
    if code == "min_age":
        ref = format_date(record["age_reference_date"]) if record.get("age_reference_date") else "the program start date"
        return f"Applicants must be {record['min_age']} by {ref} {tag}."
    label = REQUIREMENTS.get(code, (code.replace("_", " ").capitalize(),))[0]
    if record.get("requirement_timing_known") is False:
        return f"{label} is required, but the record doesn't say by when {tag}."
    return f"{label} is required {tag}."


def render(result: Result, record: dict) -> list[str]:
    """Deterministic, user-facing lines for a result. Always ends with the advisor offer."""
    tag = source_tag(record)
    lines: list[str] = []
    for code, detail, _, _ in result.reasons:
        if code == "deadline_passed":
            lines.append(
                f"Applications for {record['name']} closed on {format_date(record['application_deadline'])} {tag}. "
                "The records don't list the next intake; an advisor can tell you."
            )
        elif code == "no_requirements_listed":
            lines.append(
                f"The records don't list requirements for {record['name']} {tag}, so I can't confirm "
                "whether it's open to you."
            )
        elif code == "requirement_not_met":
            lines.append(f"{_requirement_sentence(record, detail)} Based on your answer, you wouldn't meet "
                         "that requirement for this start date.")
        elif code == "requirement_unconfirmed":
            lines.append(f"{_requirement_sentence(record, detail)} I can't confirm this one.")
    if result.status == MEETS:
        lines.append(
            f"Based on what you told us, you appear to meet the listed requirements {tag}. "
            "An advisor confirms eligibility and seats."
        )
    lines.append(advisor_offer())
    return lines
