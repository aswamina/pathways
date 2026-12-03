"""Pathways mobile UI (Streamlit). UI only: every decision lives in pathways/ (SPEC Section 5, 9).

This file never builds model input itself (privacy.build_model_input does), never decides
eligibility (eligibility.check does), and never sends free text or the advisor note anywhere
except the local router and the local hand-off file.
"""
from __future__ import annotations

import os
from datetime import date

import streamlit as st

from pathways import eligibility as el
from pathways import matcher, model, personas, privacy, records, router
from pathways import plan as planmod
from pathways.messages import CANT_CONFIRM, DEMO_BADGE, PLAN_LABEL, advisor_offer

st.set_page_config(page_title="Pathways", page_icon="🧭", layout="centered")
st.markdown(
    """
    <style>
      .block-container {max-width: 480px; padding-top: 3.5rem; padding-bottom: 3rem;}
      [data-testid="stElementContainer"]:has(.stButton, .stFormSubmitButton) {width: 100% !important;}
      .stButton, .stFormSubmitButton, [data-testid="stTooltipHoverTarget"] {width: 100% !important;}
      .stButton button, .stFormSubmitButton button {width: 100% !important; min-height: 3rem; font-size: 1.05rem;}
      .demo-badge {background: #FFF4E5; color: #8A4B00; border-radius: 999px; padding: 0.2rem 0.75rem;
                   font-size: 0.85rem; display: inline-block; margin-bottom: 0.5rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

PROFILE = personas.load(os.environ.get("PATHWAYS_PERSONA", "dani"))
TODAY = date.fromisoformat(os.environ["PATHWAYS_TODAY"]) if os.environ.get("PATHWAYS_TODAY") else date.today()
MATCHED = matcher.matched_program_ids(PROFILE)

ss = st.session_state
for key, default in {
    "screen": "welcome", "intent": None, "check_id": None, "answers": {}, "q_index": 0,
    "results": {}, "open_questions": [], "advisor_requested": False, "model_cache": {},
    "last_answer": None, "plan_saved": False,
}.items():
    ss.setdefault(key, default)


# ---------- helpers ----------

def go(screen: str, **state) -> None:
    ss.screen = screen
    for k, v in state.items():
        ss[k] = v


def badge() -> None:
    st.markdown(f"<span class='demo-badge'>🧪 {DEMO_BADGE}</span>", unsafe_allow_html=True)


def back_to_menu() -> None:
    st.button("← Back to menu", on_click=go, args=("menu",), key=f"back_{ss.screen}")


def model_summary(screen: str, record_ids: list[str], intent: str | None = None) -> None:
    """Gate-built input -> guarded, logged model call. Cached so Streamlit reruns don't re-call."""
    key = (screen, tuple(record_ids), intent)
    if key not in ss.model_cache:
        payload = privacy.build_model_input(screen=screen, record_ids=record_ids, today=TODAY, intent=intent)
        ss.model_cache[key] = model.call_model(payload)
    res = ss.model_cache[key]
    st.markdown(res.text)
    note = f"Simulated AI summary ({model.MODEL_NAME})"
    if res.used_fallback:
        note += " · The AI text failed a safety check, so this is the plain record text."
    st.caption(note)


def record_card(rec: dict) -> None:
    with st.container(border=True):
        st.markdown(f"**{records.display_name(rec)}**")
        st.write(rec["source_text"])
        st.caption(records.source_tag(rec))


def lines(items: list[str]) -> None:
    for line in items:
        st.write(line)


# ---------- screens (SPEC Section 5) ----------

def welcome() -> None:
    st.title("Pathways")
    badge()
    st.markdown(f"**{PROFILE['display_label']}**")
    st.write(PROFILE["goal_text"])
    st.info("Please don't type your name or personal details. You don't need to.")
    st.button("Start", on_click=go, args=("menu",), type="primary")


def menu() -> None:
    badge()
    st.subheader("What do you want help with?")
    for intent in PROFILE["intents"]:
        st.button(intent["label"], on_click=go, args=("options",), kwargs={"intent": intent["code"]},
                  key=f"intent_{intent['code']}")
    st.button("Ask something else", on_click=go, args=("ask",), kwargs={"last_answer": None})
    st.button("Talk to an advisor", on_click=go, args=("advisor",))
    st.button("See my plan", on_click=go, args=("plan",), type="primary")


def options() -> None:
    badge()
    st.subheader("Your options")
    model_summary("options", MATCHED, ss.intent)
    for pid in MATCHED:
        rec = records.get(pid)
        record_card(rec)
        if el.has_checkable_requirements(rec):
            st.button(f"Check {rec['name']}", key=f"check_{pid}", on_click=go, args=("check",),
                      kwargs={"check_id": pid, "answers": {}, "q_index": 0})
    if any(not el.has_checkable_requirements(records.get(p)) for p in MATCHED) or PROFILE["aid_ids"]:
        st.button("More on the other programs and aid", on_click=go, args=("details",))
    st.button("See my plan", on_click=go, args=("plan",), type="primary", key="plan_from_options")
    back_to_menu()


def _answer(code: str, value: str) -> None:
    ss.answers = {**ss.answers, code: value}
    ss.q_index += 1


def check() -> None:
    badge()
    rec = records.get(ss.check_id)
    st.subheader(rec["name"])
    questions = el.questions_for(rec, TODAY)  # [] when the deadline has passed: ask nothing

    if ss.q_index < len(questions):
        q = questions[ss.q_index]
        st.caption(f"Question {ss.q_index + 1} of {len(questions)} · {records.source_tag(rec)}")
        st.markdown(f"### {q.text}")
        for label, value in (("Yes", "yes"), ("No", "no"), ("Not sure", "not_sure")):
            st.button(label, key=f"{q.code}_{value}", on_click=_answer, args=(q.code, value))
        st.caption("Your answers stay in this app. They are never sent to the AI.")
        back_to_menu()
        return

    result = el.check(rec, ss.answers, TODAY)
    ss.results = {**ss.results, rec["id"]: result}
    lines(el.render(result, rec))
    if result.status != el.MEETS:
        item = f"{rec['id']}: {result.status}"
        if item not in ss.open_questions:
            ss.open_questions = ss.open_questions + [item]
    st.button("Talk to an advisor", on_click=go, args=("advisor",), key="advisor_from_check")
    st.button("See my plan", on_click=go, args=("plan",), type="primary", key="plan_from_check")
    back_to_menu()


def details() -> None:
    badge()
    st.subheader("Other programs and aid")
    others = [p for p in MATCHED if not el.has_checkable_requirements(records.get(p))]
    if others:
        model_summary("program_details", others)
        for pid in others:
            record_card(records.get(pid))
    for aid_id in PROFILE["aid_ids"]:
        aid = records.get(aid_id)
        record_card(aid)
        st.write(f"Whether this could apply to you isn't in the records. Exact award amounts: {CANT_CONFIRM}")
    st.write(advisor_offer())
    st.button("Talk to an advisor", on_click=go, args=("advisor",), key="advisor_from_details")
    st.button("See my plan", on_click=go, args=("plan",), type="primary", key="plan_from_details")
    back_to_menu()


def ask() -> None:
    badge()
    st.subheader("Ask something else")
    st.caption("Your question is answered on this device from the records only. It is never sent to the AI. "
               "Please don't include your name or personal details.")
    with st.form("ask_form", clear_on_submit=True):
        text = st.text_input("Your question")
        submitted = st.form_submit_button("Ask")
    if submitted and text.strip():
        intent, answer = router.respond(text, PROFILE)
        ss.last_answer = answer
        if intent != "dates" and intent not in ss.open_questions:
            ss.open_questions = ss.open_questions + [intent]  # the intent code only, not the text
    if ss.last_answer:
        with st.container(border=True):
            lines(ss.last_answer)
    st.button("Talk to an advisor", on_click=go, args=("advisor",), key="advisor_from_ask")
    back_to_menu()


def advisor() -> None:
    badge()
    st.subheader("Talk to an advisor")
    st.write(advisor_offer())
    if ss.advisor_requested:
        st.success("Your advisor request is in. You'll hear back within 2 business days [ADV-01].")
    else:
        with st.form("advisor_form"):
            note = st.text_area("Note for my advisor (optional)",
                                help="Goes only to the advisor. It is never sent to the AI.")
            submitted = st.form_submit_button("Request an advisor", type="primary")
        if submitted:
            open_qs = ss.open_questions + [f"{pid}: {r.status}" for pid, r in ss.results.items()
                                           if f"{pid}: {r.status}" not in ss.open_questions]
            planmod.save_handoff(MATCHED, open_qs, note)
            ss.advisor_requested = True
            st.rerun()
    st.button("See my plan", on_click=go, args=("plan",), type="primary", key="plan_from_advisor")
    back_to_menu()


def plan() -> None:
    badge()
    st.subheader("Your plan")
    st.warning(PLAN_LABEL)
    p = planmod.build_plan(PROFILE, TODAY, ss.results, ss.advisor_requested)
    for i, item in enumerate(p.items):
        st.checkbox(f"**{item.when}:** {item.text}", key=f"plan_item_{i}")
    if st.button("Save plan", type="primary"):
        planmod.save_plan(p)
        ss.plan_saved = True
    if ss.plan_saved:
        st.success(f"Plan saved on this device. {PLAN_LABEL}")
    if not ss.advisor_requested:
        st.button("Talk to an advisor", on_click=go, args=("advisor",), key="advisor_from_plan")
    back_to_menu()


SCREENS = {"welcome": welcome, "menu": menu, "options": options, "check": check, "details": details,
           "ask": ask, "advisor": advisor, "plan": plan}
SCREENS[ss.screen]()
st.caption(f"Dates are checked against {records.format_date(TODAY.isoformat())}. "
           "Facts come only from the program records shown with each source tag.")
