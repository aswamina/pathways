# Pathways: Next-Step Slice (Dani)

A small, mobile-first slice of **Pathways** that takes one person to a real next step, built with AI coding agents from a written spec.

- **Run:** `./run.sh`  ·  **Test:** `./test.sh`  (Python 3.11+, no API key or paid service; see [Quick start](#quick-start))
- **Agent spec:** [`SPEC.md`](SPEC.md)  ·  **Model-call log from the test run:** [`model-calls.log`](model-calls.log)  ·  **Full AI log:** [`AI_USAGE_LOG.md`](AI_USAGE_LOG.md)

---

## Section A: Build summary

**Who it serves and the next step.** Dani, a 17-year-old senior choosing between the Northline electrical apprenticeship and community college before winter break. The flow ends on a saved, dated plan. Northline applications closed Nov 30, so the plan says to ask an advisor about the next intake, compare Cascade's IT Support and Medical Assistant certificates (both start Jan 6, 2027), and ask whether the Evergreen grant could apply. Every step cites its source record.

**Real vs. mocked.** Real: the records, eligibility rules, privacy gate, output guard, question routing, plan builder and model-call log. Mocked: the model (a deterministic mock, labeled "mock-v1" in the app and log), plus advisor hand-offs and saved plans, which are local JSON files.

**Biggest trade-off.** I spent the time on trust, not breadth: one persona, taps instead of open chat, and code, not the model, deciding eligibility. Dani's answers never reach the model, but the model adds little beyond friendly wording.

**What the checks prove.** Grounding: every fact traces to a record, and the guard blocks invented programs, dates, amounts and promises. Honest unknowns: seats, exact aid and "do I qualify?" always go to an advisor. The minors' boundary: canary values pushed through every input never appear in model-calls.log. **What they'd miss:** a false claim built from valid parts, like "the Medical Assistant Certificate has evening classes [PRG-01]". The name, tag and dates are all real, so the guard passes it.

**The other persona.** Marcus is a new profile file, not new code: community college and workforce training, filtered to evening and six months or less. The matcher returns IT Support and CDL training, and because CDL's record links to dislocated-worker funds, his plan notes they require a layoff notice.

---

## Section B: AI Usage Log

Tools: **Claude, session A** (planning, spec, records, build) and **Claude, session B** (a separate session that wrote the tests from the spec alone, never seeing the code). I reviewed every output against the spec and the challenge, and made the final calls. The full, timestamped log, including what I accepted without change, is in [`AI_USAGE_LOG.md`](AI_USAGE_LOG.md).

**1. Records from the challenge table**
- *Asked:* turn the synthetic data table into structured records the code can check.
- *Got:* 8 records with fields broken out and the original text kept verbatim.
- *Changed:* I checked every field against the source table and made sure facts the table doesn't state are `null` (unknown), not `false`. For example, the table never says the college certificates are unpaid, so the app must never imply it.

**2. Persona logic hardcoded in the core (rejected)**
- *Asked:* build the core logic from the spec.
- *Got:* working code, but with Dani's program IDs hardcoded into the matcher, the eligibility check and the plan.
- *Rejected:* I sent it back. Spec updated first, then Dani moved into a profile file (`data/personas/dani.json`), and eligibility became driven by record fields. A new student group is now new data, not new code, which is what a statewide rollout with many user groups needs. A test now enforces that the core contains no persona names or program IDs.

**3. Safety-filter bypass found by an independent test writer (rejected)**
- *Asked:* in a fresh session that could see only the spec and data, write acceptance tests. I didn't want the AI that wrote the code grading its own work.
- *Got:* 322 tests, 7 failing. The most serious: the output guard blocked "you're eligible" but let "You’re eligible", with a curly apostrophe, through to the user. Models produce curly quotes all the time.
- *Changed:* kept the tests strict, had the guard normalize quotes, spacing and case before checking, and re-ran the suite.

**4. Spec vs. code disagreements (my call each time)**
- *Asked:* triage the remaining failures.
- *Got:* two places where code and spec disagreed.
- *Decided:* one went to the code (the "appears to meet requirements" sentence keeps its source tag, which is better grounding), so I updated the spec and the one affected test with a comment. The other went to the spec (undated plan steps use Dani's own "Before winter break"). My rule: a test changes only when the spec changes, never just to make a failure pass.

---

## Why CampusEvolve

Building this slice made the problem concrete for me. Dani missed the Northline apprenticeship deadline by two days, and what they needed isn't more information. They needed to know what's still open, what to do before winter break, and when a human will help. Marcus needs a paying credential in six months, at night, and doesn't know which aid applies. Getting each of them to a real, dated next step is a product I want to build, that show possibilities and provided guidance through the process.

I ran Maps Services at Mapbox, where the hard problem was keeping data fresh, correct and trustworthy at scale. We served 115 billion requests/week. Pathways has a similar problem with higher stakes: a stale deadline or a wrong eligibility answer sends a student down the wrong path. The patterns carry over directly: freshness tracking, evaluation as a release gate, and designing so sensitive data never enters places it can't be governed.

I'd measure success by outcomes, not engagement: the share of users who leave with a dated next step, deadlines met, and how quickly advisor hand-offs are resolved. I want to build the team and the evaluation-first engineering culture that let a state put this in front of thousands of students and trust it.

---

# Technical details

## Quick start

Requires **Python 3.11+** (`python3 --version`; on a Mac, `brew install python@3.12` if needed).

```bash
./run.sh      # opens the app at http://localhost:8501
./test.sh     # runs the acceptance tests: prints PASS/FAIL per acceptance criterion
              # and writes model-calls.log (every model call: exact payload sent + reply)
```

The first run creates `.venv` and installs Streamlit and pytest, so it **needs internet once**. After that the app makes **no network calls**: the model is a local mock and Streamlit's usage telemetry is turned off in `.streamlit/config.toml`. There are no accounts, databases or paid services.

**Pin "today" to see both paths.** All date logic uses an injected date:

```bash
./run.sh                               # today: Northline applications have closed (Nov 30, 2026)
PATHWAYS_TODAY=2026-11-15 ./run.sh     # before the deadline: the age and diploma questions appear
```

To see it as a phone would, open Chrome DevTools (Cmd+Option+I), then the device toolbar (Cmd+Shift+M).

---

## What Dani sees

1. **Welcome.** What Pathways does, a **"Demo mode: simulated AI responses."** badge, and "Please don't type your name or personal details."
2. **What do you want help with?** Taps, not typing: _Apprenticeship or community college?_, _What can I do before winter break?_, _Ask something else_, _Talk to an advisor_.
3. **Your options.** Northline Apprenticeship (PRG-02), Cascade Medical Assistant (PRG-01) and IT Support (PRG-04) certificates. Every card shows its source tag, e.g. `[PRG-02 · checked Oct 20, 2026]`.
4. **Apprenticeship check.** The deadline is checked first. After Nov 30 the app says applications have closed, asks nothing else, and points to an advisor for the next intake. Before the deadline, it asks _"Will you be 18 by Mar 1, 2027?"_ and _"Will you have your diploma or GED by Mar 1, 2027?"_ (Yes / No / Not sure).
5. **Ask something else.** Answered on the device from the records only. Seats, exact aid amounts and "do I qualify?" always get "I can't confirm that" plus the advisor.
6. **Talk to an advisor (ADV-01).** An optional note for the advisor goes into a local hand-off file, never to the model.
7. **Your plan.** A dated, source-tagged checklist labeled **"This is your plan, not an application, enrollment, or award."** Saved locally.

---

## How it works

```
records.jsonl ─► matcher ─► eligibility ─► privacy gate ─► model (mock) ─► output guard ─► screen
 (only facts)   (profile)   (code, not AI)  (allowlist)    (every call logged)  (checks before display)
                     ▲
           data/personas/dani.json   (Dani is input data; the core has no persona logic)
```

The model has a small job: it turns already-decided, **public** record facts into friendly text. It never decides eligibility and never sees anything about the user.

### Where the key decisions live

| Decision                                                  | Where                                                      |
| --------------------------------------------------------- | ---------------------------------------------------------- |
| The only source of facts, with source tags                | `pathways/records.py`, `data/records.jsonl`                |
| Which programs fit Dani                                   | `pathways/matcher.py`, driven by `data/personas/dani.json` |
| Eligibility (deadline first; "nothing listed" ≠ eligible) | `pathways/eligibility.py` → `check()`                      |
| What may reach the model (allowlist)                      | `pathways/privacy.py` → `build_model_input()`              |
| Every model call logged; mock clearly labeled             | `pathways/model.py` → `call_model()`                       |
| Nothing ungrounded or promissory is shown                 | `pathways/guard.py` → `check()`                            |
| Unknown questions → "can't confirm" + advisor             | `pathways/router.py` → `respond()`                         |
| The next step, never presented as an application          | `pathways/plan.py` → `build_plan()`                        |
| Screens (UI only, no business logic)                      | `app.py`                                                   |

---

## How the checks prove it works

**`./test.sh` runs 322 automated checks (3 skipped) and prints a PASS/FAIL line for each acceptance criterion, then `RESULT: PASS`.** They were written by a **separate AI session that saw only `SPEC.md` and the data files, never the code**, so the AI that built the app wasn't grading its own work. Each test is named for the acceptance criterion it proves (AC-1 to AC-14 in the spec). Judgment calls the test writer made are in [`tests/AMBIGUITIES.md`](tests/AMBIGUITIES.md).

| Constraint                | How it's proven                                                                                                                                                                                                                                                                                                 |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Grounded or silent**    | All 8 records are checked against the original challenge table, not against themselves. Every rendered line, plan item and model output carries a valid source tag, and its dates and amounts come from the cited records.                                                                                      |
| **Output guard**          | 9 kinds of bad model output (invented program, unknown date, unknown amount, missing tag) plus every banned phrase. Each is checked three ways: the guard fails, the user sees the plain-record fallback, and the log records `guard_passed: false`.                                                            |
| **Honest unknowns**       | Seats, exact aid, "do I qualify?" and unmatched questions all return "I can't confirm that" plus the ADV-01 offer. No commitment words ("you qualify", "enrolled", "approved", "guaranteed"…) appear anywhere.                                                                                                  |
| **Minors' data boundary** | Canary values (`NOTE-CANARY-7731`, `FREETEXT-CANARY-4410`, a name, the age and diploma answers) are pushed through every input path: extra arguments, a fake record, free text, the advisor note, a tampered profile. A full scripted session runs, then the test asserts none of them appear in the model log. |
| **Eligibility**           | Deadline boundary (Nov 30 vs Dec 1), "does not meet" beats "can't confirm", invalid answers rejected, questions generated from record fields.                                                                                                                                                                   |
| **Persona-agnostic core** | No module in `pathways/` contains a persona name or program/aid ID, and a different profile changes the matched programs with no code change.                                                                                                                                                                   |

**Skipped (3):** the on-screen parts of AC-2 and AC-11 and the `run.sh` check (AC-12). They were added as placeholders before the UI existed. The UI was then verified with a scripted click-through of the whole flow on both dates (Streamlit's built-in `AppTest`): the canaries typed into the real screens never reached the model log. `run.sh` and `test.sh` were also run from a clean checkout.

### Check it yourself

After `./test.sh`, open `model-calls.log`: the exact payload sent to the model and what came back, for all ~150 calls in the run. Calls marked `guard=FAIL` are deliberate bad outputs injected by the guard tests, and each one shows the fallback the user saw instead. After clicking through the app:

```bash
cat logs/model_calls.jsonl      # every call: timestamp, model "mock-v1", exact input, output, guard result
ls handoffs/ plans/             # advisor hand-off packets and saved plans
```

Type something distinctive into the advisor note, then `grep -c "<your text>" logs/model_calls.jsonl` prints `0`. Each log entry's `input` contains only `screen`, `intent`, `records` (public program facts) and `today`.

---

## Decisions and trade-offs

- **Eligibility is code, and the model only explains.** Eligibility is a rule, so it should give the same answer every time and be testable. It also means age-related answers never need to reach the model.
- **Ask the minimum about a minor.** _"Will you be 18 by Mar 1, 2027?"_ rather than a birthdate. The app never asks for a name.
- **Deadline first.** If applications have closed, the app doesn't ask questions whose answers can't change the outcome.
- **"Appears to meet the listed requirements", never "eligible".** The challenge treats a specific person's eligibility as unknown, so an advisor confirms.
- **Unknown is `null`, not `false`.** The records never say the college certificates are unpaid, so the app never implies it.
- **Allowlist, not blocklist.** The privacy gate takes record IDs and looks the records up itself, so nothing can be smuggled into model input inside a "record".
- **Taps over free text.** Free text from a minor is where personal details leak, so the one text box is answered on the device and never reaches the model.

### Known limitations

- The model is a deterministic mock. Swapping in a real or local model means replacing `mock_model`, and the gate, guard and log stay the same.
- The guard's "invented name" check is a pattern match on capitalized names ending in words like _College_ or _Institute_. It's a useful net, not proof.
- The record says a diploma or GED is required but not _by when_. The app asks "by Mar 1, 2027", which is an interpretation, and the result screen says the record doesn't specify timing.
- Hand-offs and plans are local JSON files standing in for real advisor and case-management systems.

---

## Taking it to ~100,000 users

**Cost and scale.** Model input never contains personal data, so model output depends only on public records and the screen. That makes summaries **cacheable per record set**, and model cost stays roughly flat as users grow. The app tier is stateless and scales horizontally behind a load balancer. Session state lives client-side or in a short-lived session store.

**Program data.** Move records into a managed store with version history and an owner per record. Track `last_checked` freshness and alert when a record goes stale. Give program staff an admin tool so they can update facts without code changes, with every change reviewed and logged. New student groups are new persona profiles, not new code.

**Real model, same boundary.** The privacy gate stays the only path to the model and is enforced server-side. Use a provider under a contract with zero data retention and no training on our data, hosted in-region. The output guard and fallback stay in front of every response.

**Protecting minors' data.**

- **Collect less.** No names in the guidance flow. Where districts need sign-in, use their SSO with a pseudonymous ID. Directory data (names, schools) goes in a separate, encrypted store that the guidance service and the model can't reach.
- **Advisor notes** go straight into the district's advisor system, encrypted, with access logged. They never touch model infrastructure.
- **Logs** keep only what the gate allows (public record IDs and screen codes), with defined retention and role-based access. Run automated scans for PII patterns as a monitored safety net.
- **Compliance.** Sign data-processing agreements with each district and state. Align with FERPA and state student-privacy laws, and handle parental consent where a state requires it. Plan for the possibility that some users are under 13.

**Keep the eval harness as a release gate.** The acceptance suite (grounding, unknowns, canaries) runs in CI on every change. The red-team set grows from real pilot questions. In production, monitor guard-failure rate, can't-confirm rate and advisor hand-off volume. A 2-business-day advisor promise across thousands of students is a staffing commitment, so measure hand-off volume before scaling.

---

## Repo layout

```
app.py                  Streamlit UI (screens only)
pathways/               core logic: records, personas, matcher, eligibility, privacy,
                        model, guard, router, plan, messages
data/records.jsonl      the 8 synthetic records (human-verified against the challenge table)
data/personas/dani.json Dani's profile: goals and time frame, no personal data
tests/                  independent acceptance tests + AMBIGUITIES.md
SPEC.md                 the agent spec: outcome, constraints, interfaces, acceptance criteria
TEST_AGENT_PROMPT.md    the prompt given to the independent test-writing session
AI_USAGE_LOG.md         how I directed, questioned and corrected the AI
run.sh / test.sh        one-command run and test
pytest_ac_report.py     prints the per-criterion PASS/FAIL summary for test.sh
model-calls.log         every model call from the last ./test.sh run
```
