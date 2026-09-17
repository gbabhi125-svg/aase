"""
scripts/run_heterogeneous_test.py

Is the Diagnosis Council adversarial, or is it one model wearing three
costumes?

Adnan et al. (ICECI 2026) evaluated five LLMs on 736 human-labelled
responses with Fleiss' kappa = 0.79. Cross-model verification reached 56%
against 36.4% for self-verification, p = 0.034. Models are systematically
lenient toward their own reasoning.

AASE's Prosecutor, Defender and Coroner currently share one model. If that
paper transfers, our "adversarial debate" is the self-verification leniency
bias in three costumes, and the architecture's power source is something
other than model diversity.

This runs the identical trace set twice — homogeneous, then heterogeneous —
and reports accuracy AND the rate at which the Prosecutor and Defender
actually reach opposing conclusions.

Either result is a contribution. If nothing moves, the adversarial claim
needs restating. If accuracy rises the way the paper predicts, that is a
directly-evidenced improvement with a citation behind it.

Requires a second provider key in .env (GEMINI_API_KEY is free-tier).

    python scripts/run_heterogeneous_test.py --n 10
"""
import os, sys, json, time, argparse, importlib
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError: pass
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console(); BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_traces(source, per_type):
    import src.parser as P
    m = {"injected": ("injected_manifest.json", "injected"),
         "real": ("real_failures_manifest.json", "real_failures")}[source]
    mp = os.path.join(BASE, "data", m[0])
    if not os.path.exists(mp): return []
    from collections import defaultdict
    by = defaultdict(list)
    for e in json.load(open(mp)):
        if e.get("failure_type") in P.FAILURE_TYPES: by[e["failure_type"]].append(e)
    picked = []
    for ft in P.FAILURE_TYPES:
        for e in by.get(ft, [])[:per_type]:
            for c in (os.path.join(BASE, e["file"]),
                      os.path.join(BASE, "data", m[1], ft, os.path.basename(e["file"]))):
                if os.path.exists(c):
                    try:
                        d = json.load(open(c))
                        picked.append({"id": e["trace_id"], "ft": ft,
                                       "trace": d.get("trace", []),
                                       "task": d.get("task") or d.get("question","")})
                    except Exception: pass
                    break
    return picked

def run_condition(traces, label, pins, delay):
    """pins: {'defender': 'gemini', ...}. Applied via env, then modules reloaded."""
    for a in ("prosecutor","defender","coroner","surgeon"):
        os.environ.pop("AGENT_PROVIDER_"+a.upper(), None)
    for a, p in (pins or {}).items():
        os.environ["AGENT_PROVIDER_"+a.upper()] = p

    import src.llm as L; importlib.reload(L)
    import src.council.prosecutor as MP; importlib.reload(MP)
    import src.council.defender as MD; importlib.reload(MD)
    import src.council.coroner as MC; importlib.reload(MC)
    from src.parser import parse_ranked_verdict, is_api_failure

    topo = L.council_topology(); L.reset_calls()
    console.print("\n[bold]{}[/bold]".format(label))
    for a, v in topo["placement"].items():
        if a != "surgeon":
            console.print("  {:<11} {}".format(a, v["model"]))

    pros_a, defe_a, coro = MP.ProsecutorAgent(), MD.DefenderAgent(), MC.CoronerAgent()
    hits = 0; scored = 0; opposed = 0; rows = []
    unknown = "unknown \u2014 determine from trace"

    for i, t in enumerate(traces):
        ts = json.dumps(t["trace"], indent=2)[:3000]
        pa = pros_a.analyze(ts, unknown, t["task"])
        da = defe_a.analyze(ts, unknown, t["task"])
        if is_api_failure(pa) or is_api_failure(da):
            console.print("  [red]{} excluded[/red]".format(t["id"])); continue
        fn = getattr(coro, "decide_ranked", coro.decide)
        vd = fn(ts, pa, da, unknown)
        if is_api_failure(vd):
            console.print("  [red]{} excluded[/red]".format(t["id"])); continue

        r = parse_ranked_verdict(vd)
        ok = (r["primary"] == t["ft"])
        scored += 1; hits += ok
        # do the two advocates actually land on opposite sides?
        opp = ("external" in da.lower() or "not the agent" in da.lower()) and \
              ("systemic" in pa.lower() or "prompt" in pa.lower() or "missing" in pa.lower())
        opposed += bool(opp)
        rows.append({"id": t["id"], "gt": t["ft"], "primary": r["primary"],
                     "correct": ok, "opposed": bool(opp),
                     "confidence": r["confidence"], "ambiguous": r["ambiguous"]})
        console.print("  [{}/{}] {:<16} -> {:<17} {}".format(
            i+1, len(traces), t["id"][:16], r["primary"],
            "[green]OK[/green]" if ok else "[yellow]miss[/yellow]"))
        if delay: time.sleep(delay)

    return {"label": label, "topology": topo, "scored": scored, "correct": hits,
            "accuracy_pct": round(hits/scored*100, 1) if scored else None,
            "opposed": opposed,
            "opposition_pct": round(opposed/scored*100, 1) if scored else None,
            "calls": L.call_stats(), "rows": rows}

def main(source, n, delay, alt):
    console.print(Panel("[bold cyan]Homogeneous vs heterogeneous council[/bold cyan]\n"
                        "[dim]does model diversity matter, or is the debate theatrical?[/dim]",
                        title="AASE"))
    traces = load_traces(source, n)
    if not traces:
        console.print("[red]No traces. Check data/ manifests.[/red]"); return
    console.print("[green]{} traces[/green]".format(len(traces)))

    A = run_condition(traces, "A — homogeneous (all three on one model)", {}, delay)
    B = run_condition(traces, "B — heterogeneous (Defender on {})".format(alt),
                      {"defender": alt}, delay)

    t = Table(title="Result")
    t.add_column("condition", style="bold"); t.add_column("N", style="white")
    t.add_column("accuracy", style="green"); t.add_column("advocates opposed", style="cyan")
    t.add_column("calls", style="dim")
    for c in (A, B):
        t.add_row(c["label"][:34], str(c["scored"]),
                  "{}/{} = {}%".format(c["correct"], c["scored"], c["accuracy_pct"]),
                  "{}%".format(c["opposition_pct"]), str(c["calls"]["calls"]))
    console.print(); console.print(t)

    if A["accuracy_pct"] is not None and B["accuracy_pct"] is not None:
        d = B["accuracy_pct"] - A["accuracy_pct"]
        do = (B["opposition_pct"] or 0) - (A["opposition_pct"] or 0)
        if abs(d) < 5 and abs(do) < 10:
            msg = ("[bold yellow]Model diversity changed little.[/bold yellow]\n\n"
                   "Accuracy moved {:+.1f} points and opposition {:+.1f}. Adnan et al.'s "
                   "cross-model effect did not reproduce here.\n\n"
                   "[dim]This is uncomfortable and worth reporting. It means the "
                   "council's contribution comes from the role prompts and the ordered "
                   "decision procedure rather than from independent models — which is a "
                   "different architectural claim from the one we have been making.[/dim]"
                   .format(d, do))
        elif d >= 5:
            msg = ("[bold green]Model diversity helps.[/bold green]\n\n"
                   "Accuracy rose {:+.1f} points and the advocates reached opposing "
                   "conclusions {:+.1f} points more often, in the direction Adnan et al. "
                   "predict. The council performs better when its members do not share "
                   "a model.".format(d, do))
        else:
            msg = "[bold]Accuracy fell {:+.1f} points.[/bold] Reported as measured.".format(d)
        console.print(Panel(msg, title="[bold]Finding[/bold]"))

    json.dump({"source": source, "A": A, "B": B, "alt_provider": alt,
               "generated": time.strftime("%Y-%m-%d %H:%M:%S")},
              open(os.path.join(BASE, "data", "heterogeneous_results.json"), "w"), indent=2)
    console.print("[green]Saved -> data/heterogeneous_results.json[/green]")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="real", choices=["real","injected"])
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--alt", default="gemini")
    ap.add_argument("--delay", type=float, default=0.0)
    a = ap.parse_args(); main(a.source, a.n, a.delay, a.alt)