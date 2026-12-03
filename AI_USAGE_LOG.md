# AI Usage Log

How I used AI tools on this build: what I asked for, what came back, and where I accepted, questioned, or redirected it.

Tags: **Accepted** (used as-is after review) · **Refined** (kept the idea, changed details) · **Redirected** (rejected the output and did something else)

| #   | Time         | Tool / role                                                       | What I asked for                                              | What the AI produced                                                                                                            | What I did and why                                                                                                                                                                                                                                                                                                                                                                                                                           | Tag        |
| --- | ------------ | ----------------------------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| 1   | Dec 2, 15:30 | Claude (planning chat)                                            | Draft `data/records.jsonl` from the synthetic data table      | 8 structured records with `source_text` copied verbatim                                                                         | Checked every field against the source table. Decided fields the table doesn't state are `null`, not `false` (e.g. `paid` on the college certificates), so the app can't imply facts the data doesn't support.                                                                                                                                                                                                                               | Refined    |
| 2   | Dec 2, 15:47 | Claude (planning chat)                                            | Build the core program for matcher, eligibility and plan      | AI hardcoded Dani's program IDs into the matcher, eligibility and plan.                                                         | I had it move persona details into a profile file and update the spec first, so a second persona is new data, not new code. That matters for a statewide rollout with many user groups.                                                                                                                                                                                                                                                      | Redirected |
| 3   | Dec 2, 19:27 | Claude, separate session (test writer, spec only, no code access) | Write an independent acceptance test suite from SPEC.md alone | 322 tests; 7 failed. Biggest: the output guard let "You’re eligible" (curly apostrophe) through to the user                     | I designed the check so the AI that wrote the code couldn't grade its own work: a second AI wrote tests from the spec without seeing the implementation. It found a real hole in the safety guard: model output often uses curly quotes, so a promise of eligibility could have reached a 17-year-old. Had the guard fixed to normalize quotes, spacing and case before checking, then re-ran the full suite.                                | Redirected |
| 4   | Dec 2, 19:34 | Claude (planning chat) + test suite                               | Triage the remaining spec-vs-code mismatches                  | Two cases where code and spec disagreed: the "appears to meet requirements" wording (AC-5) and a plan item's date label (AC-11) | Made each call myself rather than letting either AI decide. AC-5: kept the code, because putting the program's source tag in the sentence is better grounding; updated the spec and the one affected test, with a comment saying why. AC-11: went with the spec, so all undated plan steps use Dani's own time frame ("Before winter break"). Rule I followed: a test only changes when the spec changes, never just to make a failure pass. | Refined    |

## Moments worth telling in the video

<!-- Copy the strongest "Redirected" entries here with a sentence or two of detail: what didn't meet the bar, what you did instead, and why it matters for Dani or the state buyer. -->

### Mandatory question: where I redirected the AI

1. **Persona logic hardcoded in the core (primary).** I read the AI's first build and found Dani's program IDs hardcoded in the matcher, eligibility check and plan. I sent it back: spec updated first, then Dani moved into a profile file. A new student group is now new data, not new code, which matters for a statewide rollout.
2. **Curly-apostrophe bypass (backup).** I didn't let the building AI test its own work. A separate AI wrote tests from the spec alone and found "You’re eligible" (curly apostrophe) slipped past the safety filter. Fixed it and re-ran all 322 tests.

### Trust and evaluation

- **Deadline already passed:** applications closed Nov 30, so the app says so, cites PRG-02, skips the age questions it no longer needs, and points to an advisor.
- **Canary test:** marker strings typed into the advisor note and free text never appear in the model log. This proves the minors' data boundary instead of just claiming it.
- **Spec vs. code calls:** one went to the code (AC-5), one to the spec (AC-11). Tests change only when requirements change.

### Product and privacy decisions

- Code decides eligibility; the AI only explains it.
- Ask "Will you be 18 by March 1?", not the student's age.
- "No requirements listed" means "can't confirm", never "eligible".
- One allowlist function builds every model input.

### Be honest about

Early design changes (no runtime rule extraction, taps instead of open chat) came from the AI challenging my plan. AI pushed back and I agreed.
