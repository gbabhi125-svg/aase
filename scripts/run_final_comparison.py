"""
scripts/run_final_comparison.py — Task 11. The headline comparative table.

    S1  no repair
    S2  naive repair          accepted whenever the failing task passes
    S3  AASE without memory   regression-gated, ledger disabled
    S4  AASE full             regression-gated, ledger enabled

Reports task success, repair success, regression rate, false repair rate,
latency, tokens and cost. Answers RQ4, RQ6 and RQ7 in one table.

    python scripts/run_final_comparison.py --tasks 80
"""
import os, sys, re, json, time, random, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError: pass
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from src.regression import VersionedAgent, PromptVersion
from src.strategy import apply as apply_strategy
from src.metrics import repair_report, est_tokens
from src.parser import parse_failure_type, extract_fix, is_api_failure
from src.llm import safe_complete, provider, model_name, call_stats, reset_calls
from src.council.prosecutor import ProsecutorAgent
from src.council.defender import DefenderAgent
from src.council.coroner import CoronerAgent

sys.path.insert(0, os.path.join(BASE := os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
from run_evolution import make_task, run_agent, diagnose, BASE_PROMPT   # reuse one task generator

console = Console(); DATA = os.path.join(BASE, "data")

def system(name, tasks, repair, gate, ledger_on, P, D, C, delay, price):
    console.print("\n[bold]{}[/bold]".format(name))
    reset_calls()
    va = VersionedAgent(BASE_PROMPT)
    led = {}; hits = 0; saved = 0
    rows = []; lat = []; toks = 0

    for c in tasks:
        t0 = time.time()
        out = run_agent(va.prompt, c)
        if is_api_failure(out):
            rows.append({"id": c["id"], "excluded": True}); continue
        toks += est_tokens(va.prompt + c["task"] + c["tool"] + str(out))
        ok, why = c["check"](out, c)

        if ok and gate and c["kind"] == "pass" and len(va.suite) < 6:
            cc = dict(c)
            va.suite.add(c["id"], lambda p, cc=cc: run_agent(p, cc),
                         lambda o, cc=cc: cc["check"](o, cc))

        row = {"id": c["id"], "kind": c["kind"], "passed": ok,
               "attempted": False, "needed_repair": not ok}

        if not ok and repair:
            row["attempted"] = True
            sig = "{}|{}".format(c["kind"], c["task"][:40])
            if ledger_on and sig in led:
                ft, fix = led[sig]; hits += 1; saved += 3; row["ledger_hit"] = True
            else:
                ft, fix, _ = diagnose(c, out, why, P, D, C); row["ledger_hit"] = False
            if ft:
                st = apply_strategy(va.prompt, ft, fix or "")
                row["strategy"] = st["strategy"]; row["diagnosis"] = ft
                if gate:
                    o = va.propose_repair(st["after"], ft, st["strategy"], why,
                                          lambda p, cc=c: run_agent(p, cc),
                                          lambda x, cc=c: cc["check"](x, cc),
                                          clause=st["clause"])
                    row["decision"] = o.decision; row["target_passed"] = o.target_passed
                else:
                    o2 = run_agent(st["after"], c)
                    ok2 = (not is_api_failure(o2)) and c["check"](o2, c)[0]
                    if ok2:
                        v = PromptVersion(st["after"], len(va.versions)+1, ft, va.version)
                        v.decision = "accepted"; v.decision_reason = "naive"
                        v.strategy = st["strategy"]; va.versions.append(v); va.accepted += 1
                    row["decision"] = "accepted" if ok2 else "rejected"
                    row["target_passed"] = ok2
                if row.get("decision") == "accepted": led[sig] = (ft, fix)
            else:
                row["decision"] = "rejected"; row["target_passed"] = False
        lat.append(time.time() - t0); rows.append(row)
        if delay: time.sleep(delay)

    scored = [r for r in rows if not r.get("excluded")]
    passed = sum(1 for r in scored if r.get("passed"))
    rr = repair_report(scored)
    st = call_stats()
    lat_s = sorted(lat)
    return {"system": name, "tasks": len(scored),
            "task_success_rate_pct": round(passed/max(1,len(scored))*100, 1),
            **rr, "ledger_hits": hits, "calls_saved": saved,
            "model_calls": st["calls"],
            "latency_median_s": round(lat_s[len(lat_s)//2], 2) if lat_s else None,
            "tokens_est": toks,
            "cost_usd_est": round(toks/1_000_000*price, 5) if price else None,
            "versions": va.stats(), "rows": rows}

def main(n, delay, price, seed):
    console.print(Panel("[bold cyan]Final comparative experiment[/bold cyan]\n"
                        "[dim]{} tasks · provider={} · model={}[/dim]".format(
                            n, provider(), model_name()), title="AASE"))
    rng = random.Random(seed)
    tasks = [make_task(i, rng) for i in range(n)]
    P, D, C = ProsecutorAgent(), DefenderAgent(), CoronerAgent()

    S = {}
    S["S1"] = system("S1 no repair", tasks, False, False, False, P,D,C, delay, price)
    S["S2"] = system("S2 naive repair", tasks, True, False, True, P,D,C, delay, price)
    S["S3"] = system("S3 AASE, no memory", tasks, True, True, False, P,D,C, delay, price)
    S["S4"] = system("S4 AASE full", tasks, True, True, True, P,D,C, delay, price)

    t = Table(title="Final comparison")
    for c in ("system","tasks","task success","repair success","regression","false repair",
              "ledger hits","calls","median s","tokens","cost"):
        t.add_column(c, style="bold" if c=="system" else "white")
    for k in ("S1","S2","S3","S4"):
        r = S[k]
        t.add_row(r["system"], str(r["tasks"]),
                  "{}%".format(r["task_success_rate_pct"]),
                  "{}%".format(r["repair_success_rate_pct"]),
                  "{}%".format(r["regression_rate_pct"]),
                  "{}%".format(r["false_repair_rate_pct"]),
                  str(r["ledger_hits"]), str(r["model_calls"]),
                  str(r["latency_median_s"]), str(r["tokens_est"]),
                  "${}".format(r["cost_usd_est"]) if r["cost_usd_est"] else "—")
    console.print(); console.print(t)

    console.print(Panel(
        "S2 will often show the highest repair success rate. It is not the best "
        "system — it is the one that never checks what it broke. Compare S2's "
        "repair success against S4's regression rate to see the difference.\n\n"
        "S4 against S3 isolates the ledger: same gate, memory on versus off. The "
        "difference is model calls saved, not accuracy.\n\n"
        "[dim]Every figure is computed from raw counts. Tokens are estimated from "
        "payload size and labelled as estimates.[/dim]",
        title="[bold]How to read this[/bold]"))

    json.dump({"provider": provider(), "model": model_name(), "tasks": n,
               "seed": seed, "price_per_m_usd": price, "systems": S,
               "generated": time.strftime("%Y-%m-%d %H:%M:%S")},
              open(os.path.join(DATA, "final_comparison.json"), "w"), indent=2)
    console.print("[green]Saved -> data/final_comparison.json[/green]")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=int, default=80)
    ap.add_argument("--delay", type=float, default=0.0)
    ap.add_argument("--price", type=float, default=0.20)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args(); main(a.tasks, a.delay, a.price, a.seed)