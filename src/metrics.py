"""
src/metrics.py — the full metric set, computed once, used everywhere.

The guidelines are explicit: do not report only accuracy. Every classification
experiment reports accuracy, macro and weighted precision/recall/F1, the
per-class breakdown, a confusion matrix, latency, tokens and cost.

Token counts are ESTIMATED from payload sizes, not metered, and every
function that returns one says so. Cost follows from tokens and a stated
price, so it inherits the same caveat.
"""
from collections import defaultdict, Counter
from typing import List, Dict, Any, Optional

# ~4 characters per token is the standard rough conversion for English.
CHARS_PER_TOKEN = 4.0


def est_tokens(text: str) -> int:
    return int(len(str(text or "")) / CHARS_PER_TOKEN)


def confusion(y_true: List[str], y_pred: List[str], labels: List[str]):
    m = {a: {b: 0 for b in labels} for a in labels}
    for t, p in zip(y_true, y_pred):
        if t in m and p in m[t]:
            m[t][p] += 1
    return m


def per_class(y_true: List[str], y_pred: List[str], labels: List[str]):
    out = {}
    for lab in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p == lab)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != lab and p == lab)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p != lab)
        sup = sum(1 for t in y_true if t == lab)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        out[lab] = {"precision": round(prec, 4), "recall": round(rec, 4),
                    "f1": round(f1, 4), "support": sup, "tp": tp, "fp": fp, "fn": fn}
    return out


def classification_report(y_true, y_pred, labels,
                          latencies: Optional[List[float]] = None,
                          tokens: Optional[List[int]] = None,
                          price_per_m: float = 0.0) -> Dict[str, Any]:
    n = len(y_true)
    if n == 0:
        return {"n": 0}
    acc = sum(1 for t, p in zip(y_true, y_pred) if t == p) / n
    pc = per_class(y_true, y_pred, labels)
    present = [l for l in labels if pc[l]["support"] > 0]

    macro_p = sum(pc[l]["precision"] for l in present) / len(present) if present else 0
    macro_r = sum(pc[l]["recall"] for l in present) / len(present) if present else 0
    macro_f = sum(pc[l]["f1"] for l in present) / len(present) if present else 0
    tot = sum(pc[l]["support"] for l in present) or 1
    w_p = sum(pc[l]["precision"] * pc[l]["support"] for l in present) / tot
    w_r = sum(pc[l]["recall"] * pc[l]["support"] for l in present) / tot
    w_f = sum(pc[l]["f1"] * pc[l]["support"] for l in present) / tot

    lat = sorted(latencies or [])
    tk = tokens or []
    total_tokens = sum(tk)
    return {
        "n": n,
        "accuracy": round(acc, 4),
        "macro_precision": round(macro_p, 4), "macro_recall": round(macro_r, 4),
        "macro_f1": round(macro_f, 4),
        "weighted_precision": round(w_p, 4), "weighted_recall": round(w_r, 4),
        "weighted_f1": round(w_f, 4),
        "per_class": pc,
        "confusion": confusion(y_true, y_pred, labels),
        "latency_mean_s": round(sum(lat) / len(lat), 2) if lat else None,
        "latency_median_s": round(lat[len(lat) // 2], 2) if lat else None,
        "latency_p90_s": round(lat[int(len(lat) * 0.9)], 2) if lat else None,
        "tokens_total_est": total_tokens,
        "tokens_mean_est": round(total_tokens / len(tk), 1) if tk else None,
        "cost_usd_est": (round(total_tokens / 1_000_000 * price_per_m, 5)
                         if price_per_m else None),
        "token_note": "estimated from payload size at ~4 chars/token; not metered",
    }


def render_confusion(cm: Dict[str, Dict[str, int]], labels: List[str],
                     width: int = 9) -> str:
    present = [l for l in labels if sum(cm[l].values()) > 0 or
               any(cm[a][l] for a in labels)]
    short = {l: l[:width - 1] for l in present}
    head = " " * 18 + "".join("{:>{w}}".format(short[l], w=width) for l in present)
    lines = [head, " " * 18 + "-" * (width * len(present))]
    for a in present:
        row = "{:<18}".format(a[:17])
        for b in present:
            v = cm[a][b]
            row += "{:>{w}}".format(v if v else ".", w=width)
        lines.append(row)
    return "\n".join(lines)


def repair_report(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Repair-side metrics. `rows` carry: attempted, target_passed, decision
    ('accepted'/'rejected'/'rolled_back'), and optionally needed_repair.
    """
    att = [r for r in rows if r.get("attempted")]
    acc = [r for r in att if r.get("decision") == "accepted"]
    rb = [r for r in att if r.get("decision") == "rolled_back"]
    rej = [r for r in att if r.get("decision") == "rejected"]
    unnecessary = [r for r in att if r.get("needed_repair") is False]
    n = len(att) or 1
    return {
        "repairs_attempted": len(att),
        "accepted": len(acc), "rolled_back": len(rb), "rejected": len(rej),
        "repair_success_rate_pct": round(len(acc) / n * 100, 1),
        "regression_rate_pct": round(len(rb) / n * 100, 1),
        "false_repair_rate_pct": round(len(unnecessary) / n * 100, 1),
        "naive_success_rate_pct": round(
            sum(1 for r in att if r.get("target_passed")) / n * 100, 1),
        "note": ("naive success counts a repair as successful when the failing "
                 "task passes; repair_success additionally requires the "
                 "regression suite to stay clean"),
    }