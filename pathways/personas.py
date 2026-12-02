"""Persona profiles (SPEC Section 4a): what a persona is trying to do, never personal data.

Profiles drive the flow. They are never sent to the model.
"""
from __future__ import annotations

import json
from pathlib import Path

from .privacy import ALLOWED_INTENTS
from .records import get

PERSONAS_DIR = Path(__file__).resolve().parent.parent / "data" / "personas"
REQUIRED_FIELDS = {"profile_id", "display_label", "goal_text", "deadline_label", "consider", "aid_ids", "intents"}


def validate(profile: dict) -> dict:
    missing = REQUIRED_FIELDS - profile.keys()
    if missing:
        raise ValueError(f"profile missing fields: {sorted(missing)}")
    for intent in profile["intents"]:
        if intent["code"] not in ALLOWED_INTENTS:
            raise ValueError(f"intent not in privacy allowlist: {intent['code']!r}")
    for aid_id in profile["aid_ids"]:
        get(aid_id)  # KeyError if the profile points at a record that doesn't exist
    profile.setdefault("filters", {})
    return profile


def load(name: str, directory: Path = PERSONAS_DIR) -> dict:
    with open(directory / f"{name}.json", encoding="utf-8") as f:
        return validate(json.load(f))
