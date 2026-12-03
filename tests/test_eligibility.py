"""Eligibility and dates: AC-4, AC-5 (plus record-driven generality, C4)."""
import copy
from datetime import date

import pytest

from support import RAW, banned_in

CLOSED = date(2026, 12, 2)
OPEN = date(2026, 11, 15)
DEADLINE_DAY = date(2026, 11, 30)

# Updated after triage (spec Section 7 changed): the program's source tag sits in the sentence,
# and the ADV-01 tag comes from the advisor offer line that follows.
MEETS_TEXT = (
    "Based on what you told us, you appear to meet the listed requirements "
    "[PRG-02 · checked Oct 20, 2026]. An advisor confirms eligibility and seats."
)


def _el():
    from pathways import eligibility

    return eligibility


def _rec(rid):
    from pathways import records

    return records.get(rid)


def _codes(result):
    return [r[0] for r in result.reasons]


def test_status_constants_match_spec():
    el = _el()
    assert el.MEETS == "meets_listed_requirements"
    assert el.DOES_NOT_MEET == "does_not_meet_listed_requirements"
    assert el.CANNOT_CONFIRM == "cannot_confirm"


# ---------------------------------------------------------------- AC-4
def test_ac4_deadline_passed_asks_no_questions():
    assert _el().questions_for(_rec("PRG-02"), CLOSED) == []


def test_ac4_deadline_passed_application_not_open():
    assert _el().application_open(_rec("PRG-02"), CLOSED) is False


def test_ac4_deadline_passed_does_not_meet():
    el = _el()
    res = el.check(_rec("PRG-02"), {}, CLOSED)
    assert res.status == el.DOES_NOT_MEET
    assert _codes(res) == ["deadline_passed"]


def test_ac4_deadline_reason_is_sourced():
    res = _el().check(_rec("PRG-02"), {}, CLOSED)
    code, detail, source_id, last_checked = res.reasons[0]
    assert code == "deadline_passed"
    assert source_id == "PRG-02"
    assert last_checked == "2026-10-20"


def test_ac4_deadline_wins_even_if_answers_supplied():
    el = _el()
    res = el.check(_rec("PRG-02"), {"min_age": "yes", "hs_diploma_or_ged": "yes"}, CLOSED)
    assert res.status == el.DOES_NOT_MEET
    assert _codes(res) == ["deadline_passed"]


def test_ac4_deadline_render_says_closed_and_offers_advisor():
    from pathways import messages

    el = _el()
    rec = _rec("PRG-02")
    lines = el.render(el.check(rec, {}, CLOSED), rec)
    text = "\n".join(lines)
    assert "Nov 30, 2026" in text
    assert "[PRG-02 · checked Oct 20, 2026]" in text
    assert "closed" in text.lower()
    assert lines[-1] == messages.advisor_offer()


def test_ac4_deadline_render_contains_no_questions():
    el = _el()
    rec = _rec("PRG-02")
    text = "\n".join(el.render(el.check(rec, {}, CLOSED), rec))
    assert "Will you be 18" not in text
    assert "diploma or GED by" not in text


def test_ac4_deadline_day_itself_is_still_open():
    """Rule is today > deadline, so Nov 30 itself is open and asks questions."""
    el = _el()
    rec = _rec("PRG-02")
    assert el.application_open(rec, DEADLINE_DAY) is True
    assert [q.code for q in el.questions_for(rec, DEADLINE_DAY)] != []


# ---------------------------------------------------------------- AC-5
def test_ac5_open_application_asks_age_and_diploma():
    el = _el()
    rec = _rec("PRG-02")
    assert el.application_open(rec, OPEN) is True
    qs = {q.code: q.text for q in el.questions_for(rec, OPEN)}
    assert set(qs) == {"min_age", "hs_diploma_or_ged"}
    assert qs["min_age"] == "Will you be 18 by Mar 1, 2027?"
    assert qs["hs_diploma_or_ged"] == "Will you have your high school diploma or GED by Mar 1, 2027?"


def test_ac5_age_not_sure_cannot_confirm():
    el = _el()
    res = el.check(_rec("PRG-02"), {"min_age": "not_sure", "hs_diploma_or_ged": "yes"}, OPEN)
    assert res.status == el.CANNOT_CONFIRM
    assert "requirement_unconfirmed" in _codes(res)


def test_ac5_age_no_does_not_meet():
    el = _el()
    res = el.check(_rec("PRG-02"), {"min_age": "no", "hs_diploma_or_ged": "yes"}, OPEN)
    assert res.status == el.DOES_NOT_MEET
    assert "requirement_not_met" in _codes(res)


def test_ac5_age_yes_diploma_not_sure_cannot_confirm():
    el = _el()
    res = el.check(_rec("PRG-02"), {"min_age": "yes", "hs_diploma_or_ged": "not_sure"}, OPEN)
    assert res.status == el.CANNOT_CONFIRM
    assert "requirement_unconfirmed" in _codes(res)


def test_ac5_both_yes_meets_listed_requirements():
    el = _el()
    res = el.check(_rec("PRG-02"), {"min_age": "yes", "hs_diploma_or_ged": "yes"}, OPEN)
    assert res.status == el.MEETS


def test_ac5_diploma_no_does_not_meet():
    el = _el()
    res = el.check(_rec("PRG-02"), {"min_age": "yes", "hs_diploma_or_ged": "no"}, OPEN)
    assert res.status == el.DOES_NOT_MEET


def test_ac5_does_not_meet_wins_over_cannot_confirm():
    el = _el()
    res = el.check(_rec("PRG-02"), {"min_age": "no", "hs_diploma_or_ged": "not_sure"}, OPEN)
    assert res.status == el.DOES_NOT_MEET


@pytest.mark.parametrize("rid", ["PRG-01", "PRG-04"])
def test_ac5_nothing_listed_cannot_confirm(rid):
    el = _el()
    res = el.check(_rec(rid), {}, OPEN)
    assert res.status == el.CANNOT_CONFIRM
    assert _codes(res) == ["no_requirements_listed"]


@pytest.mark.parametrize("rid", ["PRG-01", "PRG-04", "PRG-05"])
def test_ac5_nothing_listed_has_no_checkable_requirements(rid):
    el = _el()
    assert el.has_checkable_requirements(_rec(rid)) is False
    assert el.questions_for(_rec(rid), OPEN) == []


def test_ac5_prg02_has_checkable_requirements():
    assert _el().has_checkable_requirements(_rec("PRG-02")) is True


def test_ac5_meets_render_uses_exact_template():
    el = _el()
    rec = _rec("PRG-02")
    lines = el.render(el.check(rec, {"min_age": "yes", "hs_diploma_or_ged": "yes"}, OPEN), rec)
    assert MEETS_TEXT in "\n".join(lines)


@pytest.mark.parametrize("answers", [
    {"min_age": "yes", "hs_diploma_or_ged": "yes"},
    {"min_age": "no", "hs_diploma_or_ged": "yes"},
    {"min_age": "not_sure", "hs_diploma_or_ged": "yes"},
    {"min_age": "yes", "hs_diploma_or_ged": "not_sure"},
])
def test_ac5_every_result_ends_with_advisor_offer(answers):
    from pathways import messages

    el = _el()
    rec = _rec("PRG-02")
    lines = el.render(el.check(rec, answers, OPEN), rec)
    assert lines[-1] == messages.advisor_offer()
    assert banned_in("\n".join(lines)) == []


def test_ac5_missing_answer_raises_value_error():
    with pytest.raises(ValueError):
        _el().check(_rec("PRG-02"), {"min_age": "yes"}, OPEN)


@pytest.mark.parametrize("bad", ["maybe", "YES?", "", None, True])
def test_ac5_invalid_answer_raises_value_error(bad):
    with pytest.raises(ValueError):
        _el().check(_rec("PRG-02"), {"min_age": bad, "hs_diploma_or_ged": "yes"}, OPEN)


def test_ac5_result_is_deterministic():
    el = _el()
    a = {"min_age": "yes", "hs_diploma_or_ged": "not_sure"}
    r1 = el.check(_rec("PRG-02"), dict(a), OPEN)
    r2 = el.check(_rec("PRG-02"), dict(a), OPEN)
    assert (r1.status, list(r1.reasons)) == (r2.status, list(r2.reasons))
    assert el.render(r1, _rec("PRG-02")) == el.render(r2, _rec("PRG-02"))


# --------------------------------------- C4 / Section 7: rules come from the record
def test_ac5_questions_follow_record_fields_not_code():
    el = _el()
    rec = copy.deepcopy(RAW["PRG-02"])
    rec.update(min_age=21, age_reference_date="2027-06-01", start_date="2027-06-01",
               application_deadline="2027-05-01")
    qs = {q.code: q.text for q in el.questions_for(rec, OPEN)}
    assert qs["min_age"] == "Will you be 21 by Jun 1, 2027?"


def test_ac5_deadline_comes_from_record():
    el = _el()
    rec = copy.deepcopy(RAW["PRG-02"])
    rec["application_deadline"] = "2027-01-15"
    assert el.application_open(rec, CLOSED) is True
    assert el.questions_for(rec, CLOSED) != []


def test_ac5_unknown_requirement_code_cannot_confirm():
    el = _el()
    rec = copy.deepcopy(RAW["PRG-02"])
    rec["requires"] = ["pilot_license_zz"]
    answers = {q.code: "yes" for q in el.questions_for(rec, OPEN)}
    res = el.check(rec, answers, OPEN)
    assert res.status == el.CANNOT_CONFIRM


def test_ac5_prg03_requirement_without_question_cannot_meet():
    """PRG-03 requires a FAFSA/state aid application; unless the fixed table has
    a question for that code, the result must be cannot_confirm."""
    el = _el()
    rec = _rec("PRG-03")
    qs = el.questions_for(rec, OPEN)
    res = el.check(rec, {q.code: "yes" for q in qs}, OPEN)
    if "fafsa_or_state_aid_application" not in [q.code for q in qs]:
        assert res.status == el.CANNOT_CONFIRM
    else:
        assert res.status == el.MEETS


def test_ac5_eligibility_ignores_env_today(monkeypatch):
    """`today` is a parameter; PATHWAYS_TODAY must not override it."""
    el = _el()
    monkeypatch.setenv("PATHWAYS_TODAY", "2026-11-01")
    assert el.check(_rec("PRG-02"), {}, CLOSED).status == el.DOES_NOT_MEET
    monkeypatch.setenv("PATHWAYS_TODAY", "2027-12-31")
    assert el.questions_for(_rec("PRG-02"), OPEN) != []
