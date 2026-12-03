# Ambiguities and judgment calls

Written without seeing `pathways/`. Each entry lists the AC it affects, what is unclear, and what the suite assumes.

## Tests that currently fail, and why I kept them

The first run (Python 3.10, `--tb=line`) had 7 failures. I think every one of them is a gap in the implementation, not a bug in the tests. None of the tests was weakened.

| Test | AC | What the spec says | What I'd expect from a correct implementation |
|---|---|---|---|
| `test_ac5_meets_render_uses_exact_template` | AC-5 / Section 7 rule 4 | "The displayed text is: *Based on what you told us, you appear to meet the listed requirements. An advisor confirms eligibility and seats [ADV-01].*" | That exact sentence. The implementation adds a `[PRG-02 · …]` tag in the middle of it. If you want the tag there, change the spec; otherwise fix the template. A separate line could carry the PRG-02 tag. |
| `test_ac11_undated_items_use_deadline_label` | AC-11 / Section 5 screen 8 | "Undated items use the profile's `deadline_label`." | Every item without a date has `when == "Before winter break"`. One item uses `"Within 2 business days"` (the ADV-01 response time). You could argue that wording is grounded, but it isn't what the spec says. |
| `test_ac3_*[banned:curly_apostrophe]` (3 tests) and `test_ac3_fallback_does_not_repeat_invented_facts` | AC-3, AC-7 | The guard blocks the C3 phrases. | **I think this is a real bug.** `"You’re eligible …"` (typographic apostrophe U+2019) gets through the guard and is shown to the user. Model output often uses curly quotes. The guard should normalise apostrophes (and case) before matching. |
| `test_c7_demo_badge_text` | C7 (not a numbered AC) | **"Demo mode: simulated AI responses."**, with the period inside the quotes | `DEMO_BADGE` has no trailing period. This is cosmetic. I read the spec literally because `PLAN_LABEL` is written the same way and does include its period. Relax this test if you decide the period isn't part of the badge. |

## Assumptions behind passing tests

1. **AC-1, field names.** The spec's example record uses `duration_text`. The data file uses `duration_value` and `duration_unit`. The duration test accepts either. Other AC-1 checks don't depend on field names: dates and USD amounts are compared in both directions between each record and the original table. The tests do use the data file's names for `est_total_tuition_usd`, `priority_deadline`, `aid_ids` and `award_amount_known`.
2. **AC-1, `provider` field.** The table has no separate provider column. I only check that `name` is part of the table's record name.
3. **AC-2, display names.** The spec's own text uses "Northline Electrical Apprenticeship", so I expect that exact string for PRG-02 (not "Northline, Northline …"). For AID-A and AID-B I only check that the record name appears, because the table's "(state)" suffix and the provider wording are unclear.
4. **AC-2, every `render()` line carries a full source tag.** This follows your instruction. If the implementation splits guidance into its own line (for example, "The records don't list the next intake…"), that line would fail. It passes today.
5. **AC-2, plan item tags.** Section 5's examples write `[PRG-02]` and `[PRG-04, PRG-01]` without a checked date, but AC-2 asks for one. So I require each `PlanItem.source_ids` to be non-empty and to contain known IDs. Any bracketed tag in the text must be valid. A plain ID list is accepted; a full tag must carry the correct checked date. The tag date can always be derived from `source_ids`.
6. **AC-2 and AC-3, grounding.** "Every date and dollar amount appears in the input records" is checked by finding `Mon D, YYYY`, ISO dates, `$N` and `N USD` in the text. `last_checked` counts as a record date.
7. **AC-3, invented name.** "Summit Trades Academy Plumbing Apprenticeship" has no ID. Catching it needs some name-matching heuristic in the guard. It's caught today. Names and IDs of real records that are **not in the payload** (PRG-05, CDL Class A) must also be rejected, because the spec says names must be "in the input records".
8. **AC-3, banned phrases.** I assume matching ignores case and treats curly apostrophes like straight ones (see the failing test above).
9. **AC-3, the log's `output` field.** It's unclear whether this is the raw model output or the text shown to the user. I only check that it's a non-empty string.
10. **AC-4, deadline day.** `today > deadline` means Nov 30, 2026 itself is still open, so questions are asked that day.
11. **AC-4, `check()` with `{}`.** When the deadline has passed, no answers are required, so `check(rec, {}, today)` must not raise.
12. **AC-5, PRG-03.** It's unknown whether the fixed question table has a FAFSA question. The test branches: if there's no question, the result must be `cannot_confirm`.
13. **AC-6, keyword overlaps** (for example, "When can I get in?" matches both `dates` and `my_eligibility`). Precedence isn't specified, so no test uses overlapping keywords.
14. **AC-6, dates for a profile with no dated programs** (PRG-05 only) must say can't confirm plus the advisor offer. A last-checked date inside a tag is allowed.
15. **AC-9, answer values.** The real answers are `yes` / `no` / `not_sure`. Only `not_sure` is distinctive enough to search for in the log. To make up for that, the suite also passes distinctive `AGE-ANSWER-CANARY-1717` and `DIPLOMA-ANSWER-CANARY-2208`. It also checks that every logged `input` has exactly the four allowlisted keys and that its records equal the untouched file records, so nothing can be added inside a record.
16. **AC-9, `open_questions` in the hand-off.** The format isn't defined. The script passes the routed intent codes.
17. **AC-10, `model` for a custom `model_fn`.** I only require a string. For the default mock it must be `mock-v1`.
18. **AC-11, "dated action".** I read this as an item whose `when` contains a date (ISO or `Mon D, YYYY`). That date must come from a cited record and must not be before `today`. On 2026-12-02 the closed PRG-02 item must point to an advisor and mention Nov 30, 2026, as in the spec's example.
19. **AC-13, scanning `pathways/`.** The test reads the package source at run time; I never opened it. Failure messages report only file names and the matched tokens, never source lines. Names checked: `Dani` and `Marcus` (word boundary, any case). IDs checked: any `PRG-…` or `AID-…`.
20. **AC-14, filters.** `paid_required` keeps only `paid is True`, so a null `paid` (unknown) is excluded. A quarter is about 3 months, and the test uses a cutoff of 8 months to stay away from the edge. `validate` must reject a missing `profile_id`, `display_label`, `goal_text`, `deadline_label`, `consider` or `intents`. Whether `aid_ids` is required isn't specified, so it isn't tested.
21. **`advisor_requested=True`.** The spec says the plan is built from "the session" but doesn't say what that adds. No test asserts an ADV-01 item.
22. **Env isolation.** `conftest.py` sets `PATHWAYS_TODAY=2031-01-01` for every test. Library code must use the `today` argument, so a correct implementation is unaffected, and any hidden use of the env var or clock shows up as a failure.

## Not testable yet
- AC-2 (tags visible on screen) and AC-11 (a full UI session): skipped placeholders, reason "UI pending".
- AC-12 (`./run.sh`, `./test.sh`): skipped, reason "UI pending".
