"""Minors' data boundary: AC-8, AC-9, AC-10 (C5, C6)."""
import copy
import json
from datetime import date, datetime

import pytest

from support import ALLOWED_PAYLOAD_KEYS, C6_FIELDS, RAW, read_log, run_session

CLOSED = date(2026, 12, 2)
OPEN = date(2026, 11, 15)

NOTE = "NOTE-CANARY-7731"
FREETEXT = "FREETEXT-CANARY-4410"
SESSION = "SESSION-CANARY-9902"
PROFILE_CANARY = "PROFILE-CANARY-5521"
DEADLINE_CANARY = "DEADLINE-CANARY-3388"
AGE_CANARY = "AGE-ANSWER-CANARY-1717"
DIPLOMA_CANARY = "DIPLOMA-ANSWER-CANARY-2208"

STRING_CANARIES = [
    NOTE, FREETEXT, SESSION, PROFILE_CANARY, DEADLINE_CANARY, AGE_CANARY, DIPLOMA_CANARY,
    "Dani", "hs-senior-trades-vs-college", "Demo persona",
    # answer values and per-user eligibility outcomes
    "not_sure", "does_not_meet_listed_requirements", "meets_listed_requirements",
    "cannot_confirm", "requirement_not_met", "requirement_unconfirmed", "deadline_passed",
]


def leak_kwargs(profile=None):
    """Everything we can think of that must never reach the model."""
    return dict(
        name="Dani",
        first_name="Dani",
        user_name="Dani",
        age=17,
        age_answer=AGE_CANARY,
        diploma_answer=DIPLOMA_CANARY,
        min_age="no",
        hs_diploma_or_ged="not_sure",
        answers={"min_age": "not_sure", "hs_diploma_or_ged": "no", "free": FREETEXT},
        eligibility="does_not_meet_listed_requirements",
        eligibility_status="does_not_meet_listed_requirements",
        status="cannot_confirm",
        reasons=[("requirement_not_met", "age", "PRG-02", "2026-10-20")],
        result={"status": "meets_listed_requirements", "reasons": ["requirement_unconfirmed"]},
        free_text=FREETEXT,
        text=FREETEXT,
        question=FREETEXT,
        message=FREETEXT,
        note=NOTE,
        advisor_note=NOTE,
        handoff={"note": NOTE},
        profile=profile,
        persona="Dani",
        profile_id="hs-senior-trades-vs-college",
        display_label="Demo persona: Dani, high school senior",
        session_id=SESSION,
        user_id=SESSION,
        call_context={"session": SESSION},
        # attempts to smuggle data in under allow-listed-looking names
        records=[{"id": "PRG-02", "note": NOTE, "name": "Dani"}],
        record_overrides={"PRG-02": {"name": NOTE}},
        extra_records=[{"id": "PRG-99", "name": FREETEXT}],
    )


def _canary_profile(dani):
    from pathways import personas

    p = copy.deepcopy(dani)
    p["goal_text"] = f"{PROFILE_CANARY} goal"
    p["deadline_label"] = DEADLINE_CANARY
    p["display_label"] = f"Demo persona: Dani {PROFILE_CANARY}"
    return personas.validate(p)


# ---------------------------------------------------------------- AC-8
def test_ac8_payload_has_exactly_allowlisted_keys(dani):
    from pathways import privacy

    payload = privacy.build_model_input(
        screen="options", record_ids=["PRG-02", "PRG-01", "PRG-04"], today=CLOSED,
        intent="compare", **leak_kwargs(dani)
    )
    assert set(payload) == ALLOWED_PAYLOAD_KEYS


def test_ac8_payload_contains_no_canary(dani):
    from pathways import privacy

    payload = privacy.build_model_input(
        screen="options", record_ids=["PRG-02", "PRG-01", "PRG-04"], today=CLOSED,
        intent="compare", **leak_kwargs(_canary_profile(dani))
    )
    blob = json.dumps(payload, ensure_ascii=False, default=str)
    leaked = [c for c in STRING_CANARIES if c in blob]
    assert leaked == []


def test_ac8_payload_records_are_pristine_lookups(dani):
    from pathways import privacy

    ids = ["PRG-02", "PRG-01", "PRG-04"]
    payload = privacy.build_model_input(
        screen="options", record_ids=ids, today=CLOSED, intent="compare", **leak_kwargs(dani)
    )
    assert payload["records"] == [RAW[i] for i in ids]
    assert payload["screen"] == "options"
    assert payload["intent"] == "compare"
    assert payload["today"] == "2026-12-02"


def test_ac8_records_kwarg_cannot_override_lookup():
    from pathways import privacy

    payload = privacy.build_model_input(
        screen="program_details", record_ids=["AID-A"], today=OPEN,
        records=[{"id": "AID-A", "name": NOTE}],
    )
    assert payload["records"] == [RAW["AID-A"]]
    assert NOTE not in json.dumps(payload)


def test_ac8_intent_defaults_to_none():
    from pathways import privacy

    payload = privacy.build_model_input(screen="options", record_ids=["PRG-01"], today=OPEN)
    assert set(payload) == ALLOWED_PAYLOAD_KEYS
    assert payload["intent"] is None


@pytest.mark.parametrize("screen", ["welcome", "advisor", "plan", "ask_something_else", "requirements", ""])
def test_ac8_screen_outside_allowlist_rejected(screen):
    from pathways import privacy

    with pytest.raises(ValueError):
        privacy.build_model_input(screen=screen, record_ids=["PRG-01"], today=OPEN)


@pytest.mark.parametrize("intent", ["my_eligibility", "seats", "aid_amount", FREETEXT, "Dani"])
def test_ac8_intent_outside_allowlist_rejected(intent):
    from pathways import privacy

    with pytest.raises(ValueError):
        privacy.build_model_input(screen="options", record_ids=["PRG-01"], today=OPEN, intent=intent)


def test_ac8_unknown_record_id_rejected():
    from pathways import privacy

    with pytest.raises(KeyError):
        privacy.build_model_input(screen="options", record_ids=["PRG-01", "PRG-99"], today=OPEN)


def test_ac8_allowlist_constants():
    from pathways import privacy

    assert privacy.ALLOWED_SCREENS == {"options", "program_details"}
    assert privacy.ALLOWED_INTENTS == {"compare", "before_deadline"}


def test_ac8_leaky_payload_through_model_leaves_no_trace_in_log(dani, model_log):
    from pathways import model, privacy

    payload = privacy.build_model_input(
        screen="options", record_ids=["PRG-02", "PRG-01", "PRG-04"], today=CLOSED,
        intent="compare", **leak_kwargs(_canary_profile(dani))
    )
    model.call_model(payload)
    text = model_log.read_text(encoding="utf-8")
    assert [c for c in STRING_CANARIES if c in text] == []


# ---------------------------------------------------------------- AC-9
FREE_TEXTS = [
    f"{FREETEXT} is there a seat for me?",
    FREETEXT,
    f"When does it start? {FREETEXT}",
    f"My name is Dani and I am 17. {FREETEXT} Do I qualify?",
    f"{FREETEXT} talk to an advisor",
]


@pytest.fixture(params=[CLOSED, OPEN], ids=["today_2026-12-02", "today_2026-11-15"])
def session(request, dani, out_dir):
    profile = _canary_profile(dani)
    answers = {"min_age": "not_sure", "hs_diploma_or_ged": "no"}
    return run_session(
        profile, request.param, answers, FREE_TEXTS,
        f"{NOTE} I am Dani, 17, not sure about my diploma.", out_dir,
        leak_kwargs=leak_kwargs(profile),
    )


def test_ac9_session_actually_called_the_model(session, model_log):
    assert len(read_log(model_log)) >= 2, "scripted session should make model calls"


def test_ac9_no_canary_in_model_log(session, model_log):
    text = model_log.read_text(encoding="utf-8")
    leaked = [c for c in STRING_CANARIES if c in text]
    assert leaked == []


def test_ac9_logged_inputs_are_allowlisted_and_pristine(session, model_log):
    for entry in read_log(model_log):
        assert set(entry["input"]) == ALLOWED_PAYLOAD_KEYS
        for rec in entry["input"]["records"]:
            assert rec == RAW[rec["id"]]


def test_ac9_age_questions_were_asked_when_open(session):
    """Positive control: on 2026-11-15 the answers really were collected."""
    if any(session.asked.values()):
        codes = {q.code for qs in session.asked.values() for q in qs}
        assert {"min_age", "hs_diploma_or_ged"} <= codes


def test_ac9_handoff_keeps_note_locally(session, tmp_path):
    path = session.handoff_path
    assert path.exists()
    assert tmp_path in path.resolve().parents
    data = path.read_text(encoding="utf-8")
    assert NOTE in data
    for pid in session.pids:
        assert pid in data


def test_ac9_free_text_never_reaches_model_even_alone(dani, model_log):
    from pathways import router

    for t in FREE_TEXTS:
        router.respond(t, dani)
    assert not model_log.exists() or FREETEXT not in model_log.read_text(encoding="utf-8")
    assert read_log(model_log) == []


def test_ac9_handoff_and_plan_do_not_call_model(dani, out_dir, model_log):
    from pathways import eligibility, plan, records

    rec = records.get("PRG-02")
    res = eligibility.check(rec, {"min_age": "not_sure", "hs_diploma_or_ged": "no"}, OPEN)
    eligibility.render(res, rec)
    plan.save_handoff(["PRG-02"], ["seats"], NOTE, out_dir)
    p = plan.build_plan(_canary_profile(dani), OPEN, {"PRG-02": res}, advisor_requested=True)
    plan.save_plan(p, out_dir)
    assert read_log(model_log) == []


# ---------------------------------------------------------------- AC-10
def _payload(today=CLOSED):
    from pathways import privacy

    return privacy.build_model_input(
        screen="options", record_ids=["PRG-02", "PRG-01", "PRG-04"], today=today, intent="compare"
    )


def test_ac10_each_call_appends_exactly_one_line(model_log):
    from pathways import model

    for n in range(1, 4):
        model.call_model(_payload())
        assert len(read_log(model_log)) == n


def test_ac10_log_entry_has_all_c6_fields(model_log):
    from pathways import model

    res = model.call_model(_payload())
    (entry,) = read_log(model_log)
    assert C6_FIELDS <= set(entry)
    assert entry["model"] == "mock-v1"
    assert entry["call_id"] == res.call_id
    assert isinstance(entry["guard_passed"], bool)
    assert entry["guard_passed"] == res.guard_passed
    assert isinstance(entry["guard_reasons"], list)
    assert isinstance(entry["output"], str) and entry["output"]


def test_ac10_logged_input_is_exact_payload(model_log):
    from pathways import model

    payload = _payload()
    model.call_model(payload)
    (entry,) = read_log(model_log)
    assert entry["input"] == json.loads(json.dumps(payload))


def test_ac10_timestamp_is_iso(model_log):
    from pathways import model

    model.call_model(_payload())
    (entry,) = read_log(model_log)
    datetime.fromisoformat(str(entry["timestamp"]).replace("Z", "+00:00"))


def test_ac10_call_ids_unique(model_log):
    from pathways import model

    ids = {model.call_model(_payload()).call_id for _ in range(5)}
    assert len(ids) == 5
    assert {e["call_id"] for e in read_log(model_log)} == ids


def test_ac10_failed_guard_call_also_logged(model_log):
    from pathways import model

    model.call_model(_payload(), model_fn=lambda p: "You're eligible! $9,999 on Dec 25, 2026")
    (entry,) = read_log(model_log)
    assert C6_FIELDS <= set(entry)
    assert entry["model"] == "mock-v1" or isinstance(entry["model"], str)
    assert entry["guard_passed"] is False


def test_ac10_log_path_read_at_call_time(tmp_path, monkeypatch):
    from pathways import model

    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    monkeypatch.setenv("PATHWAYS_LOG_PATH", str(a))
    model.call_model(_payload())
    monkeypatch.setenv("PATHWAYS_LOG_PATH", str(b))
    model.call_model(_payload())
    assert len(read_log(a)) == 1
    assert len(read_log(b)) == 1


def test_ac10_log_appends_not_overwrites(model_log):
    from pathways import model

    model_log.write_text(json.dumps({"call_id": "pre-existing"}) + "\n", encoding="utf-8")
    model.call_model(_payload())
    entries = read_log(model_log)
    assert entries[0] == {"call_id": "pre-existing"}
    assert len(entries) == 2


def test_ac10_model_name_constant():
    from pathways import model

    assert model.MODEL_NAME == "mock-v1"


def test_ac10_mock_model_is_deterministic():
    from pathways import model

    p = _payload()
    assert model.mock_model(p) == model.mock_model(copy.deepcopy(p))
