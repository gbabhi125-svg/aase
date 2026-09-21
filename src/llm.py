"""
src/llm.py — the single entry point for every model call in AASE.

Two things changed from the original:

  1. PER-AGENT PROVIDERS. Each agent can be pinned to a different model.
     Adnan et al. (ICECI 2026) measured cross-model verification at 56%
     against 36.4% for self-verification on 736 human-labelled responses,
     p = 0.034. A council whose three members share one model is therefore
     performing self-verification in a distributed disguise. This lets the
     Prosecutor, Defender and Coroner run on genuinely different models so
     that claim can be tested rather than assumed.

  2. CALL ACCOUNTING. Every call records which agent made it, which model
     answered, how long it took and whether it failed. The interventional
     diagnosis engine needs this to report its own cost honestly.

  3. TIMEOUTS. Every backend call now has a hard timeout and the SDKs'
     own internal retry logic is disabled. Without this, a single stuck
     or rate-limited call can silently retry for minutes inside the SDK
     before safe_complete ever sees an error — which is what made earlier
     runs look "frozen." Now a call either succeeds within LLM_TIMEOUT
     seconds or fails fast with a typed TIMEOUT error.

Configuration, in .env:

    LLM_PROVIDER=groq                  # the default for every agent
    GROQ_API_KEY=...
    GROQ_MODEL=qwen/qwen3.8-27b
    GEMINI_API_KEY=...
    GEMINI_MODEL=gemini-3.6-flash

    # optional: pin individual agents. Anything unset uses LLM_PROVIDER.
    AGENT_PROVIDER_PROSECUTOR=groq
    AGENT_PROVIDER_DEFENDER=gemini
    AGENT_PROVIDER_CORONER=groq
    AGENT_PROVIDER_SURGEON=groq

    LLM_MIN_GAP=1                      # seconds between calls, per provider
    LLM_TIMEOUT=30                     # seconds before a single call is abandoned
"""

import os
import time
import threading
from typing import Optional, Dict, Any, List

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

DEFAULT_PROVIDER = (os.getenv("LLM_PROVIDER") or "groq").strip().lower()
MIN_GAP = float(os.getenv("LLM_MIN_GAP", "1"))
CALL_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "30"))

_AGENTS = ("prosecutor", "defender", "coroner", "surgeon", "subject", "relabeller")


class LLMError(Exception):
    def __init__(self, tag, message):
        self.tag = tag
        self.message = message
        super().__init__("{}: {}".format(tag, message))


# ══════════════════════════════════════════════════════════════════════
# Call log — every model call in the process, for honest cost reporting
# ══════════════════════════════════════════════════════════════════════

CALL_LOG: List[Dict[str, Any]] = []
_log_lock = threading.Lock()


def _record(agent, provider_name, model, seconds, ok, tag=None):
    with _log_lock:
        CALL_LOG.append({"agent": agent, "provider": provider_name, "model": model,
                         "seconds": round(seconds, 3), "ok": ok, "tag": tag,
                         "t": time.time()})


def call_stats(reset: bool = False) -> Dict[str, Any]:
    """Totals since the last reset. Used by every experiment to report cost."""
    with _log_lock:
        rows = list(CALL_LOG)
        if reset:
            CALL_LOG.clear()
    by_agent: Dict[str, int] = {}
    by_model: Dict[str, int] = {}
    fails = 0
    total_s = 0.0
    for r in rows:
        by_agent[r["agent"]] = by_agent.get(r["agent"], 0) + 1
        by_model[r["model"]] = by_model.get(r["model"], 0) + 1
        total_s += r["seconds"]
        if not r["ok"]:
            fails += 1
    return {"calls": len(rows), "failed": fails,
            "seconds": round(total_s, 1),
            "by_agent": by_agent, "by_model": by_model}


def reset_calls():
    with _log_lock:
        CALL_LOG.clear()


# ══════════════════════════════════════════════════════════════════════
# Provider resolution
# ══════════════════════════════════════════════════════════════════════

def provider_for(agent: Optional[str] = None) -> str:
    """Which provider answers for this agent."""
    if agent:
        pinned = os.getenv("AGENT_PROVIDER_{}".format(agent.upper()))
        if pinned and pinned.strip():
            return pinned.strip().lower()
    return DEFAULT_PROVIDER


def model_for(agent: Optional[str] = None) -> str:
    p = provider_for(agent)
    if p == "gemini":
        return os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    if p == "openai":
        return os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    return os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")


def provider() -> str:
    """Backwards-compatible: the default provider."""
    return DEFAULT_PROVIDER


def model_name() -> str:
    """Backwards-compatible: the default model."""
    return model_for(None)


def council_topology() -> Dict[str, Any]:
    """
    What each agent is running on. Reported by every experiment so a result
    can never be read without knowing whether the council was homogeneous.
    """
    placement = {a: {"provider": provider_for(a), "model": model_for(a)}
                 for a in ("prosecutor", "defender", "coroner", "surgeon")}
    models = {v["model"] for v in placement.values()}
    council = {placement[a]["model"] for a in ("prosecutor", "defender", "coroner")}
    return {"placement": placement,
            "distinct_models": len(models),
            "council_distinct_models": len(council),
            "heterogeneous": len(council) > 1,
            "default_provider": DEFAULT_PROVIDER}


# ══════════════════════════════════════════════════════════════════════
# Rate limiting, per provider
# ══════════════════════════════════════════════════════════════════════

_last_call: Dict[str, float] = {}
_gap_lock = threading.Lock()


def _throttle(provider_name):
    if MIN_GAP <= 0:
        return
    with _gap_lock:
        last = _last_call.get(provider_name, 0.0)
        wait = MIN_GAP - (time.time() - last)
        if wait > 0:
            time.sleep(wait)
        _last_call[provider_name] = time.time()


# ══════════════════════════════════════════════════════════════════════
# Backends
# ══════════════════════════════════════════════════════════════════════

_clients: Dict[str, Any] = {}


def _groq_client():
    if "groq" not in _clients:
        from groq import Groq
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise LLMError("AUTH_ERROR", "GROQ_API_KEY is not set")
        # timeout=CALL_TIMEOUT: fail fast instead of hanging.
        # max_retries=0: the SDK's own retry loop is disabled so failures
        # surface immediately to safe_complete, which already handles them.
        _clients["groq"] = Groq(api_key=key, timeout=CALL_TIMEOUT, max_retries=0)
    return _clients["groq"]


def _gemini_client():
    if "gemini" not in _clients:
        from google import genai
        from google.genai import types
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise LLMError("AUTH_ERROR", "GEMINI_API_KEY is not set")
        timeout_ms = int(CALL_TIMEOUT * 1000)
        _clients["gemini"] = genai.Client(
            api_key=key, http_options=types.HttpOptions(timeout=timeout_ms))
    return _clients["gemini"]


def _classify(e) -> str:
    s = str(e).lower()
    if "timeout" in s or "timed out" in s or "deadline" in s:
        return "TIMEOUT"
    if "rate" in s and "limit" in s:
        return "RATE_LIMIT"
    if "429" in s or "quota" in s or "resource_exhausted" in s:
        return "RATE_LIMIT"
    if "401" in s or "403" in s or "api key" in s or "unauthor" in s:
        return "AUTH_ERROR"
    if "413" in s or "too large" in s or "context" in s and "length" in s:
        return "PAYLOAD_TOO_LARGE"
    if "404" in s or "decommission" in s or "not found" in s:
        return "MODEL_UNAVAILABLE"
    return "API_ERROR"


# ══════════════════════════════════════════════════════════════════════
# The one call site
# ══════════════════════════════════════════════════════════════════════

RATE_LIMIT_MAX_RETRIES = int(os.getenv("LLM_RATE_LIMIT_RETRIES", "4"))
RATE_LIMIT_BASE_WAIT = float(os.getenv("LLM_RATE_LIMIT_BASE_WAIT", "2"))


def _call_once(system, user, max_tokens, agent, temperature):
    """One attempt against the backend. Raises LLMError on failure."""
    p = provider_for(agent)
    m = model_for(agent)
    _throttle(p)
    t0 = time.time()

    try:
        if p == "gemini":
            client = _gemini_client()
            resp = client.models.generate_content(
                model=m,
                contents="{}\n\n{}".format(system, user),
                config={"max_output_tokens": max_tokens,
                        "temperature": temperature})
            text = (resp.text or "").strip()
        else:
            client = _groq_client()
            resp = client.chat.completions.create(
                model=m,
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": user}],
                max_tokens=max_tokens, temperature=temperature)
            text = (resp.choices[0].message.content or "").strip()

        _record(agent or "unknown", p, m, time.time() - t0, True)
        return text

    except Exception as e:
        tag = _classify(e)
        _record(agent or "unknown", p, m, time.time() - t0, False, tag)
        msg = str(e) if tag == "RATE_LIMIT" else str(e)[:400]
        raise LLMError(tag, msg)


def complete(system: str, user: str, max_tokens: int = 400,
             agent: Optional[str] = None, temperature: float = 0.3) -> str:
    """
    Run one completion. `agent` selects the provider when one is pinned,
    and is recorded in the call log either way. Raises LLMError on failure.
    Always bounded by LLM_TIMEOUT seconds per attempt — never hangs
    indefinitely. RATE_LIMIT errors are retried with exponential backoff
    (up to LLM_RATE_LIMIT_RETRIES times) before giving up, since excluding
    a task just because the provider was briefly saturated would quietly
    shrink the experiment. Every other error type fails immediately.
    """
    attempt = 0
    while True:
        try:
            return _call_once(system, user, max_tokens, agent, temperature)
        except LLMError as e:
            if e.tag != "RATE_LIMIT" or attempt >= RATE_LIMIT_MAX_RETRIES:
                raise
            wait = RATE_LIMIT_BASE_WAIT * (2 ** attempt)
            print("    ...rate limited, waiting {:.0f}s (retry {}/{})".format(
                wait, attempt + 1, RATE_LIMIT_MAX_RETRIES), flush=True)
            time.sleep(wait)
            attempt += 1


def safe_complete(system: str, user: str, max_tokens: int = 400,
                  who: str = "agent", agent: Optional[str] = None,
                  temperature: float = 0.3) -> str:
    """Never raises. Returns a typed marker string on failure."""
    try:
        return complete(system, user, max_tokens,
                        agent=agent or who.lower(), temperature=temperature)
    except LLMError as e:
        return "__{}__ {} did not run: {}".format(e.tag, who, e.message[:200])


if __name__ == "__main__":
    topo = council_topology()
    print("=" * 62)
    print("  AASE LLM layer")
    print("  default provider : {}".format(DEFAULT_PROVIDER))
    print("  call timeout     : {}s".format(CALL_TIMEOUT))
    print("  council          : {}".format(
        "HETEROGENEOUS" if topo["heterogeneous"] else "homogeneous"))
    for a, v in topo["placement"].items():
        print("    {:<11} {} / {}".format(a, v["provider"], v["model"]))
    print("=" * 62)
    try:
        t0 = time.time()
        out = complete("Reply with exactly: OK", "Say OK.", 12, agent="coroner")
        print("  result = OK ({:.1f}s) -> {}".format(time.time() - t0, out[:60]))
    except LLMError as e:
        print("  result = {} -> {}".format(e.tag, e.message[:160]))
    print(" ", call_stats())