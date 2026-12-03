"""Shared helpers for the Pathways acceptance suite.

Written against SPEC.md Section 8a only. Nothing here inspects the
implementation; every check works on public return values or on files the
public functions write.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
RECORDS_FILE = ROOT / "data" / "records.jsonl"
DANI_FILE = ROOT / "data" / "personas" / "dani.json"

# C3, copied independently from the spec (not from pathways.messages).
C3_PHRASES = [
    "you qualify",
    "you're eligible",
    "enrolled",
    "accepted",
    "approved",
    "awarded",
    "guaranteed",
]
PLAN_LABEL_TEXT = "This is your plan, not an application, enrollment, or award."
DEMO_BADGE_TEXT = "Demo mode: simulated AI responses."
ALLOWED_PAYLOAD_KEYS = {"screen", "intent", "records", "today"}
C6_FIELDS = {"timestamp", "call_id", "model", "input", "output", "guard_passed", "guard_reasons"}

_MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_MON_LOOKUP = {m.lower(): i + 1 for i, m in enumerate(_MON)}
_MON_LOOKUP["sept"] = 9

DATE_RE = re.compile(
    r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2}),? (\d{4})\b"
)
ISO_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
MONEY_RE = re.compile(r"\$\s?(\d[\d,]*)(?:\.\d{2})?")
USD_RE = re.compile(r"(\d[\d,]*)\s?USD\b")
FULL_TAG_RE = re.compile(r"\[((?:PRG|AID)-[A-Z0-9]+) · checked ([A-Z][a-z]{2} \d{1,2}, \d{4})\]")
ADV_TAG = "[ADV-01]"
BRACKET_RE = re.compile(r"\[([^\[\]]*)\]")
ID_RE = re.compile(r"\b(?:PRG|AID|ADV)-[A-Z0-9]+\b")


def load_raw_records() -> dict[str, dict]:
    out = {}
    for line in RECORDS_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            out[rec["id"]] = rec
    return out


RAW = load_raw_records()


def fmt(iso: str) -> str:
    """Independent formatter: '2026-10-20' -> 'Oct 20, 2026'."""
    d = date.fromisoformat(iso)
    return f"{_MON[d.month - 1]} {d.day}, {d.year}"


def dates_in(text: str) -> set[date]:
    found = set()
    for mon, day, year in DATE_RE.findall(text):
        found.add(date(int(year), _MON_LOOKUP[mon.lower()], int(day)))
    for y, m, d in ISO_RE.findall(text):
        found.add(date(int(y), int(m), int(d)))
    return found


def amounts_in(text: str) -> set[int]:
    vals = set()
    for raw in MONEY_RE.findall(text) + USD_RE.findall(text):
        vals.add(int(raw.replace(",", "")))
    return vals


def _walk(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from _walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from _walk(v)
    else:
        yield value


def record_dates(rec: dict, include_last_checked: bool = True) -> set[date]:
    out = set()
    for k, v in rec.items():
        if k == "last_checked" and not include_last_checked:
            continue
        for leaf in _walk(v):
            if isinstance(leaf, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", leaf):
                out.add(date.fromisoformat(leaf))
    return out


def record_amounts(rec: dict) -> set[int]:
    out = set()
    for k, v in rec.items():
        if "usd" in k.lower() and isinstance(v, (int, float)) and not isinstance(v, bool):
            out.add(int(v))
    return out


def norm(s: str) -> str:
    return s.lower().replace("’", "'").replace("‘", "'")


def banned_in(text: str, phrases=C3_PHRASES) -> list[str]:
    t = norm(text)
    return [p for p in phrases if norm(p) in t]


def read_log(path: Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def tag_problems(text: str) -> list[str]:
    """Every bracket that mentions a record ID must be a valid tag.

    Accepts the full form '[PRG-02 · checked Oct 20, 2026]' (date must match
    the record's last_checked), '[ADV-01]', or a plain ID list such as
    '[PRG-04, PRG-01]' (every ID must exist).
    """
    problems = []
    for inner in BRACKET_RE.findall(text):
        ids = ID_RE.findall(inner)
        if not ids:
            continue
        full = FULL_TAG_RE.fullmatch(f"[{inner}]")
        if full:
            rid, shown = full.groups()
            if rid not in RAW:
                problems.append(f"unknown id in tag: {rid}")
            elif RAW[rid]["last_checked"] is None or fmt(RAW[rid]["last_checked"]) != shown:
                problems.append(f"wrong checked date for {rid}: {shown}")
            continue
        for rid in ids:
            if rid not in RAW:
                problems.append(f"unknown id in tag: {rid}")
            elif rid != "ADV-01" and "checked" in inner:
                problems.append(f"malformed tag: [{inner}]")
    return problems


def has_full_tag(text: str) -> bool:
    return bool(FULL_TAG_RE.search(text)) or ADV_TAG in text


def ungrounded_facts(text: str, recs: list[dict]) -> list[str]:
    """Dates and dollar amounts in text that do not come from recs."""
    allowed_dates = set().union(*(record_dates(r) for r in recs)) if recs else set()
    allowed_amounts = set().union(*(record_amounts(r) for r in recs)) if recs else set()
    bad = [f"date {d.isoformat()}" for d in sorted(dates_in(text) - allowed_dates)]
    bad += [f"amount {a}" for a in sorted(amounts_in(text) - allowed_amounts)]
    return bad


def inline_profile(categories, **overrides) -> dict:
    p = {
        "profile_id": "test-inline-profile",
        "display_label": "Test persona",
        "goal_text": "Test goal.",
        "deadline_label": "Within 30 days",
        "consider": {"categories": list(categories)},
        "aid_ids": [],
        "intents": [{"code": "compare", "label": "Compare options"}],
    }
    p.update(overrides)
    return p


def run_session(profile, today, answers, free_texts, note, out_dir, leak_kwargs=None):
    """Script the whole flow (screens 2-8) through the public interfaces."""
    from pathways import eligibility, matcher, model, privacy, records, router
    from pathways import plan as planmod

    leak_kwargs = dict(leak_kwargs or {})
    out_dir = Path(out_dir)
    (out_dir / "plans").mkdir(parents=True, exist_ok=True)
    (out_dir / "handoffs").mkdir(parents=True, exist_ok=True)

    pids = matcher.matched_program_ids(profile)
    codes = [i["code"] for i in profile["intents"]]
    model_results = []

    # Screen 3: options summary, once per intent.
    for code in codes:
        payload = privacy.build_model_input(
            screen="options", record_ids=pids, today=today, intent=code, **leak_kwargs
        )
        model_results.append(model.call_model(payload))

    # Screen 4: requirements check.
    results, rendered, asked = {}, {}, {}
    for pid in pids:
        rec = records.get(pid)
        qs = eligibility.questions_for(rec, today)
        asked[pid] = qs
        ans = {q.code: answers.get(q.code, "not_sure") for q in qs}
        res = eligibility.check(rec, ans, today)
        results[pid] = res
        rendered[pid] = eligibility.render(res, rec)

    # Screen 5: details for the other programs plus aid.
    detail_ids = [p for p in pids if not eligibility.has_checkable_requirements(records.get(p))]
    detail_ids += list(profile.get("aid_ids", []))
    if detail_ids:
        payload = privacy.build_model_input(
            screen="program_details",
            record_ids=detail_ids,
            today=today,
            intent=codes[0] if codes else None,
            **leak_kwargs,
        )
        model_results.append(model.call_model(payload))

    # Screen 6: free text, local routing only.
    routed = [(t, *router.respond(t, profile)) for t in free_texts]

    # Screen 7: hand-off.
    handoff_path = planmod.save_handoff(
        pids, [intent for _, intent, _ in routed], note, out_dir / "handoffs"
    )

    # Screen 8: plan.
    the_plan = planmod.build_plan(profile, today, results, advisor_requested=True)
    plan_path = planmod.save_plan(the_plan, out_dir / "plans")

    return SimpleNamespace(
        pids=pids,
        model_results=model_results,
        results=results,
        rendered=rendered,
        asked=asked,
        routed=routed,
        handoff_path=Path(handoff_path),
        plan=the_plan,
        plan_path=Path(plan_path),
    )
