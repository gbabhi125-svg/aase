"""
src/normalise.py — accept a failure in any format and turn it into steps.

Existing failure-attribution work assumes a fixed trace format. Real agent
failures arrive as LangChain logs, OpenAI message lists, JSONL, terminal
output or pasted chat. This converts any of them into the step list the
council reads:

    {"step": n, "action": str, "output": str, "status": success|warning|error}

Known shapes are parsed by rules, with no model call. Anything else is
converted by the model. The method is always reported, because a trace the
model converted can be misread, and the operator must be able to see what
the council actually received.
"""
import json, re

ERR = re.compile(r"\b(error|exception|traceback|failed|failure|fatal|refused|timeout|timed out|"
                 r"denied|invalid|not found|exceeded|killed|crash|panic|429|500|503)\b", re.I)
WARN = re.compile(r"\b(warn|warning|deprecated|retry|retrying|ambiguous|degrad)\b", re.I)
META_KEYS = ("task", "question", "query", "prompt", "failure_type", "mistake_reason",
             "mistake_agent", "trace_id", "system_prompt")
LIST_KEYS = ("trace", "steps", "history", "messages", "execution_trace", "events",
             "log", "logs", "turns", "conversation", "intermediate_steps")
ACT_KEYS = ("action", "tool", "name", "role", "type", "event", "agent", "node", "step_name")
OUT_KEYS = ("output", "content", "text", "message", "result", "observation", "response",
            "value", "msg", "data")


def _status(text, given=""):
    g = str(given or "").lower()
    if g in ("error", "failed", "failure", "fail"):
        return "error"
    if g in ("warning", "warn"):
        return "warning"
    if g in ("success", "ok", "done", "info"):
        return "error" if ERR.search(text or "") and g != "success" else ("success" if g else _status(text))
    if ERR.search(text or ""):
        return "error"
    if WARN.search(text or ""):
        return "warning"
    return "success"


def _stringify(v):
    if isinstance(v, str):
        return v
    try:
        return json.dumps(v, ensure_ascii=False)[:1200]
    except Exception:
        return str(v)[:1200]


def _from_dicts(items):
    steps = []
    for i, d in enumerate(items):
        if not isinstance(d, dict):
            steps.append({"step": i + 1, "action": "entry", "output": _stringify(d)[:1200],
                          "status": _status(_stringify(d))})
            continue
        act = next((str(d[k]) for k in ACT_KEYS if d.get(k) not in (None, "")), "step")
        out = next((_stringify(d[k]) for k in OUT_KEYS if d.get(k) not in (None, "")), "")
        if not out:
            rest = {k: v for k, v in d.items() if k not in ACT_KEYS}
            out = _stringify(rest)
        err = d.get("error")
        st = _status(out + " " + _stringify(err or ""), d.get("status") or d.get("level"))
        s = {"step": d.get("step", i + 1), "action": act[:60], "output": out[:1200], "status": st}
        if err:
            s["error"] = _stringify(err)[:200]
            s["status"] = "error"
        steps.append(s)
    return steps


def _from_text(raw):
    lines = [l.rstrip() for l in raw.splitlines()]
    blocks, cur = [], []
    head = re.compile(r"^\s*(step\s*\d+|\d+[\.\):]|\[?\d{4}-\d\d-\d\d|\[?\d\d:\d\d(:\d\d)?|"
                      r"(user|assistant|system|tool|agent|human|ai|observation|thought|action)\s*[:>])",
                      re.I)
    for l in lines:
        if not l.strip():
            continue
        if head.match(l) and cur:
            blocks.append(cur); cur = []
        cur.append(l)
    if cur:
        blocks.append(cur)
    if len(blocks) < 2 and len(lines) >= 2:
        blocks = [[l] for l in lines if l.strip()]
    steps = []
    for i, b in enumerate(blocks):
        txt = " ".join(x.strip() for x in b)
        m = re.match(r"^\s*(?:step\s*\d+\s*[:\-]?|\d+[\.\):])?\s*"
                     r"(user|assistant|system|tool|agent|human|ai|observation|thought|action)?\s*[:>]?\s*(.*)$",
                     txt, re.I)
        act = (m.group(1) or "line").lower() if m else "line"
        out = (m.group(2) if m and m.group(2) else txt)
        steps.append({"step": i + 1, "action": act, "output": out[:1200], "status": _status(txt)})
    return steps


def _ensure_failure(steps):
    """The council needs to know where it failed. If nothing is marked, say so."""
    note = None
    if steps and not any(s["status"] == "error" for s in steps):
        warn = [s for s in steps if s["status"] == "warning"]
        target = warn[-1] if warn else steps[-1]
        target["status"] = "error"
        target.setdefault("error", "no explicit error marker; flagged as the likely failure point")
        note = "no step was marked as an error; step {} was flagged as the likely failure point".format(target["step"])
    return steps, note


MODEL_PROMPT = """Convert the agent log below into a JSON array of steps.
Each step: {"step": int, "action": short name, "output": what happened, "status": "success"|"warning"|"error"}.
Mark the step where the agent went wrong as "error". Return ONLY the JSON array, nothing else."""


def normalise(raw, complete_fn=None):
    """
    Returns {"trace": [...], "method": "json"|"jsonl"|"text"|"model",
             "meta": {...}, "note": str|None, "detail": str}
    """
    raw = (raw or "").strip()
    meta, method, steps = {}, None, None
    if not raw:
        return {"trace": [], "method": "empty", "meta": {}, "note": "nothing was supplied", "detail": ""}

    try:
        d = json.loads(raw)
        method = "json"
        if isinstance(d, dict):
            for k in META_KEYS:
                if d.get(k):
                    meta[k] = d[k] if k == "failure_type" else _stringify(d[k])[:600]
            lst = next((d[k] for k in LIST_KEYS if isinstance(d.get(k), list) and d[k]), None)
            steps = _from_dicts(lst) if lst is not None else _from_dicts([d])
        elif isinstance(d, list):
            steps = _from_dicts(d)
    except Exception:
        pass

    if steps is None:
        rows = []
        for l in raw.splitlines():
            l = l.strip()
            if not l:
                continue
            try:
                rows.append(json.loads(l))
            except Exception:
                rows = None
                break
        if rows:
            method, steps = "jsonl", _from_dicts(rows)

    if steps is None:
        steps = _from_text(raw)
        method = "text"
        if len(steps) < 2 and complete_fn is not None:
            try:
                out = complete_fn(MODEL_PROMPT, raw[:6000])
                arr = json.loads(out[out.find("["):out.rfind("]") + 1])
                if isinstance(arr, list) and arr:
                    steps, method = _from_dicts(arr), "model"
            except Exception:
                pass

    steps, note = _ensure_failure(steps or [])
    detail = {"json": "parsed by rules — JSON", "jsonl": "parsed by rules — JSON lines",
              "text": "parsed by rules — plain text log", "model": "converted by the model — check it"
              }.get(method, method)
    return {"trace": steps, "method": method, "meta": meta, "note": note, "detail": detail}