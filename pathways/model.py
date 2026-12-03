"""Model wrapper: the only path to the model; every call is logged (SPEC C6, C7).

The default model is an offline, deterministic mock labeled "mock-v1". It only
rephrases public record facts it receives from privacy.build_model_input().
"""
from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from . import guard
from .records import display_name, source_tag

MODEL_NAME = "mock-v1"
DEFAULT_LOG = Path(__file__).resolve().parent.parent / "logs" / "model_calls.jsonl"


def log_path() -> Path:
    return Path(os.environ.get("PATHWAYS_LOG_PATH", DEFAULT_LOG))


def _append_run_log(entry: dict, shown: str) -> None:
    """Human-readable log of every model call in a run (submission's model-calls.log).

    Enabled by PATHWAYS_RUN_LOG (test.sh sets it). Written in addition to the JSONL log,
    so per-test temp logs don't hide calls from the run-wide record.
    """
    run_log = os.environ.get("PATHWAYS_RUN_LOG")
    if not run_log:
        return
    status = "PASS" if entry["guard_passed"] else "FAIL " + ", ".join(entry["guard_reasons"])
    block = (
        f"=== CALL {entry['call_id']} | {entry['timestamp']} | model={entry['model']} | guard={status}\n"
        "--- SENT TO MODEL (exact payload, JSON) ---\n"
        f"{json.dumps(entry['input'], indent=2, ensure_ascii=False)}\n"
        "--- RECEIVED FROM MODEL ---\n"
        f"{entry['output']}\n"
    )
    if not entry["guard_passed"]:
        block += "--- SHOWN TO USER (guard failed: deterministic fallback) ---\n" + shown + "\n"
    with open(run_log, "a", encoding="utf-8") as f:
        f.write(block + "\n")


def _fact_line(r: dict) -> str:
    return f"{display_name(r)}: {r['source_text']} {source_tag(r)}"


def mock_model(payload: dict) -> str:
    """Simulated AI. Deterministic: same input, same output."""
    if payload["screen"] == "options":
        # Short overview; the cards below it show the full facts.
        lines = [f"{display_name(r)} {source_tag(r)}" for r in payload["records"]]
    else:
        lines = [_fact_line(r) for r in payload["records"]]
    if payload["screen"] == "options":
        intro = "Here are the options in the records that fit what you're weighing. Each card below shows the details."
        if payload.get("intent") == "before_deadline":
            intro += " The dates on each card can help you plan your next steps."
    else:  # program_details
        intro = "Here's what the records say about these programs."
    return intro + "\n" + "\n".join(f"- {line}" for line in lines)


def fallback_text(payload: dict) -> str:
    """Deterministic text built straight from the records; shown if the guard fails."""
    return "\n".join(f"- {_fact_line(r)}" for r in payload["records"])


@dataclass
class ModelResult:
    text: str
    call_id: str
    guard_passed: bool
    used_fallback: bool


def call_model(payload: dict, model_fn: Callable[[dict], str] = mock_model) -> ModelResult:
    """Call the model with a gate-built payload, guard the output, and log everything."""
    call_id = uuid.uuid4().hex[:12]
    output = model_fn(payload)
    result = guard.check(output, payload)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "call_id": call_id,
        "model": MODEL_NAME,
        "input": payload,
        "output": output,
        "guard_passed": result.passed,
        "guard_reasons": result.reasons,
    }
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    text = output if result.passed else fallback_text(payload)
    _append_run_log(entry, text)
    return ModelResult(text=text, call_id=call_id, guard_passed=result.passed, used_fallback=not result.passed)
