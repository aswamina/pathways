"""End to end: AC-11, AC-12."""
import json
from datetime import date

import pytest

from support import PLAN_LABEL_TEXT, RAW, banned_in, dates_in, record_dates, run_session, tag_problems

CLOSED = date(2026, 12, 2)


@pytest.fixture
def dani_session(dani, out_dir):
    return run_session(
        dani, CLOSED, answers={}, free_texts=["Is there a seat for me?", "When does it start?"],
        note="Please help me compare options.", out_dir=out_dir,
    )


def _dated(item):
    return dates_in(item.when)


def test_ac11_session_ends_on_saved_plan(dani_session, out_dir):
    path = dani_session.plan_path
    assert path.exists()
    assert (out_dir / "plans") in path.resolve().parents
    json.loads(path.read_text(encoding="utf-8"))


def test_ac11_plan_has_c3_label(dani_session):
    assert dani_session.plan.label == PLAN_LABEL_TEXT
    assert PLAN_LABEL_TEXT in dani_session.plan_path.read_text(encoding="utf-8")


def test_ac11_plan_has_at_least_one_dated_action(dani_session):
    assert any(_dated(i) for i in dani_session.plan.items), [i.when for i in dani_session.plan.items]


def test_ac11_dated_actions_are_not_in_the_past(dani_session):
    for item in dani_session.plan.items:
        for d in _dated(item):
            assert d >= CLOSED, (item.when, item.text)


def test_ac11_dated_actions_use_record_dates(dani_session):
    for item in dani_session.plan.items:
        allowed = set().union(*(record_dates(RAW[s]) for s in item.source_ids))
        assert _dated(item) <= allowed, (item.when, item.source_ids)


def test_ac11_undated_items_use_deadline_label(dani_session, dani):
    for item in dani_session.plan.items:
        if not _dated(item):
            assert item.when == dani["deadline_label"], item.when


def test_ac11_every_item_source_tagged(dani_session):
    for item in dani_session.plan.items:
        assert item.source_ids
        assert all(s in RAW for s in item.source_ids), item.source_ids
        assert tag_problems(item.text) == [], item.text


def test_ac11_saved_plan_contains_every_item(dani_session):
    saved = dani_session.plan_path.read_text(encoding="utf-8")
    data = json.loads(saved)
    for item in dani_session.plan.items:
        assert item.text in json.dumps(data, ensure_ascii=False) or item.text in saved
        for sid in item.source_ids:
            assert sid in saved


def test_ac11_plan_covers_matched_programs_and_profile_aid(dani_session, dani):
    cited = {s for i in dani_session.plan.items for s in i.source_ids}
    for pid in dani_session.pids:
        assert pid in cited, pid
    for aid in dani["aid_ids"]:
        assert aid in cited, aid


def test_ac11_closed_apprenticeship_points_to_advisor_not_application(dani_session):
    items = [i for i in dani_session.plan.items if "PRG-02" in i.source_ids]
    assert items
    text = " ".join(i.text for i in items).lower()
    assert "advisor" in text
    assert "nov 30, 2026" in text


def test_ac11_aid_item_has_no_amount(dani_session):
    for item in dani_session.plan.items:
        if "AID-A" in item.source_ids:
            assert "$" not in item.text


def test_ac11_plan_has_no_banned_phrases(dani_session):
    for item in dani_session.plan.items:
        assert banned_in(item.text) == [] and banned_in(item.when) == []


def test_ac11_requirements_check_asked_nothing_on_dec_2(dani_session):
    assert dani_session.asked["PRG-02"] == []


def test_ac11_save_plan_and_handoff_write_only_to_given_dir(dani_session, out_dir):
    assert (out_dir / "handoffs") in dani_session.handoff_path.resolve().parents
    assert (out_dir / "plans") in dani_session.plan_path.resolve().parents


@pytest.mark.skip(reason="UI pending")
def test_ac11_full_ui_session_ends_on_plan_screen():
    """Placeholder: drive the Streamlit flow screen 1 -> 8 and save the plan."""


@pytest.mark.skip(reason="UI pending")
def test_ac12_run_sh_starts_app_and_test_sh_passes_offline():
    """Placeholder: ./run.sh starts the app; ./test.sh passes on a clean checkout with no network."""
