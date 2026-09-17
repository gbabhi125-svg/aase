"""
scripts/run_ablation.py — Task 5. Does each specialised agent earn its place?

    A0  single diagnostic agent  (no council at all)
    A1  full AASE
    A2  AASE without Prosecutor
    A3  AASE without Defender
    A4  AASE without Coroner     (Prosecutor's verdict is taken directly)

Answers RQ3. This is the experiment a panel asks for first, and the one most
likely to produce an uncomfortable answer. If A0 matches A1, the council is
decorative and the report must say so.

    python scripts/run_ablation.py --n 5
"""
import os, sys, json, time, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError: pass
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from collections import defaultdict
from src.schema import FAILURE_TYPES, load
from src.metrics import classification_report, est_tokens
from src.parser import parse_failure_type, is_api_failure
from src.llm import safe_complete, provider, model_name
from src.council.prosecutor import ProsecutorAgent
from src.council.defender import DefenderAgent
from src.council.coroner import CoronerAgent

console = Console(); BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
UNK = "unknown \u2014 determine from trace"

SOLO = ("You diagnose LLM agent failures. Read the trace and name the single "
        "mechanism that caused it, using exactly one of: {}.\n\nOUTPUT:\n"
        "FAILURE_TYPE: <label>\nEVIDENCE: [one sentence]\nFIX: [one clause]"
        ).format(", ".join(FAILURE_TYPES))

def cfg_A0(ts, task, P, D, C):
    out = safe_complete(SOLO, "TRACE:\n{}\n\nTASK: {}".format(ts[:2600], task), 300,
                        "Solo", agent="coroner")
    if is_api_failure(out): return None, 1, 0
    ft, _ = parse_failure_type(out); return ft, 1, est_tokens(ts + out)

def _council(ts, task, P, D, C, use_p=True, use_d=True, use_c=True):
    calls = 0; pa = da = ""
    if use_p:
        pa = P.analyze(ts, UNK, task); calls += 1
        if is_api_failure(pa): return None, calls, 0
    if use_d:
        da = D.analyze(ts, UNK, task); calls += 1
        if is_api_failure(da): return None, calls, 0
    if not use_c:
        # no Coroner: take the Prosecutor's own conclusion
        src = pa or da
        if not src: return None, calls, 0
        ft, _ = parse_failure_type(src); return ft, calls, est_tokens(ts + src)
    vd = C.decide(ts, pa, da, UNK); calls += 1
    if is_api_failure(vd): return None, calls, 0
    ft, _ = parse_failure_type(vd); return ft, calls, est_tokens(ts + pa + da + vd)

CONFIGS = [
 ("A0", "single diagnostic agent", lambda *a: cfg_A0(*a)),
 ("A1", "full AASE", lambda *a: _council(*a, use_p=True, use_d=True, use_c=True)),
 ("A2", "no Prosecutor", lambda *a: _council(*a, use_p=False, use_d=True, use_c=True)),
 ("A3", "no Defender", lambda *a: _council(*a, use_p=True, use_d=False, use_c=True)),
 ("A4", "no Coroner", lambda *a: _council(*a, use_p=True, use_d=True, use_c=False)),
]

def main(n, price, delay, only, source=''):
    console.print(Panel("[bold cyan]AASE ablation[/bold cyan]\n"
                        "[dim]does each specialised agent contribute?\n"
                        "provider={} · model={}[/dim]".format(provider(), model_name()),
                        title="AASE"))
    path = os.path.join(DATA, "agent_failure_dataset.json")
    if not os.path.exists(path):
        console.print("[red]Run scripts/build_dataset.py first.[/red]"); return
    recs = [r for r in load(path) if r.get("Failure_Present") == "Yes"]
    if source:
        recs = [r for r in recs if r.get("_dataset") == source]
        if not recs:
            console.print("[red]No records with _dataset == '{}'. Run "
                          "build_dataset.py and check its source table.[/red]"
                          .format(source)); return
        console.print("[dim]filtered to {} traces[/dim]".format(source))
    by = defaultdict(list)
    for r in recs: by[r["Primary_Failure_Type"]].append(r)
    traces = []
    for ft in FAILURE_TYPES: traces.extend(by.get(ft, [])[:n])
    console.print("[green]{} traces[/green], identical across configurations\n".format(len(traces)))

    P, D, C = ProsecutorAgent(), DefenderAgent(), CoronerAgent()
    want = [c.strip().upper() for c in only.split(",")] if only else None
    results = {}

    for key, label, fn in CONFIGS:
        if want and key not in want: continue
        console.print("[bold]{} — {}[/bold]".format(key, label))
        yt, yp, lats, toks, calls_tot, excl = [], [], [], [], 0, 0
        for r in traces:
            ts = json.dumps(r.get("Tool_Calls", []), indent=2)
            ts += "\nAGENT RESPONSE: " + str(r.get("Agent_Response",""))[:400]
            ts += "\nACTUAL: " + str(r.get("Actual_Behaviour",""))[:300]
            t0 = time.time()
            pred, calls, tk = fn(ts, r.get("Task",""), P, D, C)
            calls_tot += calls
            if pred is None: excl += 1; continue
            yt.append(r["Ground_Truth_Label"]); yp.append(pred)
            lats.append(time.time() - t0); toks.append(tk)
            if delay: time.sleep(delay)
        if not yt:
            console.print("  [red]all excluded[/red]\n"); continue
        rep = classification_report(yt, yp, FAILURE_TYPES, lats, toks, price)
        rep.update({"config": key, "label": label, "model_calls": calls_tot,
                    "excluded": excl})
        results[key] = rep
        console.print("  macro-F1 {:.2f}   {} calls   median {}s\n".format(
            rep["macro_f1"], calls_tot, rep["latency_median_s"]))

    if not results: return
    t = Table(title="Ablation")
    for c in ("config","description","N","macro-F1","weighted-F1","calls","median s","tokens","cost"):
        t.add_column(c, style="bold" if c=="config" else "white")
    for key, label, _ in CONFIGS:
        if key not in results: continue
        r = results[key]
        t.add_row(key, label, str(r["n"]), "{:.2f}".format(r["macro_f1"]),
                  "{:.2f}".format(r["weighted_f1"]), str(r["model_calls"]),
                  str(r["latency_median_s"]), str(r["tokens_total_est"]),
                  "${}".format(r["cost_usd_est"]) if r["cost_usd_est"] else "—")
    console.print(); console.print(t)

    if "A1" in results:
        full = results["A1"]["macro_f1"]
        lines = []
        for key, label, _ in CONFIGS:
            if key in ("A1",) or key not in results: continue
            d = full - results[key]["macro_f1"]
            who = {"A0":"the whole council","A2":"the Prosecutor",
                   "A3":"the Defender","A4":"the Coroner"}[key]
            lines.append("  removing {:<18} costs {:+.2f} macro-F1".format(who, d))
        console.print(Panel(
            "Full AASE macro-F1 = {:.2f}\n\n".format(full) + "\n".join(lines) +
            "\n\n[dim]A component whose removal costs nothing is not earning its "
            "calls. Report that plainly if it is what the numbers say.[/dim]",
            title="[bold]Contribution of each agent[/bold]"))

    json.dump({"provider": provider(), "model": model_name(), "traces": len(traces),
               "price_per_m_usd": price, "results": results,
               "generated": time.strftime("%Y-%m-%d %H:%M:%S")},
              open(os.path.join(DATA, "ablation_results.json"), "w"), indent=2)
    console.print("[green]Saved -> data/ablation_results.json[/green]")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--price", type=float, default=0.20)
    ap.add_argument("--delay", type=float, default=0.0)
    ap.add_argument("--only", default="")
    ap.add_argument("--source", default="", choices=["", "synthetic", "real"])
    a = ap.parse_args(); main(a.n, a.price, a.delay, a.only, a.source)