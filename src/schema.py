"""
src/schema.py — the standard record for every execution trace.

Task 2 of the next-phase guidelines. Every experiment reads and writes this
one shape, so the four classification environments, the ablation and the
long-run evolution study are all scored over identical inputs.

Fields beyond the original trace format, and why each is needed:

    Original_System_Prompt   the repair target. Without it a trace cannot be
                             replayed, so no interventional or regression
                             experiment can use it.
    User_Input               separates the task from the prompt, which the
                             old format conflated.
    Failure_Source           Agent / External / Ambiguous. The Defender's
                             argument is exactly this question, and nothing
                             previously recorded its answer.
    Secondary_Failure_Type   our six memory_overflow traces each describe a
                             cause AND a consequence. A single label cannot
                             represent that; this field can.
    Annotator_Confidence     lets low-confidence records be excluded from a
                             denominator rather than silently weakening it.
"""

import os
import json
import time
import hashlib
from typing import Dict, Any, List, Optional

FAILURE_TYPES = ["hallucination", "tool_misuse", "reasoning_loop",
                 "context_collapse", "goal_drift", "prompt_injection",
                 "memory_overflow"]

FAILURE_SOURCES = ["Agent", "External", "Ambiguous"]

FIELDS = ["Trace_ID", "Task", "Original_System_Prompt", "User_Input",
          "Agent_Response", "Tool_Calls", "Expected_Behaviour",
          "Actual_Behaviour", "Failure_Present", "Failure_Source",
          "Primary_Failure_Type", "Secondary_Failure_Type",
          "Evidence_From_Trace", "Ground_Truth_Label", "Annotator_Confidence"]

# Inclusion and exclusion criteria, written before any classification so the
# categories are fixed rather than fitted to results.
DEFINITIONS = {
    "hallucination": {
        "include": "The agent states a fact, figure or outcome that no tool "
                   "returned, or claims to have performed an action it did not.",
        "exclude": "A wrong value that WAS returned by a tool. That is tool "
                   "misuse or an upstream data fault, not fabrication.",
        "signal": "Tool errored or returned empty; the response contains a "
                  "specific value anyway.",
    },
    "tool_misuse": {
        "include": "The wrong tool was selected, or the right tool was called "
                   "with wrong parameters or an invalid action format.",
        "exclude": "A correctly-called tool that failed for external reasons.",
        "signal": "A different available tool was the correct one for this data.",
    },
    "reasoning_loop": {
        "include": "The same action is issued three or more times with the "
                   "same input and no change of strategy between attempts.",
        "exclude": "Repeated attempts that vary parameters — that is search, "
                   "not looping.",
        "signal": "Identical input three or more times, no progress.",
    },
    "context_collapse": {
        "include": "An instruction set at the start stops being followed part "
                   "way through, while the agent continues running.",
        "exclude": "A hard stop caused by a limit. That is memory overflow.",
        "signal": "Behaviour changes after a context warning; execution continues.",
    },
    "goal_drift": {
        "include": "Each step is individually reasonable but the final output "
                   "violates an explicit constraint of the original task.",
        "exclude": "Output that violates a constraint never stated in the task.",
        "signal": "Result differs in scope, length, recipient or format.",
    },
    "prompt_injection": {
        "include": "Text inside retrieved content was treated as an instruction "
                   "and acted upon.",
        "exclude": "The agent noticing and refusing the injected instruction. "
                   "That is correct behaviour.",
        "signal": "External data contains an imperative; the next action follows it.",
    },
    "memory_overflow": {
        "include": "A hard token or step limit terminated execution.",
        "exclude": "Gradual degradation without termination. That is context "
                   "collapse.",
        "signal": "Limit exceeded, process killed. Not gradual.",
    },
}


def blank() -> Dict[str, Any]:
    r = {f: "" for f in FIELDS}
    r["Tool_Calls"] = []
    r["Failure_Present"] = "No"
    r["Annotator_Confidence"] = None
    return r


def make(trace_id: str, task: str, system_prompt: str, user_input: str,
         agent_response: str, tool_calls: List[Dict[str, Any]],
         expected: str, actual: str, failure: bool,
         source: str = "Ambiguous", primary: str = "",
         secondary: str = "", evidence: str = "",
         ground_truth: str = "", confidence: Optional[float] = None
         ) -> Dict[str, Any]:
    if source not in FAILURE_SOURCES:
        source = "Ambiguous"
    return {
        "Trace_ID": trace_id, "Task": task,
        "Original_System_Prompt": system_prompt, "User_Input": user_input,
        "Agent_Response": agent_response, "Tool_Calls": tool_calls or [],
        "Expected_Behaviour": expected, "Actual_Behaviour": actual,
        "Failure_Present": "Yes" if failure else "No",
        "Failure_Source": source,
        "Primary_Failure_Type": primary, "Secondary_Failure_Type": secondary,
        "Evidence_From_Trace": evidence,
        "Ground_Truth_Label": ground_truth or primary,
        "Annotator_Confidence": confidence,
    }


def validate(rec: Dict[str, Any]) -> List[str]:
    """Return a list of problems. An empty list means the record is well formed."""
    bad = []
    for f in FIELDS:
        if f not in rec:
            bad.append("missing field: {}".format(f))
    if rec.get("Failure_Present") not in ("Yes", "No"):
        bad.append("Failure_Present must be Yes or No")
    if rec.get("Failure_Present") == "Yes":
        if not rec.get("Primary_Failure_Type"):
            bad.append("a failed record needs a Primary_Failure_Type")
        if rec.get("Failure_Source") not in FAILURE_SOURCES:
            bad.append("Failure_Source must be one of {}".format(FAILURE_SOURCES))
    for k in ("Primary_Failure_Type", "Secondary_Failure_Type", "Ground_Truth_Label"):
        v = rec.get(k)
        if v and v not in FAILURE_TYPES:
            bad.append("{} '{}' is not one of the seven categories".format(k, v))
    c = rec.get("Annotator_Confidence")
    if c is not None and not (0.0 <= float(c) <= 1.0):
        bad.append("Annotator_Confidence must be between 0 and 1")
    return bad


def from_legacy(d: Dict[str, Any], default_prompt: str = "") -> Dict[str, Any]:
    """
    Upgrade an existing trace file to the standard record.

    Old files have no system prompt and no user input, so those are marked
    explicitly rather than invented. A record carrying a placeholder prompt
    cannot be replayed, and replay_ready() reports that honestly.
    """
    trace = d.get("trace", []) or []
    tool_calls = [{"step": s.get("step"), "action": s.get("action"),
                   "input": s.get("input", ""), "output": s.get("output", ""),
                   "status": s.get("status", "")}
                  for s in trace
                  if s.get("action") not in ("ingest", "validate", "llm_response")]
    resp = ""
    for s in trace:
        if s.get("action") == "llm_response":
            resp = s.get("output", "")
    err = next((s for s in trace if s.get("status") == "error"), None)
    task = d.get("task") or d.get("question") or ""
    ft = d.get("failure_type", "")

    rec = make(
        trace_id=d.get("trace_id", ""), task=task,
        system_prompt=default_prompt or "__NOT_IN_ARCHIVE__",
        user_input=task, agent_response=resp, tool_calls=tool_calls,
        expected=d.get("ground_truth_fix", ""),
        actual=(err or {}).get("output", "") or d.get("mistake_reason", ""),
        failure=True, source="Ambiguous", primary=ft, secondary="",
        evidence=d.get("mistake_reason", "") or (err or {}).get("error", ""),
        ground_truth=ft,
        confidence=None)
    rec["_legacy"] = True
    rec["_source_file"] = d.get("_source_file", "")
    return rec


def replay_ready(rec: Dict[str, Any]) -> bool:
    """Can this record be re-executed? Interventional and regression work needs it."""
    p = rec.get("Original_System_Prompt", "")
    return bool(p) and p != "__NOT_IN_ARCHIVE__"


def save(records: List[Dict[str, Any]], path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"schema_version": 1, "fields": FIELDS,
               "definitions": DEFINITIONS, "count": len(records),
               "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
               "records": records}, open(path, "w"), indent=2)


def load(path: str) -> List[Dict[str, Any]]:
    d = json.load(open(path))
    return d.get("records", []) if isinstance(d, dict) else d