"""Plan builder and saving (SPEC Section 5, screen 8; C3). Persona-agnostic.

The plan, plan files and hand-off packets hold no name or answers. The advisor
note goes only into the hand-off packet, never into a model call.
"""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

from .eligibility import DOES_NOT_MEET, Result, application_open
from .matcher import matched_program_ids
from .messages import PLAN_LABEL
from .records import display_name, format_date, get, source_tag

ROOT = Path(__file__).resolve().parent.parent
ADVISOR_ID = "ADV-01"


@dataclass
class PlanItem:
    when: str              # a record date like "Jan 6, 2027", or the profile's deadline_label
    text: str              # includes source tags
    source_ids: list[str]


@dataclass
class Plan:
    label: str
    items: list[PlanItem] = field(default_factory=list)


def _facts(rec: dict) -> str:
    """Record facts without the start date (shown separately), verbatim from the source."""
    return re.sub(r";\s*next start [^;]+$", "", rec["source_text"])


def build_plan(profile: dict, today: date, results: dict[str, Result], advisor_requested: bool) -> Plan:
    plan = Plan(label=PLAN_LABEL)
    soon = profile["deadline_label"]
    programs = [get(pid) for pid in matched_program_ids(profile)]

    # Programs with an application deadline get their own item.
    undated_by_start: dict[str | None, list[dict]] = {}
    for rec in programs:
        tag = source_tag(rec)
        if rec.get("application_deadline"):
            closes = format_date(rec["application_deadline"])
            if not application_open(rec, today):
                plan.items.append(PlanItem(soon, f"Ask an advisor about the next {rec['name']} intake. "
                                                 f"Applications closed {closes} {tag}.", [rec["id"]]))
            else:
                res = results.get(rec["id"])
                follow = ("Based on your answers you may not meet a listed requirement; ask an advisor about your options."
                          if res and res.status == DOES_NOT_MEET else
                          "Ask an advisor to confirm your eligibility before you apply.")
                plan.items.append(PlanItem(closes, f"{rec['name']} applications close {closes} {tag}. {follow}",
                                           [rec["id"]]))
        else:
            undated_by_start.setdefault(rec.get("start_date"), []).append(rec)

    # Other programs, grouped by their next start date.
    for start, group in undated_by_start.items():
        listed = "; ".join(f"{display_name(r)} ({_facts(r)}) {source_tag(r)}" for r in group)
        verb = "Compare" if len(group) > 1 else "Look into"
        if start:
            when = format_date(start)
            text = f"{verb}: {listed}. Next start: {when}. Ask an advisor whether seats are open."
        else:
            when = soon
            text = f"{verb}: {listed}. Ask an advisor about start dates and seats."
        plan.items.append(PlanItem(when, text, [r["id"] for r in group]))

    # Aid named by the profile, plus aid a matched program's record links to.
    for aid_id in profile["aid_ids"]:
        aid = get(aid_id)
        plan.items.append(PlanItem(soon, f"Ask an advisor whether the {aid['name']} could apply to you: "
                                         f"{aid['source_text']} {source_tag(aid)}.", [aid_id]))
    for rec in programs:
        for aid_id in rec.get("aid_ids", []):
            if aid_id in profile["aid_ids"]:
                continue
            aid = get(aid_id)
            plan.items.append(PlanItem(soon, f"{rec['name']} is listed as eligible for {aid['name']}: "
                                             f"{aid['source_text']} {source_tag(aid)}. Ask an advisor to confirm.",
                                       [rec["id"], aid_id]))

    adv = get(ADVISOR_ID)
    if advisor_requested:
        plan.items.append(PlanItem(adv["response_time_text"].capitalize(),
                                   f"Advisor request submitted; response {adv['response_time_text']} {source_tag(adv)}.",
                                   [ADVISOR_ID]))
    else:
        plan.items.append(PlanItem("Anytime", "Request an advisor to confirm eligibility, seats, and award amounts "
                                              f"{source_tag(adv)}.", [ADVISOR_ID]))
    return plan


def save_plan(plan: Plan, directory: Path = ROOT / "plans") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"plan-{uuid.uuid4().hex[:8]}.json"
    path.write_text(json.dumps(asdict(plan), indent=2), encoding="utf-8")
    return path


def save_handoff(program_ids: list[str], open_questions: list[str], note: str,
                 directory: Path = ROOT / "handoffs") -> Path:
    """Hand-off packet for ADV-01. The note is stored here only; it never reaches the model."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"handoff-{uuid.uuid4().hex[:8]}.json"
    path.write_text(json.dumps({
        "advisor": ADVISOR_ID,
        "program_ids": program_ids,
        "open_questions": open_questions,
        "note_for_advisor": note,
    }, indent=2), encoding="utf-8")
    return path
