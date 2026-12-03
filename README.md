# Pathways: Next-Step Slice (Dani)

A small, mobile-first slice of **Pathways** that takes one person to a real next step. **Dani** is a 17-year-old high school senior torn between the Northline electrical apprenticeship and community college, who wants to know what to do before winter break. Dani finishes the flow with a **saved, dated plan**. Every fact on screen is tied to a source record, anything the data can't confirm goes to a human advisor, and nothing personal about Dani reaches the model.

- **Spec the agents built from:** [`SPEC.md`](SPEC.md)
- **How I worked with AI:** [`AI_USAGE_LOG.md`](AI_USAGE_LOG.md)

---

## Quick start

Requires **Python 3.11+** (`python3 --version`; on a Mac, `brew install python@3.12` if needed).

```bash
./run.sh      # opens the app at http://localhost:8501
./test.sh     # runs the acceptance tests (322 pass, 3 skipped)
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

**322 automated tests pass (3 skipped).** They were written by a **separate AI session that saw only `SPEC.md` and the data files, never the code**, so the AI that built the app wasn't grading its own work. Each test is named for the acceptance criterion it proves (AC-1 to AC-14 in the spec). Judgment calls the test writer made are in [`tests/AMBIGUITIES.md`](tests/AMBIGUITIES.md).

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

## Why CampusEvolve

Building this slice made the problem concrete for me. Dani missed the Northline apprenticeship deadline by two days, and what they needed isn't more information. They needed to know what's still open, what to do before winter break, and when a human will help. Marcus needs a paying credential in six months, at night, and doesn't know which aid applies. Getting each of them to a real, dated next step is a product I want to build, that show possibilities and provided guidance through the process.

I ran Maps Services at Mapbox, where the hard problem was keeping data fresh, correct and trustworthy at scale. We served 115 billion requests/week. Pathways has a similar problem with higher stakes: a stale deadline or a wrong eligibility answer sends a student down the wrong path. The patterns carry over directly: freshness tracking, evaluation as a release gate, and designing so sensitive data never enters places it can't be governed.

I'd measure success by outcomes, not engagement: the share of users who leave with a dated next step, deadlines met, and how quickly advisor hand-offs are resolved. I want to build the team and the evaluation-first engineering culture that let a state put this in front of thousands of students and trust it.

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
```

## How I used AI

This was built with AI coding agents, driven by a spec. One Claude session helped me plan, drafted the spec and records, and built the code. A second, separate session wrote the tests from the spec alone. I reviewed each output against the spec and the challenge, and redirected where it fell short. The clearest example: the first build hardcoded Dani's program IDs into the core, so I had it move persona details into a profile file and update the spec first. The full record, including what the AI got wrong, is in [`AI_USAGE_LOG.md`](AI_USAGE_LOG.md).
