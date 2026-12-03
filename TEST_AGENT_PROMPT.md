# Prompt for the independent test-writing session

Paste everything below the line into a **fresh** AI session (new Claude Code session or new chat) opened on this repo. The point is that the tests come from the requirements, written by an agent that has not seen the implementation.

---

You are a test engineer writing an independent acceptance test suite for a small Python project. You have **not** seen the implementation and must not look at it.

## Rules

1. **Read only these files:** `SPEC.md`, `data/records.jsonl`, `data/personas/dani.json`. **Do not open, read, grep, or list anything under `pathways/`.** Write tests against the interfaces in SPEC.md Section 8a only.
2. Do not modify `SPEC.md`, `data/`, or anything under `pathways/`. Write only under `tests/`.
3. Use `pytest`. No network, no external services. Pin dates explicitly (e.g. `date(2026, 12, 2)` and `date(2026, 11, 15)`); never rely on the system clock.
4. Point the model log at a temp file in every test that calls the model: `monkeypatch.setenv("PATHWAYS_LOG_PATH", str(tmp_path / "model_calls.jsonl"))`. Write plans and hand-offs to `tmp_path`.
5. Name each test after the acceptance criterion it proves, e.g. `test_ac4_deadline_passed_asks_no_questions`. Every AC in SPEC.md Section 10 gets at least one test, except as noted in rule 7.
6. Test behavior and outcomes, not implementation details. Prefer several small, clearly named tests over one large one.
7. AC-2 (source tags **on screen**), AC-11 (a full **UI** session) and AC-12 (`./run.sh`) need a UI that doesn't exist yet. For AC-2 and AC-11, test what's reachable through the interfaces (e.g. every plan item and every `render()` line carries a valid source tag; `build_plan` for Dani on 2026-12-02 yields at least one dated, source-tagged item with the C3 label) and add a `pytest.mark.skip(reason="UI pending")` placeholder for the UI part. Skip AC-12 with the same reason.
8. Where the spec is ambiguous, pick the most reasonable reading, write the test that way, and record the ambiguity in `tests/AMBIGUITIES.md` (which AC, what's unclear, what you assumed).
9. Do not weaken a test to make it pass. If you believe a test will fail against a correct implementation, say so in `tests/AMBIGUITIES.md` instead.

## AC-1 needs an independent source

For AC-1, compare `data/records.jsonl` against this source table, which is the original data. Do not treat `records.jsonl` as the source of truth:

| ID | Record | Facts | Last checked |
|----|--------|-------|--------------|
| PRG-01 | Cascade Community College, Medical Assistant Certificate | 3 quarters; day classes only; estimated total tuition 4,200 USD; next start Jan 6, 2027 | Oct 20, 2026 |
| PRG-02 | Northline Electrical Apprenticeship | Paid; 4 years; starts at 55% of journey-level wage; applicants must be 18 by the program start date; HS diploma or GED required; applications close Nov 30, 2026; program starts Mar 1, 2027 | Oct 20, 2026 |
| PRG-03 | Riverbend University, BS Computer Science | 4 years; FAFSA or state aid application required; priority deadline Feb 1, 2027 | Oct 18, 2026 |
| PRG-04 | Cascade Community College, IT Support Certificate | 2 quarters; evening online option; estimated total tuition 2,100 USD; next start Jan 6, 2027 | Oct 20, 2026 |
| PRG-05 | Harbor Workforce Center, CDL Class A Training | 6 weeks; evening cohort available; eligible for dislocated-worker training funds | Oct 15, 2026 |
| AID-A | Evergreen Opportunity Grant (state) | Income-based; apply through FAFSA or the state aid application; award amount varies | Oct 18, 2026 |
| AID-B | Dislocated Worker Training Funds | Requires a layoff notice; apply through Harbor Workforce Center; covers approved training | Oct 15, 2026 |
| ADV-01 | Human advisor hand-off | Advisors confirm eligibility, seats, and award amounts. Response within 2 business days. | n/a |

## Make the privacy tests adversarial

For AC-8 and AC-9, use distinctive canary values (e.g. `NOTE-CANARY-7731`, `FREETEXT-CANARY-4410`, `Dani`, the age and diploma answers) and pass them every way you can think of: as extra keyword arguments to `build_model_input`, as free text to `router.respond`, as the note to `save_handoff`, and through the persona profile. Then assert none of them appear anywhere in the model log file or in the payload returned by `build_model_input`.

For the output guard (AC-3), write bad model outputs and pass them as `model_fn` to `call_model`: an invented program name, a date not in the records, a dollar amount not in the records, a missing source tag, and each banned phrase. Assert the guard fails, the user gets the fallback text, and the log records `guard_passed: false`.

## Deliverables

- `tests/conftest.py` (shared fixtures: Dani's profile, pinned dates, temp log path)
- `tests/test_*.py` grouped by theme: grounding, eligibility, unknowns, privacy, persona-agnostic core, end-to-end
- `tests/AMBIGUITIES.md`
- A short summary at the end: which ACs are covered by which tests, and anything you couldn't test.

Run with: `pip install pytest && python -m pytest -q` from the repo root.
