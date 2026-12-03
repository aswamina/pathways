"""Persona-agnostic core: AC-13, AC-14 (Section 4a)."""
import copy
import re
from datetime import date

import pytest

from support import ROOT, inline_profile

CLOSED = date(2026, 12, 2)

PKG = ROOT / "pathways"
PERSONA_NAME_RE = re.compile(r"(?i)\b(dani|marcus)\b")
RECORD_ID_RE = re.compile(r"\b(?:PRG|AID)-[A-Za-z0-9]+")


# ---------------------------------------------------------------- AC-13
def _package_sources():
    files = sorted(PKG.rglob("*.py"))
    assert files, "no Python modules found under pathways/"
    return files


def test_ac13_no_persona_names_in_core():
    hits = {}
    for f in _package_sources():
        found = sorted({m.group(0) for m in PERSONA_NAME_RE.finditer(f.read_text(encoding="utf-8"))})
        if found:
            hits[str(f.relative_to(ROOT))] = found
    # Only file names and the matched tokens are reported, never source lines.
    assert hits == {}


def test_ac13_no_program_or_aid_ids_in_core():
    hits = {}
    for f in _package_sources():
        found = sorted({m.group(0) for m in RECORD_ID_RE.finditer(f.read_text(encoding="utf-8"))})
        if found:
            hits[str(f.relative_to(ROOT))] = found
    assert hits == {}


def test_ac13_dani_profile_loads_from_file(dani_raw):
    from pathways import personas

    loaded = personas.load("dani")
    expected = dict(dani_raw)
    expected.setdefault("filters", {})
    assert loaded == expected


def test_ac13_dani_profile_holds_no_personal_data(dani_raw):
    assert "age" not in dani_raw
    assert "name" not in dani_raw
    assert "Dani" not in dani_raw["profile_id"]


def test_ac13_dani_matches_expected_programs(dani):
    from pathways import matcher

    assert matcher.matched_program_ids(dani) == ["PRG-02", "PRG-01", "PRG-04"]


def test_ac13_dani_flow_follows_profile_categories(dani):
    """Changing only the profile reorders and changes the matches."""
    from pathways import matcher, personas

    p = copy.deepcopy(dani)
    p["consider"] = {"categories": ["community_college_certificate", "apprenticeship"]}
    assert matcher.matched_program_ids(personas.validate(p)) == ["PRG-01", "PRG-04", "PRG-02"]


def test_ac13_plan_uses_profile_deadline_label(dani):
    from pathways import personas, plan

    p = copy.deepcopy(dani)
    p["deadline_label"] = "By the end of spring term"
    built = plan.build_plan(personas.validate(p), CLOSED, {}, advisor_requested=False)
    whens = {i.when for i in built.items}
    assert "Before winter break" not in whens
    if any(not _looks_dated(w) for w in whens):
        assert "By the end of spring term" in whens


def _looks_dated(when: str) -> bool:
    from support import dates_in

    return bool(dates_in(when))


# ---------------------------------------------------------------- AC-14
@pytest.mark.parametrize("categories,expected", [
    (["workforce_training"], ["PRG-05"]),
    (["university_degree"], ["PRG-03"]),
    (["community_college_certificate"], ["PRG-01", "PRG-04"]),
    (["apprenticeship"], ["PRG-02"]),
    (["workforce_training", "apprenticeship"], ["PRG-05", "PRG-02"]),
])
def test_ac14_inline_profile_changes_matches(categories, expected):
    from pathways import matcher, personas

    assert matcher.matched_program_ids(personas.validate(inline_profile(categories))) == expected


def test_ac14_workforce_profile_plan_cites_its_own_programs():
    from pathways import personas, plan

    profile = personas.validate(inline_profile(["workforce_training"], aid_ids=["AID-B"]))
    built = plan.build_plan(profile, CLOSED, {}, advisor_requested=False)
    cited = {s for i in built.items for s in i.source_ids}
    assert "PRG-05" in cited
    assert not cited & {"PRG-01", "PRG-02", "PRG-04", "AID-A"}
    assert built.label == "This is your plan, not an application, enrollment, or award."


def test_ac14_filter_schedule_any():
    from pathways import matcher, personas

    p = inline_profile(["community_college_certificate"], filters={"schedule_any": ["evening_online_option"]})
    assert matcher.matched_program_ids(personas.validate(p)) == ["PRG-04"]


def test_ac14_filter_paid_required():
    from pathways import matcher, personas

    p = inline_profile(["apprenticeship", "community_college_certificate"], filters={"paid_required": True})
    assert matcher.matched_program_ids(personas.validate(p)) == ["PRG-02"]


def test_ac14_filter_max_duration_months():
    from pathways import matcher, personas

    p = inline_profile(["community_college_certificate"], filters={"max_duration_months": 8})
    assert matcher.matched_program_ids(personas.validate(p)) == ["PRG-04"]


# ------------------------------------------------- Section 4a validation contract
def test_ac14_validate_fills_missing_filters():
    from pathways import personas

    p = inline_profile(["workforce_training"])
    p.pop("filters", None)
    assert personas.validate(p)["filters"] == {}


@pytest.mark.parametrize("field", ["profile_id", "display_label", "goal_text", "deadline_label", "consider", "intents"])
def test_ac14_validate_rejects_missing_field(field):
    from pathways import personas

    p = inline_profile(["workforce_training"])
    p.pop(field)
    with pytest.raises(ValueError):
        personas.validate(p)


@pytest.mark.parametrize("code", ["my_eligibility", "seats", "free_text", "name"])
def test_ac14_validate_rejects_intent_outside_allowlist(code):
    from pathways import personas

    p = inline_profile(["workforce_training"], intents=[{"code": code, "label": "x"}])
    with pytest.raises(ValueError):
        personas.validate(p)


def test_ac14_validate_rejects_unknown_aid_id():
    from pathways import personas

    with pytest.raises(KeyError):
        personas.validate(inline_profile(["workforce_training"], aid_ids=["AID-Z"]))
