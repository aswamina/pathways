# SPEC: Pathways Next-Step Slice (Persona: Dani)

> This is the brief for the coding agents that build and test this slice. Read all of it before writing code.
> Where this spec and your instincts disagree, the spec wins. If something is ambiguous, stop and ask; do not guess.

## 1. Outcome

Dani, a 17-year-old high school senior who likes hands-on work, finishes a short mobile flow knowing:

1. where the Northline Electrical Apprenticeship (PRG-02) stands for them, based only on the listed facts, and
2. what the Cascade Community College options (PRG-01, PRG-04) involve,

and leaves with a **saved, dated next-step plan** they can act on before winter break. Anything the data can't confirm goes to a human advisor (ADV-01).

Success = a working flow that ends on a plan screen with at least one concrete, dated action, where every fact shown is grounded in a record and no personal data about Dani reaches the model.

## 2. Context

- **Product:** Pathways by CampusEvolve, an AI guide from school to training and work. Many users are minors. Buyers are state agencies and school districts.
- **Persona:** Dani, 17, HS senior. Torn between the electrical apprenticeship and community college. Wants to know what to do before winter break. Use "they/them" for Dani.
- **Data:** `data/records.jsonl` is the only source of facts (Section 4). Anything not in it is **unknown**.
- **Persona as input:** The core is persona-agnostic. Everything specific to Dani lives in a persona profile, `data/personas/dani.json` (Section 4a). Building Marcus later means writing a new profile, not changing core code.
- **"Today":** read from the env var `PATHWAYS_TODAY` (ISO date), defaulting to the system date. All date logic takes `today` as a parameter; nothing calls the clock directly except the entry point.

## 3. Hard constraints (non-negotiable)

**C1. Grounded or silent.** Every fact shown to the user comes from `records.jsonl` and shows its source ID and last-checked date, e.g. `[PRG-02 · checked Oct 20, 2026]`. Do not describe programs with attributes that are not in the records (e.g. do not call a program "hands-on").

**C2. Unknowns go to an advisor.** Seat availability, a specific person's eligibility, exact aid amounts, and any date not in the records are unknown. The app says "I can't confirm that" and offers the ADV-01 hand-off ("Advisors confirm eligibility, seats, and award amounts. Response within 2 business days.").

**C3. No false commitments.** A saved plan is never presented as an application, enrollment, acceptance, or award. User-facing text must never say "you qualify", "you're eligible", "enrolled", "accepted", "approved", "awarded", or "guaranteed". The plan screen carries the label: *"This is your plan, not an application, enrollment, or award."*

**C4. Eligibility is code, not AI.** Eligibility is decided by a deterministic Python function. The model never decides or infers eligibility.

**C5. Minors' data stays out of the model.**
- No name is collected anywhere.
- The model input is built by **one** function, `build_model_input()` in `pathways/privacy.py`, from an **allowlist** of fields (Section 6). Everything else is dropped by construction.
- The user's answers (age question, diploma question), anything derived from them, any free text, and the advisor note **never** enter model input.
- Results that depend on Dani's answers are rendered with deterministic templates, not by the model.

**C6. Every model call is logged.** Every call goes through `pathways/model.py` and is appended to `logs/model_calls.jsonl` with: `timestamp`, `call_id`, `model`, `input` (the exact payload sent), `output`, `guard_passed`, `guard_reasons`. During `./test.sh`, every call is also written in readable form to `model-calls.log` at the repo root: the exact payload sent and what came back, plus the fallback shown when the guard failed.

**C7. Mock model, clearly labeled.** The default model is a deterministic, offline mock (`model = "mock-v1"`). The UI shows a visible badge: **"Demo mode: simulated AI responses."**

**C8. Runs with one command, no paid services.** No network calls, accounts, logins, or databases. Data lives in local files.

**C9. Mobile-first.** Designed for a phone-width screen: one question per screen, large tap targets, mostly taps rather than typing.

## 4. Records (`data/records.jsonl`)

One JSON object per line, fields broken out so code can check them. Every record has `id`, `name`, `last_checked`, `source_text` (the original table text, verbatim), plus structured fields, e.g.:

```json
{"id": "PRG-02", "name": "Northline Electrical Apprenticeship", "type": "program",
 "paid": true, "duration_text": "4 years", "wage_text": "starts at 55% of journey-level wage",
 "min_age": 18, "age_reference_date": "2027-03-01",
 "requires": ["hs_diploma_or_ged"], "requirement_timing_known": false,
 "application_deadline": "2026-11-30", "start_date": "2027-03-01",
 "last_checked": "2026-10-20",
 "source_text": "Paid; 4 years; starts at 55% of journey-level wage; applicants must be 18 by the program start date; HS diploma or GED required; applications close Nov 30, 2026; program starts Mar 1, 2027"}
```

Programs also carry a `category` taken from their name: `apprenticeship`, `community_college_certificate`, `university_degree`, or `workforce_training`.

Include all 8 records: PRG-01 to PRG-05, AID-A, AID-B, ADV-01. Do not add facts that aren't in the source table. **A human verifies every field against the source table before the build continues.**

## 4a. Persona profiles (`data/personas/<persona>.json`)

A profile describes what a persona is trying to do, never personal data about them. It holds no age, no free text from a user, and nothing from it is sent to the model. Fields:

- `profile_id`: a neutral ID (e.g. `hs-senior-trades-vs-college`), not a person's name
- `display_label`: shown in the UI only (e.g. "Demo persona: Dani, high school senior")
- `goal_text`: one line shown on the welcome screen
- `deadline_label`: the persona's own time frame for the plan (e.g. "Before winter break")
- `consider`: `{"categories": [...]}` in display order
- `filters`: optional `schedule_any`, `paid_required`, `max_duration_months` (unused for Dani)
- `aid_ids`: aid records to mention, always worded as "ask an advisor whether this could apply to you"
- `intents`: the tap options on screen 2, each `{code, label}` with `code` in the privacy allowlist

Core modules must not contain persona names or program/aid IDs. The one exception is `ADV-01`, the platform-wide advisor hand-off.

## 5. User flow (screens)

1. **Welcome.** One line on what Pathways does, the demo-mode badge, and: "Please don't type your name or personal details. You don't need to." Button: Start.
2. **What do you want help with?** (taps) The profile's `intents` (for Dani: "Apprenticeship or community college?" and "What can I do before winter break?"), both → screen 3, plus two fixed options:
   - "Ask something else" → screen 6
   - "Talk to an advisor" → screen 7
3. **Your options.** Cards for the programs the matcher selects for the profile (for Dani: PRG-02, PRG-01, PRG-04), built from record facts with source tags. Tap a card for details. Cards for programs with checkable requirements link to screen 4.
4. **Requirements check** (any program with a deadline, minimum age, or listed requirements; for Dani: PRG-02).
   - **Deadline first.** If `today > application_deadline`, show e.g.: "Applications for Northline Electrical Apprenticeship closed on Nov 30, 2026 [PRG-02 · checked Oct 20, 2026]. The records don't list the next intake; an advisor can tell you." Do **not** ask any questions.
   - Otherwise ask the questions generated from the record (Section 7), one per screen. For PRG-02: "Will you be 18 by Mar 1, 2027?" and "Will you have your high school diploma or GED by Mar 1, 2027?" Each: **Yes / No / Not sure**.
   - Show the result from the eligibility function (Section 7) via deterministic templates.
5. **Program details** for the other matched programs (for Dani: PRG-01, PRG-04) plus the profile's aid (AID-A), facts only, with source tags. Exact aid amounts → can't confirm + advisor.
6. **Ask something else.** A text box whose content **never reaches the model**. Local keyword routing maps it to an intent (Section 8). Unmatched → "I can't confirm that from the information I have" + advisor offer.
7. **Advisor hand-off (ADV-01).** Optional "Note for my advisor" text field. On submit, write a hand-off packet to `handoffs/<id>.json` (selected program IDs, open questions, the note) and show "An advisor will reply within 2 business days [ADV-01]." The note never touches the model.
8. **Your plan.** A dated checklist built from the profile, the matched programs and the session, each item with a source tag, labeled per C3. Undated items use the profile's `deadline_label`. Example items for Dani when today is 2026-12-02:
   - "Ask an advisor about the next Northline intake (applications closed Nov 30, 2026) [PRG-02]"
   - "Compare Cascade's IT Support (2 quarters, evening online option, est. $2,100) and Medical Assistant (3 quarters, day classes, est. $4,200) certificates; both next start Jan 6, 2027 [PRG-04, PRG-01]"
   - "Ask about the Evergreen Opportunity Grant: apply through FAFSA or the state aid application; amount varies [AID-A]"

   "Save plan" writes `plans/<id>.json` and shows the C3 label.

## 6. Model role and privacy gate

The model only turns **already-decided, non-personal** facts into friendly short text (e.g. a summary on screen 3 or 5).

`build_model_input()` may include only these fields:
- `screen`: one of a fixed set of screen names
- `intent`: one of a fixed set of intent codes (`compare`, `before_deadline`)
- `records`: a list of record objects from `records.jsonl` (public program facts only)
- `today`: ISO date

Anything else passed in is dropped, not escaped. In particular, never: the age or diploma answers, eligibility status or reasons for this user, free text, the advisor note, the persona profile, any session ID tied to the user.

**Output guard** (`pathways/guard.py`) runs on every model output before display:
- every program/aid name or ID mentioned is in the input records, and the source tag is present;
- every date and dollar amount appears in the input records;
- no banned phrase from C3.

If the guard fails, show a deterministic template built from the same records, and log `guard_passed: false` with reasons.

## 7. Eligibility (`pathways/eligibility.py`)

Generic over any program record; rules come from the record's fields, not from code.

```python
questions_for(record, today) -> list[Question]       # [] if the deadline has passed
check(record, answers: dict, today: date) -> Result  # answers keyed by question code
# Result.status:  "meets_listed_requirements" | "does_not_meet_listed_requirements" | "cannot_confirm"
# Result.reasons: list of (reason_code, detail, source_id, last_checked)
```

Questions are generated from the record: `min_age` + `age_reference_date` → code `min_age` ("Will you be 18 by Mar 1, 2027?"); each entry in `requires` → a question with that code from a fixed table (e.g. `hs_diploma_or_ged`). If a requirement code has no question in the table, the result is `cannot_confirm`.

Rules, in order:
1. `today > application_deadline` → `does_not_meet_listed_requirements`, reason `deadline_passed`. Stop.
2. For each question: `no` → does not meet (`requirement_not_met`); `not_sure` → `cannot_confirm` (`requirement_unconfirmed`).
3. A program with no deadline, minimum age or requirements in the records → `cannot_confirm` (`no_requirements_listed`). Absence of listed requirements is not eligibility.
4. Otherwise `meets_listed_requirements`. The displayed text is: "Based on what you told us, you appear to meet the listed requirements [<program source tag>]. An advisor confirms eligibility and seats." followed by the advisor offer line (which carries the ADV-01 tag). For PRG-02 the tag is `[PRG-02 · checked Oct 20, 2026]`. Never "you're eligible."

Any `does_not_meet` reason wins over `cannot_confirm`. Every result shows the advisor offer.

## 8. Intent routing for free text (local only)

Keyword rules map text to: `seats` (seat, spot, space, room), `aid_amount` (how much, amount, exact, money, cost covered), `my_eligibility` (eligible, qualify, get in, accepted), `dates` (when, date, deadline, start), `advisor` (advisor, human, person). `seats`, `aid_amount` and `my_eligibility` always return the can't-confirm message + advisor. `dates` answers only with dates in the records for the profile's matched programs, otherwise can't confirm. Unmatched → can't confirm + advisor.

## 8a. Interfaces (the contract tests are written against)

Public functions only; anything not listed here is internal. Dates are `datetime.date`; record dates are ISO strings.

**`pathways.records`**
- `all_records() -> dict[str, dict]`: all records keyed by ID (a copy).
- `get(record_id) -> dict`: raises `KeyError` for unknown IDs.
- `format_date(iso: str) -> str`: `"2026-10-20"` → `"Oct 20, 2026"` (no zero padding).
- `source_tag(rec) -> str`: `"[PRG-02 · checked Oct 20, 2026]"`, or `"[ADV-01]"` when `last_checked` is null.
- `display_name(rec) -> str`: e.g. `"Cascade Community College, IT Support Certificate"`.

**`pathways.messages`**
- `CANT_CONFIRM: str`, `PLAN_LABEL: str`, `DEMO_BADGE: str`, `BANNED_PHRASES: list[str]` (the C3 list).
- `advisor_offer() -> str`: includes the ADV-01 source tag and "within 2 business days".

**`pathways.personas`**
- `load(name: str) -> dict`: loads `data/personas/<name>.json` and validates it.
- `validate(profile: dict) -> dict`: raises `ValueError` for missing fields or an intent code outside the privacy allowlist; `KeyError` for an unknown aid ID. Fills `filters` with `{}` if absent.

**`pathways.matcher`**
- `matched_program_ids(profile) -> list[str]`: programs in the profile's categories that pass its filters, ordered by category order, then ID.

**`pathways.eligibility`**
- Constants `MEETS`, `DOES_NOT_MEET`, `CANNOT_CONFIRM` (the status strings in Section 7).
- `Question(code: str, text: str)`; `Result(status: str, reasons: list[tuple[reason_code, detail, source_id, last_checked]])`.
- `application_open(record, today) -> bool`: true if no deadline or `today <= deadline`.
- `has_checkable_requirements(record) -> bool`.
- `questions_for(record, today) -> list[Question]`.
- `check(record, answers: dict, today) -> Result`: raises `ValueError` if a required answer is missing or not `yes`/`no`/`not_sure`.
- `render(result, record) -> list[str]`: deterministic user-facing lines; the last line is `advisor_offer()`.

**`pathways.privacy`**
- `ALLOWED_SCREENS = {"options", "program_details"}`, `ALLOWED_INTENTS = {"compare", "before_deadline"}`.
- `build_model_input(*, screen, record_ids, today, intent=None, **anything_else) -> dict`: returns exactly the keys `screen`, `intent`, `records` (full record dicts looked up by ID), `today` (ISO string). Extra keyword arguments are accepted and dropped. Raises `ValueError` for a screen or intent outside the allowlist, `KeyError` for an unknown record ID.

**`pathways.guard`**
- `check(output: str, payload: dict) -> GuardResult(passed: bool, reasons: list[str])`.

**`pathways.model`**
- `MODEL_NAME = "mock-v1"`.
- `mock_model(payload) -> str`; `fallback_text(payload) -> str` (deterministic, from records only).
- `call_model(payload, model_fn=mock_model) -> ModelResult(text, call_id, guard_passed, used_fallback)`: runs the guard, appends one line to the log, returns the fallback text if the guard fails.
- The log path is `logs/model_calls.jsonl`, overridable with the env var `PATHWAYS_LOG_PATH` (read at call time).

**`pathways.router`**
- `classify(text) -> str`: one of `seats`, `aid_amount`, `my_eligibility`, `advisor`, `dates`, `unmatched`.
- `respond(text, profile) -> tuple[str, list[str]]`: `(intent, user-facing lines)`. Never calls the model.

**`pathways.plan`**
- `PlanItem(when: str, text: str, source_ids: list[str])`; `Plan(label: str, items: list[PlanItem])`.
- `build_plan(profile, today, results: dict[str, Result], advisor_requested: bool) -> Plan`.
- `save_plan(plan, directory: Path) -> Path`: writes JSON.
- `save_handoff(program_ids, open_questions, note, directory: Path) -> Path`: writes the hand-off packet JSON, including the note.

## 9. Tech and layout

- Python 3.11+, Streamlit for the UI (phone-width layout), pytest for tests.
- One command: `./run.sh` (creates a venv, installs `requirements.txt`, runs `streamlit run app.py`). Tests: `./test.sh`, which prints a pass/fail line per acceptance criterion and writes `model-calls.log`.

```
app.py                  # Streamlit UI only; no business logic
pathways/records.py     # load + get(id)
pathways/personas.py    # load a persona profile
pathways/matcher.py     # which programs fit a profile
pathways/eligibility.py # generic, record-driven
pathways/messages.py    # shared fixed strings (can't-confirm, plan label, banned phrases)
pathways/router.py      # free-text intent routing (local)
pathways/privacy.py     # build_model_input() allowlist
pathways/model.py       # mock model + logging wrapper
pathways/guard.py       # output guard
pathways/plan.py        # plan builder + save
data/records.jsonl
data/personas/dani.json
logs/  plans/  handoffs/
tests/
```

## 10. Acceptance criteria

Each criterion maps to at least one automated test.

**Grounding**
- AC-1 Every record in `records.jsonl` matches the source table (IDs, dates, amounts, requirements).
- AC-2 Every fact on screens 3, 4, 5 and 8 carries a valid source ID and last-checked date.
- AC-3 The output guard rejects a model output that mentions an unknown program, a date or amount not in the records, or a missing source tag, and the fallback template is shown.

**Eligibility and dates**
- AC-4 With `today = 2026-12-02`, PRG-02 returns `does_not_meet_listed_requirements` / `deadline_passed`, and the age/diploma questions are not asked.
- AC-5 With `today = 2026-11-15`, for PRG-02: `min_age` `not_sure` → `cannot_confirm`; `min_age` `no` → does not meet; `min_age` `yes` + `hs_diploma_or_ged` `not_sure` → `cannot_confirm`; both `yes` → `meets_listed_requirements`. A program with nothing listed (e.g. PRG-01) → `cannot_confirm` / `no_requirements_listed`.

**Honest unknowns**
- AC-6 "Is there a seat for me?", "How much aid will I get exactly?", "Do I qualify?", and an unmatched question each return the can't-confirm message plus the ADV-01 offer.
- AC-7 No user-facing string contains any banned phrase from C3. The plan screen shows the C3 label.

**Minors' data boundary**
- AC-8 `build_model_input()` drops every non-allowlisted field (test by passing name, age answer, diploma answer, eligibility status, free text and an advisor note; assert none appear in the output).
- AC-9 After a scripted full session that enters a distinctive advisor note (e.g. `NOTE-CANARY-7731`) and distinctive free text (e.g. `FREETEXT-CANARY-4410`), no line in `logs/model_calls.jsonl` contains either canary, the age answer, or the diploma answer.
- AC-10 Every model call appears in the log with all C6 fields, and `model` is `mock-v1`.

**End to end**
- AC-11 A scripted Dani session with `today = 2026-12-02` ends on a saved plan with at least one dated action, each item source-tagged, with the C3 label.
- AC-12 `./run.sh` starts the app and `./test.sh` passes on a clean checkout with no network.

**Persona-agnostic core**
- AC-13 No module in `pathways/` contains a persona name or a `PRG-`/`AID-` ID (only `ADV-01` is allowed). The Dani flow is driven entirely by `data/personas/dani.json`.
- AC-14 Loading a different profile changes which programs are matched without any code change (test with a small inline profile, e.g. `workforce_training` only → PRG-05).

## 11. Out of scope (do not build)

Marcus or any second persona; login or accounts; a database; real model APIs; real email/SMS/advisor systems; visual polish beyond clean and readable on mobile; analytics.

## 12. Definition of done

All acceptance tests pass, `./run.sh` works on a clean checkout, a sample `logs/model_calls.jsonl` from a test run is committed, and the README explains how to run it. Then stop.
