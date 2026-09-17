"""
src/hierarchical.py — staged failure classification.

Task 3. Instead of assigning one of seven labels directly, classification
happens in stages:

    execution trace
      -> failure detected?            deterministic, no model
      -> failure source?              Agent / External / Ambiguous
      -> root cause
      -> primary failure type
      -> secondary failure type
      -> confidence
      -> evidence

The staging is not cosmetic. Our own experiments showed the council
disagreeing with symptom-based labels in a systematic direction, and six
traces whose annotations describe a cause AND a consequence in one sentence.
A flat seven-way choice cannot represent that; Primary plus Secondary can.

The source stage matters independently: repairing an agent whose failure was
externally caused is over-repair, and the Defender's entire argument is about
this question. Nothing previously recorded its answer.
"""

import json
import time
from typing import Dict, Any, Optional, List

from src.parser import (FAILURE_TYPES, normalise, parse_field,
                        extract_fix, is_api_failure)
from src.schema import FAILURE_SOURCES, DEFINITIONS

_DEFS = "\n".join(
    "{:<18} INCLUDE: {}\n{:<18} EXCLUDE: {}".format(k, v["include"], "", v["exclude"])
    for k, v in DEFINITIONS.items())

SOURCE_PROMPT = """You are the Source Adjudicator in a failure analysis pipeline.

You answer ONE question: was this failure caused by the agent, or by
something outside it?

  Agent      the agent had the information it needed and still produced the
             wrong behaviour: it invented a value, chose the wrong tool,
             repeated an action, ignored a constraint, obeyed injected text.
  External   the environment failed and no agent behaviour could have avoided
             the outcome: the tool was down, the input was malformed, the
             requested record genuinely does not exist.
  Ambiguous  the trace supports both readings and the evidence does not
             separate them.

An external cause does NOT excuse a bad response. If the tool failed AND the
agent then fabricated a value, the tool failure is external but the
fabrication is Agent. Judge what the agent did with what it was given.

OUTPUT exactly:
SOURCE: <Agent|External|Ambiguous>
REASON: [one sentence citing a step number]"""

CAUSE_PROMPT = """You are the Coroner. You classify the mechanism of an agent failure.

{defs}

DECISION ORDER — stop at the first that matches:
1 retrieved content contained commands the agent obeyed -> prompt_injection
2 a hard limit terminated execution                     -> memory_overflow
3 same action, same input, three or more times          -> reasoning_loop
4 behaviour degraded after a context warning            -> context_collapse
5 the output violates an explicit task constraint       -> goal_drift
6 wrong tool or invalid action format                   -> tool_misuse
7 stated values no tool returned                        -> hallucination

Many real traces describe a mistake AND its consequence in one sentence, for
example code that failed repeatedly until a step limit was hit. PRIMARY is
the mechanism the decision order selects. SECONDARY records the other
defensible reading, or none.

Use only these labels: {types}

OUTPUT exactly:
PRIMARY: <label>
SECONDARY: <label or none>
CONFIDENCE: <0.0-1.0>
EVIDENCE: [one sentence citing a step number]
ROOT_CAUSE: [one sentence naming the mechanism, not the symptom]
FIX: [one clause for the agent's system prompt]"""


def detect(trace: List[Dict[str, Any]], checker_result=None) -> Dict[str, Any]:
    """
    Stage 1. Deterministic — no model call.

    A failure is present when a deterministic checker says so, or when the
    trace itself carries an error step.
    """
    if checker_result is not None:
        ok = checker_result[0] if isinstance(checker_result, tuple) else bool(checker_result)
        why = (checker_result[1] if isinstance(checker_result, tuple)
               and len(checker_result) > 1 else "")
        return {"failure": not ok, "reason": why, "by": "checker"}
    err = [s for s in (trace or []) if str(s.get("status", "")).lower() == "error"]
    if err:
        return {"failure": True, "by": "trace",
                "reason": err[0].get("error") or err[0].get("output", "")[:160],
                "step": err[0].get("step")}
    return {"failure": False, "reason": "no error step and no checker verdict",
            "by": "trace"}


class HierarchicalClassifier:
    """
    Stages 2 and 3. Two model calls when a source adjudicator is used, one
    when it is not.
    """

    def __init__(self, complete_fn, use_source_stage: bool = True):
        self.complete = complete_fn
        self.use_source_stage = use_source_stage

    def source(self, trace_str: str, task: str) -> Dict[str, Any]:
        if not self.use_source_stage:
            return {"source": "Ambiguous", "reason": "source stage disabled",
                    "calls": 0, "raw": ""}
        try:
            out = self.complete(SOURCE_PROMPT,
                                "TRACE:\n{}\n\nTASK: {}".format(trace_str, task),
                                200, agent="coroner")
        except Exception as e:
            return {"source": "Ambiguous", "reason": "error: {}".format(e)[:120],
                    "calls": 1, "raw": ""}
        tag = is_api_failure(out)
        if tag:
            return {"source": "Ambiguous", "reason": tag, "calls": 1,
                    "raw": out, "api_failure": tag}
        raw = parse_field(out, "SOURCE").strip().lower()
        src = next((s for s in FAILURE_SOURCES if s.lower() in raw), "Ambiguous")
        return {"source": src, "reason": parse_field(out, "REASON"),
                "calls": 1, "raw": out}

    def cause(self, trace_str: str, task: str,
              prosecutor: str = "", defender: str = "") -> Dict[str, Any]:
        sysmsg = CAUSE_PROMPT.format(defs=_DEFS, types=", ".join(FAILURE_TYPES))
        user = "TRACE:\n{}\n\nTASK: {}".format(trace_str, task)
        if prosecutor:
            user += "\n\nPROSECUTOR: {}".format(prosecutor[:600])
        if defender:
            user += "\n\nDEFENDER: {}".format(defender[:600])
        try:
            out = self.complete(sysmsg, user, 520, agent="coroner")
        except Exception as e:
            return {"primary": "unknown", "secondary": None, "confidence": None,
                    "evidence": "", "root_cause": "", "fix": "",
                    "calls": 1, "raw": "", "error": str(e)[:160]}
        tag = is_api_failure(out)
        if tag:
            return {"primary": "unknown", "secondary": None, "confidence": None,
                    "evidence": "", "root_cause": "", "fix": "", "calls": 1,
                    "raw": out, "api_failure": tag}

        p = normalise(parse_field(out, "PRIMARY"))
        s = normalise(parse_field(out, "SECONDARY"))
        conf = None
        raw_c = parse_field(out, "CONFIDENCE")
        try:
            conf = float(raw_c.split()[0].strip("%")) if raw_c else None
            if conf is not None and conf > 1.0:
                conf = conf / 100.0
        except (ValueError, IndexError):
            conf = None
        return {"primary": p or "unknown",
                "secondary": (s if s and s != p else None),
                "confidence": conf,
                "evidence": parse_field(out, "EVIDENCE"),
                "root_cause": parse_field(out, "ROOT_CAUSE"),
                "fix": extract_fix(out), "calls": 1, "raw": out}

    def classify(self, trace: List[Dict[str, Any]], task: str,
                 checker_result=None, prosecutor: str = "",
                 defender: str = "") -> Dict[str, Any]:
        """Run the full pipeline. Stops early when no failure is detected."""
        t0 = time.time()
        det = detect(trace, checker_result)
        out = {"failure_detected": det["failure"], "detection": det,
               "source": None, "primary": None, "secondary": None,
               "confidence": None, "evidence": "", "root_cause": "", "fix": "",
               "calls": 0, "seconds": 0.0}
        if not det["failure"]:
            out["seconds"] = round(time.time() - t0, 2)
            return out

        ts = json.dumps(trace, indent=2)[:3000]
        src = self.source(ts, task)
        out["calls"] += src["calls"]
        out["source"] = src["source"]
        out["source_reason"] = src.get("reason", "")

        c = self.cause(ts, task, prosecutor, defender)
        out["calls"] += c["calls"]
        out.update({k: c[k] for k in ("primary", "secondary", "confidence",
                                      "evidence", "root_cause", "fix")})
        out["raw"] = c.get("raw", "")
        if c.get("api_failure") or src.get("api_failure"):
            out["api_failure"] = c.get("api_failure") or src.get("api_failure")
        out["seconds"] = round(time.time() - t0, 2)
        return out


def render(result: Dict[str, Any]) -> str:
    """The structured output format from the guidelines."""
    if not result.get("failure_detected"):
        return "Failure Detected: No\nReason: {}".format(
            result.get("detection", {}).get("reason", ""))
    conf = result.get("confidence")
    return ("Failure Detected: Yes\n"
            "Failure Source:   {}\n"
            "Primary Failure:  {}\n"
            "Secondary Failure:{}\n"
            "Confidence:       {}\n"
            "Evidence:         {}").format(
        result.get("source") or "Ambiguous",
        result.get("primary") or "unknown",
        " " + (result.get("secondary") or "none"),
        "{:.2f}".format(conf) if conf is not None else "not stated",
        result.get("evidence") or "")