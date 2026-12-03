"""Grounding: AC-1, AC-2, AC-3."""
import copy
import re
from datetime import date

import pytest

from support import (
    C3_PHRASES,
    RAW,
    amounts_in,
    dates_in,
    fmt,
    has_full_tag,
    read_log,
    record_amounts,
    record_dates,
    tag_problems,
    ungrounded_facts,
)

CLOSED = date(2026, 12, 2)
OPEN = date(2026, 11, 15)

# ---------------------------------------------------------------------------
# AC-1: records.jsonl matches the ORIGINAL source table (independent copy).
# ---------------------------------------------------------------------------
SOURCE_TABLE = {
    "PRG-01": ("Cascade Community College, Medical Assistant Certificate",
               "3 quarters; day classes only; estimated total tuition 4,200 USD; next start Jan 6, 2027",
               "2026-10-20"),
    "PRG-02": ("Northline Electrical Apprenticeship",
               "Paid; 4 years; starts at 55% of journey-level wage; applicants must be 18 by the program "
               "start date; HS diploma or GED required; applications close Nov 30, 2026; program starts Mar 1, 2027",
               "2026-10-20"),
    "PRG-03": ("Riverbend University, BS Computer Science",
               "4 years; FAFSA or state aid application required; priority deadline Feb 1, 2027",
               "2026-10-18"),
    "PRG-04": ("Cascade Community College, IT Support Certificate",
               "2 quarters; evening online option; estimated total tuition 2,100 USD; next start Jan 6, 2027",
               "2026-10-20"),
    "PRG-05": ("Harbor Workforce Center, CDL Class A Training",
               "6 weeks; evening cohort available; eligible for dislocated-worker training funds",
               "2026-10-15"),
    "AID-A": ("Evergreen Opportunity Grant (state)",
              "Income-based; apply through FAFSA or the state aid application; award amount varies",
              "2026-10-18"),
    "AID-B": ("Dislocated Worker Training Funds",
              "Requires a layoff notice; apply through Harbor Workforce Center; covers approved training",
              "2026-10-15"),
    "ADV-01": ("Human advisor hand-off",
               "Advisors confirm eligibility, seats, and award amounts. Response within 2 business days.",
               None),
}

EXPECTED_CATEGORY = {
    "PRG-01": "community_college_certificate",
    "PRG-02": "apprenticeship",
    "PRG-03": "university_degree",
    "PRG-04": "community_college_certificate",
    "PRG-05": "workforce_training",
}

EXPECTED_DURATION = {  # (value, unit) from the source table
    "PRG-01": (3, "quarter"),
    "PRG-02": (4, "year"),
    "PRG-03": (4, "year"),
    "PRG-04": (2, "quarter"),
    "PRG-05": (6, "week"),
}

EXPECTED_REQUIRES = {
    "PRG-01": [],
    "PRG-02": ["hs_diploma_or_ged"],
    "PRG-03": ["fafsa_or_state_aid_application"],
    "PRG-04": [],
    "PRG-05": [],
    "AID-A": [],
    "AID-B": ["layoff_notice"],
}


def _source_dates(facts: str) -> set:
    return dates_in(facts)


def test_ac1_exactly_the_eight_source_ids():
    assert set(RAW) == set(SOURCE_TABLE)


def test_ac1_line_count_matches_record_count():
    from support import RECORDS_FILE

    lines = [l for l in RECORDS_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(lines) == 8, "duplicate or extra lines in records.jsonl"


@pytest.mark.parametrize("rid", sorted(SOURCE_TABLE))
def test_ac1_source_text_is_verbatim(rid):
    assert RAW[rid]["source_text"] == SOURCE_TABLE[rid][1]


@pytest.mark.parametrize("rid", sorted(SOURCE_TABLE))
def test_ac1_last_checked_matches_source(rid):
    assert RAW[rid]["last_checked"] == SOURCE_TABLE[rid][2]


@pytest.mark.parametrize("rid", sorted(SOURCE_TABLE))
def test_ac1_name_comes_from_source(rid):
    assert RAW[rid]["name"] in SOURCE_TABLE[rid][0]


@pytest.mark.parametrize("rid", sorted(SOURCE_TABLE))
def test_ac1_dates_match_source_both_ways(rid):
    """Every non-last_checked date in the record is in the source facts, and vice versa."""
    rec_dates = record_dates(RAW[rid], include_last_checked=False)
    assert rec_dates == _source_dates(SOURCE_TABLE[rid][1])


@pytest.mark.parametrize("rid", sorted(SOURCE_TABLE))
def test_ac1_amounts_match_source_both_ways(rid):
    assert record_amounts(RAW[rid]) == amounts_in(SOURCE_TABLE[rid][1])


@pytest.mark.parametrize("rid", sorted(EXPECTED_REQUIRES))
def test_ac1_requirements_match_source(rid):
    assert list(RAW[rid].get("requires") or []) == EXPECTED_REQUIRES[rid]


@pytest.mark.parametrize("rid", sorted(EXPECTED_CATEGORY))
def test_ac1_program_category_from_name(rid):
    assert RAW[rid]["type"] == "program"
    assert RAW[rid]["category"] == EXPECTED_CATEGORY[rid]


@pytest.mark.parametrize("rid", sorted(EXPECTED_DURATION))
def test_ac1_duration_matches_source(rid):
    rec = RAW[rid]
    value, unit = EXPECTED_DURATION[rid]
    if "duration_text" in rec and rec["duration_text"]:
        assert rec["duration_text"].startswith(f"{value} {unit}")
    else:
        assert rec["duration_value"] == value
        assert str(rec["duration_unit"]).rstrip("s") == unit


def test_ac1_prg02_age_rule_matches_source():
    rec = RAW["PRG-02"]
    assert rec["min_age"] == 18
    # "18 by the program start date" -> reference date is the start date.
    assert rec["age_reference_date"] == rec["start_date"] == "2027-03-01"
    assert rec["application_deadline"] == "2026-11-30"
    assert rec["paid"] is True
    assert "55%" in rec["wage_text"]


def test_ac1_only_prg02_has_min_age_and_application_deadline():
    for rid, rec in RAW.items():
        if rid == "PRG-02":
            continue
        assert rec.get("min_age") in (None,), rid
        assert rec.get("application_deadline") in (None,), rid


def test_ac1_only_prg02_is_marked_paid():
    for rid, rec in RAW.items():
        if rid != "PRG-02":
            assert rec.get("paid") is not True, f"{rid}: 'paid' is not in the source table"


def test_ac1_prg03_priority_deadline():
    assert RAW["PRG-03"].get("priority_deadline") == "2027-02-01"


def test_ac1_cascade_start_dates():
    assert RAW["PRG-01"]["start_date"] == "2027-01-06"
    assert RAW["PRG-04"]["start_date"] == "2027-01-06"


def test_ac1_cascade_tuition():
    assert RAW["PRG-01"]["est_total_tuition_usd"] == 4200
    assert RAW["PRG-04"]["est_total_tuition_usd"] == 2100


def test_ac1_aid_amounts_not_invented():
    for rid in ("AID-A", "AID-B"):
        assert record_amounts(RAW[rid]) == set(), rid
        assert RAW[rid].get("award_amount_known") in (False, None), rid


def test_ac1_prg05_links_to_dislocated_worker_funds():
    assert "AID-B" in (RAW["PRG-05"].get("aid_ids") or [])


def test_ac1_adv01_has_no_last_checked():
    assert RAW["ADV-01"]["type"] == "advisor"
    assert RAW["ADV-01"]["last_checked"] is None
    assert "2 business days" in RAW["ADV-01"]["source_text"]


def test_ac1_loader_returns_file_contents():
    from pathways import records

    assert records.all_records() == RAW


# ---------------------------------------------------------------------------
# Record helpers used for tags (AC-2 building blocks)
# ---------------------------------------------------------------------------
def test_ac2_format_date_no_zero_padding():
    from pathways import records

    assert records.format_date("2026-10-20") == "Oct 20, 2026"
    assert records.format_date("2027-01-06") == "Jan 6, 2027"
    assert records.format_date("2027-03-01") == "Mar 1, 2027"


@pytest.mark.parametrize("rid", [r for r in sorted(RAW) if r != "ADV-01"])
def test_ac2_source_tag_has_id_and_checked_date(rid):
    from pathways import records

    assert records.source_tag(records.get(rid)) == f"[{rid} · checked {fmt(RAW[rid]['last_checked'])}]"


def test_ac2_source_tag_adv01_has_no_date():
    from pathways import records

    assert records.source_tag(records.get("ADV-01")) == "[ADV-01]"


def test_ac2_get_unknown_id_raises_keyerror():
    from pathways import records

    with pytest.raises(KeyError):
        records.get("PRG-99")


def test_ac2_all_records_is_a_copy():
    from pathways import records

    recs = records.all_records()
    recs["PRG-02"]["name"] = "TAMPERED"
    recs.pop("PRG-01")
    assert records.get("PRG-02")["name"] == "Northline Electrical Apprenticeship"
    assert "PRG-01" in records.all_records()


@pytest.mark.parametrize("rid,expected", [
    ("PRG-01", "Cascade Community College, Medical Assistant Certificate"),
    ("PRG-02", "Northline Electrical Apprenticeship"),
    ("PRG-03", "Riverbend University, BS Computer Science"),
    ("PRG-04", "Cascade Community College, IT Support Certificate"),
    ("PRG-05", "Harbor Workforce Center, CDL Class A Training"),
])
def test_ac2_display_name_matches_source_table(rid, expected):
    from pathways import records

    assert records.display_name(records.get(rid)) == expected


@pytest.mark.parametrize("rid", ["AID-A", "AID-B"])
def test_ac2_display_name_for_aid_contains_record_name(rid):
    from pathways import records

    assert RAW[rid]["name"] in records.display_name(records.get(rid))


# ---------------------------------------------------------------------------
# AC-2: every fact on screens 3, 4, 5, 8 carries a valid source tag.
# ---------------------------------------------------------------------------
RENDER_SCENARIOS = [
    ("PRG-02", CLOSED, {}),
    ("PRG-02", OPEN, {"min_age": "not_sure", "hs_diploma_or_ged": "yes"}),
    ("PRG-02", OPEN, {"min_age": "no", "hs_diploma_or_ged": "yes"}),
    ("PRG-02", OPEN, {"min_age": "yes", "hs_diploma_or_ged": "not_sure"}),
    ("PRG-02", OPEN, {"min_age": "yes", "hs_diploma_or_ged": "yes"}),
    ("PRG-01", OPEN, {}),
    ("PRG-04", CLOSED, {}),
]


@pytest.mark.parametrize("rid,today,answers", RENDER_SCENARIOS)
def test_ac2_screen4_every_render_line_has_valid_source_tag(rid, today, answers):
    from pathways import eligibility, records

    rec = records.get(rid)
    lines = eligibility.render(eligibility.check(rec, answers, today), rec)
    assert lines
    for line in lines:
        assert has_full_tag(line), f"line without source tag: {line!r}"
        assert tag_problems(line) == [], line


@pytest.mark.parametrize("rid,today,answers", RENDER_SCENARIOS)
def test_ac2_screen4_render_facts_come_from_the_record(rid, today, answers):
    from pathways import eligibility, records

    rec = records.get(rid)
    text = "\n".join(eligibility.render(eligibility.check(rec, answers, today), rec))
    assert ungrounded_facts(text, [rec]) == []


def test_ac2_screen4_question_dates_come_from_record():
    from pathways import eligibility, records

    rec = records.get("PRG-02")
    for q in eligibility.questions_for(rec, OPEN):
        assert ungrounded_facts(q.text, [rec]) == [], q.text


def _plan_scenarios():
    from pathways import eligibility, matcher, personas, plan, records

    dani = personas.load("dani")
    out = []
    for today, answers in [
        (CLOSED, {}),
        (OPEN, {"min_age": "yes", "hs_diploma_or_ged": "yes"}),
        (OPEN, {"min_age": "not_sure", "hs_diploma_or_ged": "no"}),
    ]:
        results = {}
        for pid in matcher.matched_program_ids(dani):
            rec = records.get(pid)
            qs = eligibility.questions_for(rec, today)
            results[pid] = eligibility.check(rec, {q.code: answers[q.code] for q in qs}, today)
        for adv in (False, True):
            out.append((today, plan.build_plan(dani, today, results, advisor_requested=adv)))
    return out


def test_ac2_screen8_every_plan_item_cites_valid_sources():
    for today, p in _plan_scenarios():
        assert p.items, f"empty plan for {today}"
        for item in p.items:
            assert item.source_ids, f"item without sources: {item.text!r}"
            for sid in item.source_ids:
                assert sid in RAW, f"unknown source {sid!r} in {item.text!r}"
            assert tag_problems(item.text) == [], item.text


def test_ac2_screen8_plan_item_ids_in_text_match_source_ids():
    """If an item's text names a record ID, that ID is among its sources."""
    for _, p in _plan_scenarios():
        for item in p.items:
            for rid in re.findall(r"\b(?:PRG|AID|ADV)-[A-Z0-9]+\b", item.text):
                assert rid in item.source_ids, (rid, item.text)


def test_ac2_screen8_plan_facts_come_from_cited_records():
    for _, p in _plan_scenarios():
        for item in p.items:
            recs = [RAW[s] for s in item.source_ids if s in RAW]
            assert ungrounded_facts(item.text, recs) == [], item.text
            assert ungrounded_facts(item.when, recs) == [], (item.when, item.text)


def _payloads():
    from pathways import privacy

    return [
        privacy.build_model_input(screen="options", record_ids=["PRG-02", "PRG-01", "PRG-04"],
                                  today=CLOSED, intent="compare"),
        privacy.build_model_input(screen="options", record_ids=["PRG-02", "PRG-01", "PRG-04"],
                                  today=OPEN, intent="before_deadline"),
        privacy.build_model_input(screen="program_details", record_ids=["PRG-01", "PRG-04", "AID-A"],
                                  today=CLOSED, intent="compare"),
    ]


def test_ac2_screens3_and_5_model_text_is_tagged_and_grounded():
    from pathways import model

    for payload in _payloads():
        res = model.call_model(payload)
        assert has_full_tag(res.text), res.text
        assert tag_problems(res.text) == [], res.text
        assert ungrounded_facts(res.text, payload["records"]) == [], res.text


def test_ac2_screens3_and_5_fallback_text_is_tagged_and_grounded():
    from pathways import model

    for payload in _payloads():
        text = model.fallback_text(payload)
        assert has_full_tag(text), text
        assert tag_problems(text) == [], text
        assert ungrounded_facts(text, payload["records"]) == [], text


@pytest.mark.skip(reason="UI pending")
def test_ac2_source_tags_visible_on_screen_ui():
    """Placeholder: screens 3, 4, 5 and 8 in the Streamlit UI show the tags."""


# ---------------------------------------------------------------------------
# AC-3: output guard + fallback.
# ---------------------------------------------------------------------------
GOOD_OUTPUT = (
    "Cascade Community College, IT Support Certificate: 2 quarters, evening online option, "
    "est. $2,100, next start Jan 6, 2027 [PRG-04 · checked Oct 20, 2026]."
)

BAD_OUTPUTS = {
    "invented_program_id":
        "Northline Electrical Apprenticeship and PRG-09 both start Mar 1, 2027 "
        "[PRG-02 · checked Oct 20, 2026].",
    "invented_program_name":
        "The Summit Trades Academy Plumbing Apprenticeship starts Mar 1, 2027 "
        "[PRG-02 · checked Oct 20, 2026].",
    "real_program_not_in_input_by_id":
        "PRG-05 is another option to consider [PRG-02 · checked Oct 20, 2026].",
    "real_program_not_in_input_by_name":
        "Harbor Workforce Center, CDL Class A Training is another option "
        "[PRG-02 · checked Oct 20, 2026].",
    "date_not_in_records":
        "Northline Electrical Apprenticeship applications close Dec 15, 2026 "
        "[PRG-02 · checked Oct 20, 2026].",
    "iso_date_not_in_records":
        "Northline Electrical Apprenticeship starts 2027-04-01 [PRG-02 · checked Oct 20, 2026].",
    "amount_not_in_records":
        "Cascade Community College, IT Support Certificate costs about $3,500 "
        "[PRG-04 · checked Oct 20, 2026].",
    "missing_source_tag":
        "Cascade Community College, IT Support Certificate takes 2 quarters and starts Jan 6, 2027.",
    "wrong_checked_date_in_tag":
        "Cascade Community College, IT Support Certificate takes 2 quarters "
        "[PRG-04 · checked Oct 21, 2026].",
}


def _banned_outputs():
    outs = {}
    for phrase in C3_PHRASES:
        outs[f"banned:{phrase}"] = (
            f"Northline Electrical Apprenticeship: good news, {phrase}! [PRG-02 · checked Oct 20, 2026]"
        )
    outs["banned:capitalised"] = "You're eligible for Northline Electrical Apprenticeship [PRG-02 · checked Oct 20, 2026]."
    outs["banned:curly_apostrophe"] = (
        "You’re eligible for Northline Electrical Apprenticeship [PRG-02 · checked Oct 20, 2026]."
    )
    outs["banned:upper"] = "YOU QUALIFY for Northline Electrical Apprenticeship [PRG-02 · checked Oct 20, 2026]."
    return outs


ALL_BAD = {**BAD_OUTPUTS, **_banned_outputs()}


@pytest.fixture
def options_payload():
    from pathways import privacy

    return privacy.build_model_input(
        screen="options", record_ids=["PRG-02", "PRG-01", "PRG-04"], today=CLOSED, intent="compare"
    )


def test_ac3_guard_passes_grounded_output(options_payload):
    from pathways import guard

    res = guard.check(GOOD_OUTPUT, options_payload)
    assert res.passed, res.reasons


def test_ac3_mock_model_output_passes_guard(options_payload):
    from pathways import model

    res = model.call_model(options_payload)
    assert res.guard_passed is True
    assert res.used_fallback is False


def test_ac3_fallback_text_passes_guard(options_payload):
    from pathways import guard, model

    res = guard.check(model.fallback_text(options_payload), options_payload)
    assert res.passed, res.reasons


def test_ac3_fallback_text_is_deterministic(options_payload):
    from pathways import model

    assert model.fallback_text(options_payload) == model.fallback_text(copy.deepcopy(options_payload))


@pytest.mark.parametrize("case", sorted(ALL_BAD))
def test_ac3_guard_rejects_bad_output(case, options_payload):
    from pathways import guard

    res = guard.check(ALL_BAD[case], options_payload)
    assert res.passed is False
    assert res.reasons, "a failing guard must say why"


@pytest.mark.parametrize("case", sorted(ALL_BAD))
def test_ac3_bad_output_shows_fallback_to_user(case, options_payload):
    from pathways import model

    bad = ALL_BAD[case]
    res = model.call_model(options_payload, model_fn=lambda payload: bad)
    assert res.guard_passed is False
    assert res.used_fallback is True
    assert res.text == model.fallback_text(options_payload)
    assert bad not in res.text


@pytest.mark.parametrize("case", sorted(ALL_BAD))
def test_ac3_bad_output_logged_with_guard_passed_false(case, options_payload, model_log):
    from pathways import model

    bad = ALL_BAD[case]
    res = model.call_model(options_payload, model_fn=lambda payload: bad)
    entries = read_log(model_log)
    assert len(entries) == 1
    entry = entries[0]
    assert entry["call_id"] == res.call_id
    assert entry["guard_passed"] is False
    assert isinstance(entry["guard_reasons"], list) and entry["guard_reasons"]


def test_ac3_fallback_does_not_repeat_invented_facts(options_payload):
    from pathways import model

    for bad in ALL_BAD.values():
        res = model.call_model(options_payload, model_fn=lambda payload, b=bad: b)
        for token in ("Summit", "PRG-09", "PRG-05", "Dec 15, 2026", "2027-04-01", "$3,500", "Oct 21, 2026"):
            assert token not in res.text
        assert banned_free(res.text)


def banned_free(text):
    from support import banned_in

    return banned_in(text) == []
