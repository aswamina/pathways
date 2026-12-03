# AI Usage Log

How I used AI tools on this build: what I asked for, what came back, and where I accepted, questioned, or redirected it. Entries are in the order they happened.

Tags: **Accepted** (used after review) · **Refined** (kept the idea, changed details) · **Redirected** (rejected the output and had it done differently)

## How I split the AI roles

- **Session A, Claude (planning + build):** helped me read the challenge, reviewed my plan, drafted the spec and records, and built the code from the spec.
- **Session B, Claude (independent test writer):** a fresh session that saw only `SPEC.md` and the data files, never the code. It wrote the acceptance tests, so the AI that built the app wasn't grading its own work.
- **Me:** decided the design, reviewed every output against the spec and the challenge constraints, made the spec-vs-code calls, and committed each step.

## Log

| # | Time | Tool / role | What I asked for | What the AI produced | What I did and why | Tag |
|---|------|-------------|------------------|----------------------|--------------------|-----|
| 1 | Dec 2, 14:30 | Session A | Review my build plan (records store → chat prompt → age check → SPEC.md) | My plan stopped at eligibility. AI flagged what was missing: a privacy gate (one allowlist function builds all model input), a logged and labeled mock model, an output guard, an unknowns router with advisor hand-off, the plan screen, a one-command mobile UI, and tests. Also: write the spec first, not last, and use taps instead of open free-text chat | Checked each item against the challenge constraints and accepted them. Moved the spec to step 1 so it drives the build. Chose Streamlit over Flask for speed in a short build window. | Accepted |
| 2 | Dec 2, 15:10 | Session A | Draft `SPEC.md` for one persona | Spec with outcome, constraints, flow, eligibility rules and 12 testable acceptance criteria | Reviewed it and chose Dani as the persona. Asked whether a second persona would need its own spec; kept one file for the take-home and noted the core/persona split as a scaling point. Committed it before any code. | Accepted |
| 3 | Dec 2, 15:30 | Session A | Draft `data/records.jsonl` from the synthetic data table | 8 structured records with `source_text` copied verbatim | Checked every field against the source table. Decided fields the table doesn't state are `null`, not `false` (e.g. `paid` on the college certificates), so the app can't imply facts the data doesn't support. | Refined |
| 4 | Dec 2, 15:40 | Session A (builder) | Build the core logic from the spec, no UI yet | Records, matcher, eligibility, privacy gate, mock model + log, output guard, router and plan modules; smoke test passed | Reviewed the code before moving on, and found persona-specific logic in it (next entry). | Accepted |
| 5 | Dec 2, 15:46 | Session A (builder) | (Review of entry 4) | Dani's program IDs were hardcoded into the matcher, eligibility check and plan | Sent it back: update the spec first, then move persona details into a profile file (`data/personas/dani.json`) so a second persona is new data, not new code. That matters for a statewide rollout with many student groups. | Redirected |
| 6 | Dec 2, 17:57 | Session A | Prepare for independent tests | An Interfaces section in the spec (function names, inputs, outputs; no code) and a prompt for a separate test-writing session | Accepted. The interfaces let the test writer work from the spec alone without seeing the implementation. | Accepted |
| 7 | Dec 2, 19:27 | Session B (test writer, spec only) | Write an acceptance test suite from `SPEC.md` alone | 322 tests; 7 failed. Biggest: the output guard let "You’re eligible" (curly apostrophe) through to the user | I didn't let the AI that wrote the code grade its own work, so I ran the tests in a separate session with no code access. It found a real hole: model output often uses curly quotes, so a promise of eligibility could have reached a 17-year-old. Had the guard fixed to normalize quotes, spacing and case before checking, then re-ran the full suite. | Redirected |
| 8 | Dec 2, 19:34 | Session A + test suite | Triage the remaining spec-vs-code mismatches | Two cases where code and spec disagreed: the "appears to meet requirements" wording (AC-5) and a plan item's date label (AC-11) | Made each call myself. AC-5: kept the code, because a source tag in the sentence is better grounding; updated the spec and the one affected test, with a comment saying why. AC-11: went with the spec, so undated plan steps use Dani's own time frame ("Before winter break"). Rule: a test only changes when the spec changes, never just to make a failure pass. | Refined |
| 9 | Dec 2, 19:40 | Session A | (Sync check before the UI step) | The AI found its own earlier file copy had been stale: my "fix guard" commit didn't actually contain the fix, although the tool had reported success | Had it re-copy the files and verify them by checksum on my machine, then re-ran the suite there (322 pass). Committed it as a separate, clearly labeled fix instead of hiding it, and from then on every copy was verified. | Refined |
| 10 | Dec 2, 19:45 | Session A (builder) | Build the mobile UI plus one-command `run.sh` / `test.sh` | Streamlit screens, scripts, telemetry turned off; scripted click-through on both dates passed. Phone-width screenshots showed narrow buttons, a developer "Deploy" menu, a hidden demo badge, and an AI summary that repeated the cards | Had all four fixed before accepting. *[Add what you checked yourself when you ran `./run.sh`.]* | Refined |
| 11 | | | *README, UI tests (the 3 skipped), video* | | | |

## Moments worth telling in the video

### Mandatory question: where I redirected the AI

1. **Persona logic hardcoded in the core (primary, entry 5).** I read the AI's first build and found Dani's program IDs hardcoded in the matcher, eligibility check and plan. I sent it back: spec updated first, then Dani moved into a profile file. A new student group is now new data, not new code, which matters for a statewide rollout.
2. **Curly-apostrophe bypass (backup, entry 7).** I didn't let the building AI test its own work. A separate AI wrote tests from the spec alone and found "You’re eligible" (curly apostrophe) slipped past the safety filter. Fixed it and re-ran all 322 tests.

### Trust and evaluation

- **Deadline already passed:** applications closed Nov 30, so the app says so, cites PRG-02, skips the age questions it no longer needs, and points to an advisor.
- **Canary test:** marker strings typed into the advisor note and free text never appear in the model log. This proves the minors' data boundary instead of just claiming it.
- **Spec vs. code calls (entry 8):** one went to the code, one to the spec. Tests change only when requirements change.
- **Verify, don't trust "success" (entry 9):** a tool reported a write succeeded when it hadn't. Checksums caught it, and the fix went in as its own honest commit.

### Product and privacy decisions

- Code decides eligibility; the AI only explains it.
- Ask "Will you be 18 by March 1?", not the student's age.
- "No requirements listed" means "can't confirm", never "eligible".
- One allowlist function builds every model input.

### Be honest about

Early design changes (no runtime rule extraction, taps instead of open chat, spec first) came from the AI challenging my plan (entry 1). AI pushed back and I agreed.
