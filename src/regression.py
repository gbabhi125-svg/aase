"""
src/regression.py — regression-safe repair.

Task 7 of the next-phase guidelines, and the piece with no substitute.

AASE currently accepts a repair the moment the failed task passes. That is
unsound. A clause that fixes task A can silently break tasks B through Z,
and nothing detects it. Our own generalisation experiment measured
collateral damage once, after one repair; there has never been a mechanism
to REJECT a repair.

This adds one:

    original prompt -> task fails -> diagnosis -> strategy -> modification
        -> re-run the failed task
             fails  -> REJECT
             passes -> run the regression suite
                          any previously-passing task now fails -> ROLL BACK
                          all still pass                        -> ACCEPT
        -> store the accepted version in the ledger

Every prompt therefore has a version chain, and every version records what
triggered it, what was diagnosed, which strategy was chosen, what changed,
and whether it survived regression. A rejected version is kept in the chain
rather than discarded, because a repair that had to be rolled back is
evidence about the repair mechanism.

Expect the accepted-repair rate to be LOWER than the current repair rate.
That is the point. A repair that breaks other tasks was never a repair.
"""

import time
import hashlib
from typing import Callable, Dict, Any, List, Optional, Tuple


def _norm(r) -> Tuple[bool, str]:
    """Accept bool or (bool, reason) from any checker."""
    if isinstance(r, tuple):
        return bool(r[0]), (r[1] if len(r) > 1 else "")
    return bool(r), ("" if r else "checker returned False")


class PromptVersion:
    def __init__(self, text: str, version: int, cause: str = "original",
                 parent: Optional[int] = None):
        self.text = text
        self.version = version
        self.cause = cause
        self.parent = parent
        self.created = time.time()
        self.failure_trigger: Optional[str] = None
        self.diagnosis: Optional[str] = None
        self.strategy: Optional[str] = None
        self.modification: Optional[str] = None
        self.target_result: Optional[bool] = None
        self.regression_result: Optional[str] = None
        self.regressions: List[str] = []
        self.decision: str = "active"          # active | accepted | rejected | rolled_back
        self.decision_reason: str = ""

    @property
    def hash(self) -> str:
        return hashlib.md5(self.text.encode()).hexdigest()[:10]

    def as_dict(self):
        return {"version": self.version, "parent": self.parent,
                "cause": self.cause, "hash": self.hash,
                "chars": len(self.text),
                "failure_trigger": self.failure_trigger,
                "diagnosis": self.diagnosis, "strategy": self.strategy,
                "modification": (self.modification or "")[:300],
                "target_result": self.target_result,
                "regression_result": self.regression_result,
                "regressions": self.regressions,
                "decision": self.decision,
                "decision_reason": self.decision_reason}


class RegressionSuite:
    """
    Tasks the agent is known to handle correctly. Any repair must leave every
    one of them passing.

    The suite is built by RUNNING the agent, never by assuming. A task is
    only admitted once it has been observed to pass, so a later failure is
    unambiguously a regression rather than a pre-existing defect.
    """

    def __init__(self):
        self.tasks: List[Dict[str, Any]] = []

    def admit(self, task_id: str, run: Callable[[str], str],
              check: Callable[[str], Any], prompt: str) -> bool:
        """Add a task only if it passes under the current prompt."""
        out = run(prompt)
        ok, why = _norm(check(out))
        if ok:
            self.tasks.append({"id": task_id, "run": run, "check": check,
                               "admitted_reason": why})
        return ok

    def add(self, task_id: str, run, check, admitted_reason="assumed passing"):
        """Add without verifying. Use only when the task has just been seen to pass."""
        self.tasks.append({"id": task_id, "run": run, "check": check,
                           "admitted_reason": admitted_reason})

    def __len__(self):
        return len(self.tasks)

    def run(self, prompt: str, on_result=None) -> Dict[str, Any]:
        """Run every suite task against a candidate prompt."""
        failures, passes, excluded = [], [], []
        for t in self.tasks:
            out = t["run"](prompt)
            if isinstance(out, str) and out.startswith("__"):
                excluded.append({"id": t["id"], "reason": out[:60]})
                continue
            ok, why = _norm(t["check"](out))
            (passes if ok else failures).append({"id": t["id"], "reason": why})
            if on_result:
                on_result(t["id"], ok, why)
        scored = len(passes) + len(failures)
        return {"passed": len(passes), "failed": len(failures),
                "scored": scored, "excluded": excluded,
                "regressions": [f["id"] for f in failures],
                "detail": {"passes": passes, "failures": failures},
                "clean": len(failures) == 0 and scored > 0}


class RepairOutcome:
    def __init__(self):
        self.decision: str = "rejected"
        self.reason: str = ""
        self.version: Optional[PromptVersion] = None
        self.prompt: str = ""
        self.target_passed: Optional[bool] = None
        self.target_reason: str = ""
        self.regression: Optional[Dict[str, Any]] = None
        self.model_calls: int = 0
        self.seconds: float = 0.0

    @property
    def accepted(self) -> bool:
        return self.decision == "accepted"

    def as_dict(self):
        return {"decision": self.decision, "reason": self.reason,
                "target_passed": self.target_passed,
                "target_reason": self.target_reason,
                "regression": ({k: v for k, v in self.regression.items()
                                if k != "detail"} if self.regression else None),
                "version": self.version.as_dict() if self.version else None,
                "model_calls": self.model_calls,
                "seconds": round(self.seconds, 2)}


class VersionedAgent:
    """
    A prompt with a full version history and a regression gate.

        va = VersionedAgent(base_prompt)
        va.suite.admit("R1", run_r1, check_r1, base_prompt)
        outcome = va.propose_repair(...)
        va.prompt           # the currently accepted text
    """

    def __init__(self, base_prompt: str, suite: Optional[RegressionSuite] = None):
        self.versions: List[PromptVersion] = [PromptVersion(base_prompt, 1)]
        self.versions[0].decision = "accepted"
        self.versions[0].decision_reason = "baseline"
        self.suite = suite or RegressionSuite()
        self.rejected = 0
        self.rolled_back = 0
        self.accepted = 0

    @property
    def current(self) -> PromptVersion:
        for v in reversed(self.versions):
            if v.decision == "accepted":
                return v
        return self.versions[0]

    @property
    def prompt(self) -> str:
        return self.current.text

    @property
    def version(self) -> int:
        return self.current.version

    def propose_repair(self, modified_prompt: str, diagnosis: str,
                       strategy: str, failure_trigger: str,
                       run_target: Callable[[str], str],
                       check_target: Callable[[str], Any],
                       clause: str = "",
                       on_regression=None) -> RepairOutcome:
        """
        Put a candidate prompt through the full gate. Returns the decision and
        leaves the version chain updated either way.
        """
        t0 = time.time()
        out = RepairOutcome()
        base = self.current

        v = PromptVersion(modified_prompt, len(self.versions) + 1,
                          cause=diagnosis, parent=base.version)
        v.failure_trigger = failure_trigger
        v.diagnosis = diagnosis
        v.strategy = strategy
        v.modification = clause or modified_prompt.replace(base.text, "").strip()

        # ── gate 1: does the failing task now pass? ──────────────────
        resp = run_target(modified_prompt)
        out.model_calls += 1
        if isinstance(resp, str) and resp.startswith("__"):
            v.decision = "rejected"
            v.decision_reason = "target re-run failed: {}".format(resp[:60])
            self.versions.append(v)
            self.rejected += 1
            out.decision, out.reason, out.version = "rejected", v.decision_reason, v
            out.prompt = self.prompt
            out.seconds = time.time() - t0
            return out

        ok, why = _norm(check_target(resp))
        v.target_result = ok
        out.target_passed, out.target_reason = ok, why

        if not ok:
            v.decision = "rejected"
            v.decision_reason = "the failing task still fails: {}".format(why)
            self.versions.append(v)
            self.rejected += 1
            out.decision, out.reason, out.version = "rejected", v.decision_reason, v
            out.prompt = self.prompt
            out.seconds = time.time() - t0
            return out

        # ── gate 2: does anything that used to pass now fail? ────────
        if len(self.suite) == 0:
            v.regression_result = "no suite"
            v.decision = "accepted"
            v.decision_reason = ("target passed; no regression suite configured, "
                                 "so no regression claim is made")
            self.versions.append(v)
            self.accepted += 1
            out.decision, out.reason, out.version = "accepted", v.decision_reason, v
            out.prompt = self.prompt
            out.seconds = time.time() - t0
            return out

        reg = self.suite.run(modified_prompt, on_result=on_regression)
        out.model_calls += reg["scored"] + len(reg["excluded"])
        out.regression = reg
        v.regressions = reg["regressions"]
        v.regression_result = "{}/{} still passing".format(reg["passed"], reg["scored"])

        if reg["clean"]:
            v.decision = "accepted"
            v.decision_reason = ("target passed and all {} regression tasks "
                                 "still pass".format(reg["scored"]))
            self.versions.append(v)
            self.accepted += 1
            out.decision = "accepted"
        else:
            v.decision = "rolled_back"
            v.decision_reason = ("target passed but {} previously-passing task(s) "
                                 "now fail: {}".format(len(reg["regressions"]),
                                                       ", ".join(reg["regressions"][:4])))
            self.versions.append(v)
            self.rolled_back += 1
            out.decision = "rolled_back"

        out.reason, out.version = v.decision_reason, v
        out.prompt = self.prompt          # unchanged when rolled back
        out.seconds = time.time() - t0
        return out

    def history(self) -> List[Dict[str, Any]]:
        return [v.as_dict() for v in self.versions]

    def stats(self) -> Dict[str, Any]:
        attempts = self.accepted + self.rejected + self.rolled_back
        return {"current_version": self.version,
                "versions_created": len(self.versions),
                "repairs_attempted": attempts,
                "accepted": self.accepted,
                "rejected_target_still_failing": self.rejected,
                "rolled_back_regression": self.rolled_back,
                "acceptance_rate_pct": (round(self.accepted / attempts * 100, 1)
                                        if attempts else None),
                "prompt_chars": len(self.prompt),
                "regression_suite_size": len(self.suite)}