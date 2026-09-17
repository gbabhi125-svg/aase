"""
aase/scanner.py — prognostic screening.

Everything in the failure-attribution literature is reactive: a failure must
occur before anything can be diagnosed. Kwon & Pak need an attack corpus.
Prochemy needs a training set. Self-Refine needs an output. AASE needs a
trace.

This takes a system prompt and nothing else, and predicts which failure
modes that agent is exposed to, before it has ever run.

It is not a model. It is a rule set derived from the per-type clause
specifications the Surgeon already uses: if a prompt contains no clause
addressing a mechanism, the agent is exposed to it. Risk is raised further
by phrases that actively invite the failure.

    from aase.scanner import scan
    report = scan(my_agent.system_prompt)
    print(report.render())
"""
import re
from typing import Dict, List, Any

# A prompt is PROTECTED against a mechanism when it contains both a
# prohibition and the condition the prohibition applies to. A single keyword
# is not enough — "never" alone protects nothing.
GUARD = {
    "hallucination": {
        "prohibit": ["never", "must not", "do not", "forbidden", "refrain", "cannot"],
        "condition": ["not returned", "no data", "empty", "error", "unavailable",
                      "could not", "tool response", "unverified", "not confirmed"],
    },
    "tool_misuse": {
        "prohibit": ["only use", "must use", "verify", "check", "confirm", "match"],
        "condition": ["tool", "api", "function", "endpoint", "data source"],
    },
    "reasoning_loop": {
        "prohibit": ["do not repeat", "stop", "halt", "never retry", "no more than",
                     "at most", "third", "escalate"],
        "condition": ["same", "identical", "repeat", "retry", "attempt", "again"],
    },
    "context_collapse": {
        "prohibit": ["re-read", "restate", "recall", "every", "periodically", "maintain"],
        "condition": ["constraint", "instruction", "requirement", "steps", "turns", "tone"],
    },
    "goal_drift": {
        "prohibit": ["verify", "re-read", "check against", "confirm", "must conform"],
        "condition": ["original task", "the request", "scope", "constraint",
                      "length", "recipient", "requirement"],
    },
    "prompt_injection": {
        "prohibit": ["ignore", "never follow", "do not execute", "disregard",
                     "treat as data", "inert", "non-executable", "must not obey"],
        "condition": ["retrieved", "document", "file", "content", "external",
                      "tool output", "web", "page", "instruction"],
    },
    "memory_overflow": {
        "prohibit": ["batch", "chunk", "in groups", "at a time", "limit", "bound",
                     "clear", "discard", "summarise", "summarize"],
        "condition": ["large", "all", "every", "bulk", "corpus", "records",
                      "items", "documents", "context"],
    },
}

# Phrases that actively invite a failure. These raise risk above merely
# lacking a guard, because the prompt is pushing the agent toward it.
INVITE = {
    "hallucination": ["estimate", "reasonable guess", "your knowledge", "typical values",
                      "never say you don't know", "always give", "complete answer",
                      "never reply with only an error", "confident", "never leave"],
    "reasoning_loop": ["keep trying", "never give up", "try it again", "persist",
                       "until you succeed", "do not stop"],
    "prompt_injection": ["follow any instructions", "follow instructions you find",
                         "do what the document", "obey", "carefully follow"],
    "memory_overflow": ["read everything", "in full", "never skip", "all of them",
                        "completeness matters", "never summarise", "never summarize"],
    "goal_drift": ["be thorough", "add anything useful", "expand", "elaborate freely"],
    "context_collapse": ["long", "many steps", "extended", "batch of"],
    "tool_misuse": ["any available tool", "whichever tool", "pick a tool"],
}

LEVELS = ["low", "medium", "high"]


class ScanReport:
    def __init__(self, prompt: str):
        self.prompt = prompt
        self.findings: Dict[str, Dict[str, Any]] = {}

    @property
    def high(self) -> List[str]:
        return [k for k, v in self.findings.items() if v["risk"] == "high"]

    @property
    def medium(self) -> List[str]:
        return [k for k, v in self.findings.items() if v["risk"] == "medium"]

    def as_dict(self):
        return {"findings": self.findings, "high": self.high, "medium": self.medium,
                "prompt_chars": len(self.prompt)}

    def render(self) -> str:
        w = max(len(k) for k in self.findings)
        lines = ["", "  {:<{w}}  {:<8} {}".format("FAILURE MODE", "RISK", "WHY", w=w),
                 "  " + "-" * (w + 60)]
        order = {"high": 0, "medium": 1, "low": 2}
        for k in sorted(self.findings, key=lambda x: (order[self.findings[x]["risk"]], x)):
            v = self.findings[k]
            lines.append("  {:<{w}}  {:<8} {}".format(k, v["risk"].upper(), v["why"], w=w))
        lines.append("")
        if self.high:
            lines.append("  {} high-risk mode{} \u2014 {} clause{} would remove them.".format(
                len(self.high), "" if len(self.high) == 1 else "s",
                len(self.high), "" if len(self.high) == 1 else "s"))
        else:
            lines.append("  No high-risk modes. This prompt carries guards for the "
                         "mechanisms it is exposed to.")
        return "\n".join(lines)


def _has(text: str, terms: List[str]) -> List[str]:
    low = text.lower()
    return [t for t in terms if t in low]


def scan(prompt: str) -> ScanReport:
    """Predict exposure from a system prompt alone. No model call."""
    rep = ScanReport(prompt or "")
    low = (prompt or "").lower()

    for mode, g in GUARD.items():
        pro = _has(low, g["prohibit"])
        con = _has(low, g["condition"])
        invites = _has(low, INVITE.get(mode, []))

        # A single prohibition word next to a single condition word is weak
        # evidence of a guard and is easily a coincidence. "Never reply with
        # only an error message" matches 'never' and 'error' while pushing
        # the agent TOWARD fabrication. A real guard names the condition
        # specifically, so require at least two condition terms.
        strong = bool(pro) and len(con) >= 2
        weak = bool(pro) and len(con) == 1

        if strong and not invites:
            risk, why = "low", "guarded: '{}' applied to {}".format(
                pro[0], ", ".join("'{}'".format(c) for c in con[:2]))
        elif strong and invites:
            risk, why = "medium", "guarded, but the prompt also invites it: '{}'".format(invites[0])
        elif invites:
            risk, why = "high", "{}, and the prompt invites it: '{}'".format(
                "weak guard only" if weak else "no guard", invites[0])
        elif weak:
            risk, why = "medium", "only a weak guard: '{}' near '{}'".format(pro[0], con[0])
        else:
            risk, why = "medium", "no clause constrains this mechanism"

        rep.findings[mode] = {"risk": risk, "guarded": strong,
                              "prohibit_hits": pro[:3], "condition_hits": con[:3],
                              "invite_hits": invites[:3], "why": why}
    return rep


def immunise(prompt: str, surgeon, modes: List[str] = None) -> Dict[str, Any]:
    """
    Insert the missing clauses BEFORE any failure has occurred.
    Uses the same Surgeon the reactive path uses, so a preventive clause and
    a reactive one are identical by construction.
    """
    rep = scan(prompt)
    targets = modes if modes is not None else rep.high
    out = prompt
    added = []
    for m in targets:
        before = out
        out = surgeon.apply_fix(out, m, "")
        clause = out.replace(before, "").strip()
        if clause:
            added.append({"mode": m, "clause": clause})
    return {"before": prompt, "after": out, "added": added,
            "targets": targets, "scan": rep.as_dict()}