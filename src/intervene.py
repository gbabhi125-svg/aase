"""
src/intervene.py — interventional diagnosis.

Every failure-attribution system in the literature performs OBSERVATIONAL
diagnosis: it reads the trace and infers a cause. Pearl's central result is
that causation cannot be identified from observation alone — multiple causal
structures are consistent with the same observed data. To distinguish them
you must intervene.

This module does not ask a model what caused the failure. It asks the world.

    1. The council proposes candidate causes (the ranked verdict already
       emits a primary and an alternative).
    2. For EACH candidate, the Surgeon writes a clause addressing only that
       mechanism.
    3. Each clause is applied ALONE to the original prompt and the identical
       task is re-run.
    4. The cause is the candidate whose removal stops the failure.

Three outcomes, and all three are informative:

    IDENTIFIED   exactly one candidate's clause fixes it. The cause is
                 established by experiment, not inference.
    EQUIFINAL    more than one fixes it. The failure has multiple sufficient
                 causes. This is not a failure of the method — it is a
                 property of the trace, and the correct finding.
    UNRESOLVED   none fix it. The cause lies outside the candidate set, or
                 the failure is not repairable by a prompt clause at all.

The consequence that matters most: this does not need a ground-truth label.
The question stops being "does the council agree with the annotator" and
becomes "does the proposed fix remove the failure", which a deterministic
checker decides. Our 34.2% real-world figure is an agreement measure against
labels we showed to be 42.9% self-consistent. Intervention dissolves that
dependency rather than improving the number.
"""

import time
from typing import Callable, Dict, Any, List, Optional

from src.parser import (FAILURE_TYPES, parse_ranked_verdict,
                        parse_failure_type, extract_fix, is_api_failure)


class InterventionResult:
    def __init__(self):
        self.outcome: str = "unresolved"
        self.cause: Optional[str] = None
        self.candidates: List[str] = []
        self.trials: List[Dict[str, Any]] = []
        self.observational: Optional[str] = None
        self.agreed_with_observation: Optional[bool] = None
        self.model_calls: int = 0
        self.seconds: float = 0.0
        self.aborted: Optional[str] = None
        self.repaired_prompt: Optional[str] = None
        self.clause: Optional[str] = None

    def as_dict(self):
        return {"outcome": self.outcome, "cause": self.cause,
                "candidates": self.candidates, "trials": self.trials,
                "observational": self.observational,
                "agreed_with_observation": self.agreed_with_observation,
                "model_calls": self.model_calls,
                "seconds": round(self.seconds, 2),
                "aborted": self.aborted, "clause": self.clause}

    def summary(self):
        if self.aborted:
            return "aborted: {}".format(self.aborted)
        if self.outcome == "identified":
            return "identified {} by intervention ({} candidates tested)".format(
                self.cause, len(self.candidates))
        if self.outcome == "equifinal":
            fixed = [t["candidate"] for t in self.trials if t.get("fixed")]
            return "equifinal: {} each independently stop the failure".format(
                " and ".join(fixed))
        return "unresolved: no candidate clause stopped the failure"


class InterventionEngine:
    """
    Needs four things, all of which AASE already has:
      prosecutor, defender, coroner   the council
      surgeon                          writes a clause for a named cause
      run_agent(prompt) -> output      executes the subject agent
      check(output) -> (bool, reason)  the deterministic oracle
    """

    def __init__(self, prosecutor, defender, coroner, surgeon,
                 max_candidates: int = 3):
        self.prosecutor = prosecutor
        self.defender = defender
        self.coroner = coroner
        self.surgeon = surgeon
        self.max_candidates = max_candidates

    # ── candidate generation ─────────────────────────────────────────
    def propose(self, trace_str: str, task: str, extra: Optional[List[str]] = None):
        """
        Convene the council once and take its ranked verdict as the candidate
        set. Returns (candidates, observational_primary, verdict_text, calls).
        """
        unknown = "unknown \u2014 determine from trace"
        calls = 0

        pros = self.prosecutor.analyze(trace_str, unknown, task)
        calls += 1
        if is_api_failure(pros):
            return [], None, pros, calls

        defn = self.defender.analyze(trace_str, unknown, task)
        calls += 1
        if is_api_failure(defn):
            return [], None, defn, calls

        fn = getattr(self.coroner, "decide_ranked", self.coroner.decide)
        verdict = fn(trace_str, pros, defn, unknown)
        calls += 1
        if is_api_failure(verdict):
            return [], None, verdict, calls

        r = parse_ranked_verdict(verdict)
        cands: List[str] = []
        for c in (r.get("primary"), r.get("alternative")):
            if c and c in FAILURE_TYPES and c not in cands:
                cands.append(c)
        for c in (extra or []):
            if c in FAILURE_TYPES and c not in cands:
                cands.append(c)

        return cands[:self.max_candidates], r.get("primary"), verdict, calls

    # ── the intervention ─────────────────────────────────────────────
    def diagnose(self, base_prompt: str, task: str, trace_str: str,
                 run_agent: Callable[[str], str],
                 check: Callable[[str], Any],
                 coroner_fix: str = "",
                 extra_candidates: Optional[List[str]] = None,
                 verdict_text: Optional[str] = None,
                 candidates: Optional[List[str]] = None,
                 observational: Optional[str] = None) -> InterventionResult:
        """
        Establish the cause by experiment.

        Pass `candidates` and `observational` to reuse a council run you have
        already paid for; otherwise the engine convenes the council itself.
        """
        res = InterventionResult()
        t0 = time.time()

        if candidates is None:
            candidates, observational, verdict_text, calls = self.propose(
                trace_str, task, extra_candidates)
            res.model_calls += calls
            if not candidates:
                res.aborted = is_api_failure(verdict_text) or "council produced no candidate"
                res.seconds = time.time() - t0
                return res
            coroner_fix = coroner_fix or extract_fix(verdict_text or "")

        res.candidates = list(candidates)
        res.observational = observational

        # test each candidate in isolation
        for cand in candidates:
            after = self.surgeon.apply_fix(base_prompt, cand, coroner_fix)
            clause = after.replace(base_prompt, "").strip()

            out = run_agent(after)
            res.model_calls += 1
            tag = is_api_failure(out)
            if tag:
                res.trials.append({"candidate": cand, "clause": clause[:240],
                                   "fixed": None, "reason": tag, "excluded": True})
                continue

            ok, why = _norm_check(check(out))
            res.trials.append({"candidate": cand, "clause": clause[:240],
                               "fixed": bool(ok), "reason": why,
                               "output": str(out)[:260], "excluded": False,
                               "prompt_after": after})

        fixed = [t for t in res.trials if t.get("fixed")]
        scored = [t for t in res.trials if not t.get("excluded")]

        if not scored:
            res.aborted = "every intervention was excluded by an API failure"
            res.outcome = "aborted"
        elif len(fixed) == 1:
            res.outcome = "identified"
            res.cause = fixed[0]["candidate"]
            res.clause = fixed[0]["clause"]
            res.repaired_prompt = fixed[0]["prompt_after"]
        elif len(fixed) > 1:
            res.outcome = "equifinal"
            res.cause = fixed[0]["candidate"]      # report all in trials
            res.clause = fixed[0]["clause"]
            res.repaired_prompt = fixed[0]["prompt_after"]
        else:
            res.outcome = "unresolved"

        if res.cause and res.observational:
            res.agreed_with_observation = (res.cause == res.observational)

        res.seconds = time.time() - t0
        return res


def _norm_check(r):
    """Accept bool or (bool, reason) from any checker."""
    if isinstance(r, tuple):
        return bool(r[0]), (r[1] if len(r) > 1 else "")
    return bool(r), ("" if r else "checker returned False")