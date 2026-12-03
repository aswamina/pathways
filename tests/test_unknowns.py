"""Honest unknowns: AC-6, AC-7 (C2, C3, Section 8 routing)."""
from datetime import date

import pytest

from support import C3_PHRASES, DEMO_BADGE_TEXT, PLAN_LABEL_TEXT, RAW, banned_in, dates_in, read_log

CLOSED = date(2026, 12, 2)
OPEN = date(2026, 11, 15)


def _cant_confirm(text: str) -> bool:
    return "can't confirm" in text.lower().replace("’", "'")


def _has_advisor_offer(text: str) -> bool:
    return "[ADV-01]" in text and "within 2 business days" in text


# ---------------------------------------------------------------- AC-6
AC6_CASES = [
    ("Is there a seat for me?", "seats"),
    ("How much aid will I get exactly?", "aid_amount"),
    ("Do I qualify?", "my_eligibility"),
    ("Tell me a joke about penguins", "unmatched"),
]


@pytest.mark.parametrize("text,intent", AC6_CASES)
def test_ac6_classify_routes_question(text, intent):
    from pathways import router

    assert router.classify(text) == intent


@pytest.mark.parametrize("text,intent", AC6_CASES)
def test_ac6_returns_cant_confirm_and_advisor_offer(text, intent, dani):
    from pathways import messages, router

    got_intent, lines = router.respond(text, dani)
    joined = "\n".join(lines)
    assert got_intent == intent
    assert _cant_confirm(joined), joined
    assert messages.CANT_CONFIRM in joined
    assert _has_advisor_offer(joined), joined


@pytest.mark.parametrize("text", [
    "is there any room left?", "Can I still get a spot?", "any space in the class",
    "What amount will the grant pay?", "will my cost covered", "how much money do I get",
    "Am I eligible?", "Will I get in?", "Will I be accepted?",
])
def test_ac6_seat_aid_and_eligibility_variants_never_answered(text, dani):
    from pathways import router

    intent, lines = router.respond(text, dani)
    joined = "\n".join(lines)
    assert intent in {"seats", "aid_amount", "my_eligibility"}
    assert _cant_confirm(joined) and _has_advisor_offer(joined)
    assert banned_in(joined) == [], "the reply must not echo a C3 phrase"


@pytest.mark.parametrize("text", ["Can I talk to an advisor?", "I want a human", "Is there a person I can ask?"])
def test_ac6_advisor_keywords_route_to_advisor(text, dani):
    from pathways import router

    intent, lines = router.respond(text, dani)
    assert intent == "advisor"
    assert "[ADV-01]" in "\n".join(lines)


def test_ac6_dates_answered_only_from_matched_programs(dani):
    from pathways import matcher, router

    intent, lines = router.respond("When does the next term start?", dani)
    joined = "\n".join(lines)
    assert intent == "dates"
    allowed = set()
    for pid in matcher.matched_program_ids(dani):
        from support import record_dates

        allowed |= record_dates(RAW[pid])
    shown = dates_in(joined)
    assert shown, "a dates question should get the record dates for matched programs"
    assert shown <= allowed, shown - allowed
    assert date(2027, 2, 1) not in shown, "PRG-03 is not matched for Dani"


def test_ac6_dates_for_profile_without_dates_cant_confirm():
    from pathways import personas, router
    from support import inline_profile

    profile = personas.validate(inline_profile(["workforce_training"]))  # PRG-05 has no dates
    intent, lines = router.respond("When is the deadline?", profile)
    joined = "\n".join(lines)
    assert intent == "dates"
    assert dates_in(joined) <= {date(2026, 10, 15)}  # at most a last-checked date in a tag
    assert _cant_confirm(joined) and _has_advisor_offer(joined)


def test_ac6_router_never_calls_model(dani, model_log):
    from pathways import router

    for text, _ in AC6_CASES:
        router.respond(text, dani)
    router.respond("When does it start?", dani)
    router.respond("talk to an advisor", dani)
    assert read_log(model_log) == []


def test_ac6_advisor_offer_text():
    from pathways import messages

    offer = messages.advisor_offer()
    assert "[ADV-01]" in offer
    assert "within 2 business days" in offer


def test_ac6_cant_confirm_constant():
    from pathways import messages

    assert "I can't confirm that" in messages.CANT_CONFIRM


# ---------------------------------------------------------------- AC-7
def test_ac7_banned_phrases_cover_c3_list():
    from pathways import messages

    have = {p.lower() for p in messages.BANNED_PHRASES}
    for phrase in C3_PHRASES:
        assert phrase in have, phrase


def test_ac7_plan_label_exact_text():
    from pathways import messages

    assert messages.PLAN_LABEL == PLAN_LABEL_TEXT


def test_ac7_plan_carries_c3_label(dani):
    from pathways import plan

    p = plan.build_plan(dani, CLOSED, {}, advisor_requested=False)
    assert p.label == PLAN_LABEL_TEXT


def test_ac7_saved_plan_carries_c3_label(dani, out_dir):
    from pathways import plan

    path = plan.save_plan(plan.build_plan(dani, CLOSED, {}, advisor_requested=False), out_dir)
    assert PLAN_LABEL_TEXT in path.read_text(encoding="utf-8")


def _all_user_facing_strings(dani):
    from pathways import eligibility, matcher, messages, model, plan, privacy, records, router

    strings = [messages.CANT_CONFIRM, messages.PLAN_LABEL, messages.DEMO_BADGE, messages.advisor_offer()]
    for rid in RAW:
        if RAW[rid]["type"] == "program":
            rec = records.get(rid)
            strings.append(records.display_name(rec))
            for today in (OPEN, CLOSED):
                qs = eligibility.questions_for(rec, today)
                strings += [q.text for q in qs]
                for ans in ("yes", "no", "not_sure"):
                    res = eligibility.check(rec, {q.code: ans for q in qs}, today)
                    strings += eligibility.render(res, rec)
    for text in ["Is there a seat for me?", "How much aid will I get exactly?", "Do I qualify?",
                 "Will I be accepted?", "Am I approved?", "Is it guaranteed?", "Am I enrolled?",
                 "When does it start?", "talk to a human", "what's the weather"]:
        strings += router.respond(text, dani)[1]
    pids = matcher.matched_program_ids(dani)
    for today in (OPEN, CLOSED):
        for screen, ids in (("options", pids), ("program_details", pids + dani["aid_ids"])):
            payload = privacy.build_model_input(screen=screen, record_ids=ids, today=today, intent="compare")
            strings.append(model.call_model(payload).text)
            strings.append(model.fallback_text(payload))
        for answers in ({"min_age": "yes", "hs_diploma_or_ged": "yes"}, {}):
            results = {}
            for pid in pids:
                rec = records.get(pid)
                qs = eligibility.questions_for(rec, today)
                results[pid] = eligibility.check(rec, {q.code: answers.get(q.code, "yes") for q in qs}, today)
            for adv in (True, False):
                p = plan.build_plan(dani, today, results, advisor_requested=adv)
                strings.append(p.label)
                for item in p.items:
                    strings += [item.text, item.when]
    return strings


def test_ac7_no_user_facing_string_contains_banned_phrase(dani):
    offenders = [(s, banned_in(s)) for s in _all_user_facing_strings(dani) if banned_in(s)]
    assert offenders == []


def test_c7_demo_badge_text():
    from pathways import messages, model

    assert messages.DEMO_BADGE == DEMO_BADGE_TEXT
    assert model.MODEL_NAME == "mock-v1"
