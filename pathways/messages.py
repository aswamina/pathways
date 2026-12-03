"""Fixed user-facing strings shared across modules (SPEC C2, C3)."""
from __future__ import annotations

from .records import get, source_tag

CANT_CONFIRM = "I can't confirm that from the information I have."

PLAN_LABEL = "This is your plan, not an application, enrollment, or award."

DEMO_BADGE = "Demo mode: simulated AI responses."

# Phrases that would present a plan or a check as a commitment (SPEC C3).
BANNED_PHRASES = [
    "you qualify",
    "you're eligible",
    "you are eligible",
    "enrolled",
    "accepted",
    "approved",
    "awarded",
    "guaranteed",
]


def advisor_offer() -> str:
    adv = get("ADV-01")
    return (
        "An advisor can help: advisors confirm eligibility, seats, and award amounts. "
        f"Response {adv['response_time_text']} {source_tag(adv)}."
    )
