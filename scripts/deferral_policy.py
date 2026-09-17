"""
scripts/deferral_policy.py

Our calibration experiment produced a negative result: stated confidence did
not predict correctness. The obvious response is to try to improve
calibration. We believe that is the wrong response.

Adnan et al. (ICECI 2026) found the same miscalibration and concluded it
matters for DEPLOYMENT. XAI-DCDA (SoutheastCon 2026) argues a diagnostic
agent should produce human-readable justifications precisely so a human can
be routed in. Both point at routing rather than at better confidence numbers.

So: treat the ambiguity flag as a ROUTING decision, not a metric. Where the
Coroner flags a trace, do not auto-repair — escalate it. Then measure the
trade-off between coverage and precision.

A system that repairs 60% of failures correctly and escalates the rest is
more deployable than one that attempts all of them at 34%.

Zero API calls. Re-analyses data already collected.

    python scripts/deferral_policy.py
"""
import os, sys, json, glob, time, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")


def load_rows():
    """Every scored diagnosis with a confidence or ambiguity signal."""
    rows = []
    for fp in glob.glob(os.path.join(DATA, "ranked_results_*.json")):
        try:
            d = json.load(open(fp))
        except Exception:
            continue
        for r in d.get("rows", []):
            if r.get("excluded"):
                continue
            if "top1" not in r:
                continue
            rows.append({"id": r.get("trace_id"), "gt": r.get("gt"),
                         "primary": r.get("primary"),
                         "top1": bool(r.get("top1")), "top2": bool(r.get("top2")),
                         "confidence": r.get("confidence", "unknown"),
                         "ambiguous": bool(r.get("ambiguous")),
                         "source": os.path.basename(fp)})
    return rows


def sweep(rows, policy):
    kept = [r for r in rows if not policy(r)]
    deferred = len(rows) - len(kept)
    if not kept:
        return 0.0, 0.0, 0, len(rows)
    correct = sum(1 for r in kept if r["top1"])
    coverage = len(kept) / len(rows) * 100
    precision = correct / len(kept) * 100
    return coverage, precision, correct, deferred


def main():
    console.print(Panel("[bold cyan]Deferral policy[/bold cyan]\n"
                        "[dim]coverage against precision  ·  zero API calls[/dim]",
                        title="AASE"))
    rows = load_rows()
    if len(rows) < 5:
        console.print("[red]Need ranked results. Run scripts/run_ranked_test.py first.[/red]")
        return

    base_c, base_p, base_n, _ = sweep(rows, lambda r: False)
    console.print("[bold]{}[/bold] scored diagnoses\n".format(len(rows)))

    POLICIES = [
        ("attempt everything (today)", lambda r: False),
        ("defer if flagged ambiguous", lambda r: r["ambiguous"]),
        ("defer if confidence is low", lambda r: r["confidence"] == "low"),
        ("defer if low or ambiguous", lambda r: r["ambiguous"] or r["confidence"] == "low"),
        ("defer unless confidence high", lambda r: r["confidence"] != "high"),
        ("defer unless high and unflagged",
         lambda r: r["confidence"] != "high" or r["ambiguous"]),
    ]

    t = Table(title="Routing policies")
    t.add_column("policy", style="bold")
    t.add_column("auto-handled", style="cyan")
    t.add_column("precision", style="green")
    t.add_column("escalated", style="yellow")
    t.add_column("vs baseline", style="white")
    best = None
    out_rows = []
    for name, fn in POLICIES:
        c, p, n, d = sweep(rows, fn)
        delta = p - base_p
        t.add_row(name, "{:.0f}%".format(c), "{:.0f}%".format(p), str(d),
                  ("{:+.0f} pts".format(delta) if name != POLICIES[0][0] else "—"))
        out_rows.append({"policy": name, "coverage_pct": round(c, 1),
                         "precision_pct": round(p, 1), "escalated": d})
        if c >= 25 and (best is None or p > best[1]):
            best = (name, p, c, d)
    console.print(t)

    console.print()
    if best and best[1] > base_p + 5:
        console.print(Panel(
            "[bold green]Deferral helps.[/bold green]\n\n"
            "'{}' handles {:.0f}% of failures automatically at {:.0f}% precision, "
            "against {:.0f}% when everything is attempted. The remaining {} "
            "diagnoses are escalated rather than acted on incorrectly.\n\n"
            "[dim]This converts the negative calibration result into an operating "
            "policy. The flag need not be well calibrated to be useful for "
            "routing \u2014 it only needs to separate hard cases from easy ones.[/dim]"
            .format(best[0], best[2], best[1], base_p, best[3]),
            title="[bold]Finding[/bold]"))
    else:
        console.print(Panel(
            "[bold yellow]Deferral does not help on this data.[/bold yellow]\n\n"
            "No policy raises precision meaningfully above the {:.0f}% baseline. "
            "The ambiguity flag and the confidence level do not separate the "
            "cases the council gets right from the ones it gets wrong.\n\n"
            "[dim]That is a negative result and is reported as such. It says the "
            "signal the Coroner emits is not informative for routing, which is a "
            "stronger statement than 'calibration was weak'.[/dim]".format(base_p),
            title="[bold]Finding[/bold]"))

    json.dump({"n": len(rows), "baseline_precision_pct": round(base_p, 1),
               "policies": out_rows, "generated": time.strftime("%Y-%m-%d %H:%M:%S")},
              open(os.path.join(DATA, "deferral_policy.json"), "w"), indent=2)
    console.print("[green]Saved -> data/deferral_policy.json[/green]")


if __name__ == "__main__":
    main()