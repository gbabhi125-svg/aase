"""
scripts/run_final_comparison.py — Task 11. The headline comparative table.

    S1  no repair
    S2  naive repair          accepted whenever the failing task passes
    S3  AASE without memory   regression-gated, ledger disabled
    S4  AASE full             regression-gated, ledger enabled

Reports task success, repair success, regression rate, false repair rate,
latency, tokens and cost. Answers RQ4, RQ6 and RQ7 in one table.

The four systems must see the SAME tasks. If API failures exclude different
tasks from different systems the comparison is void, so the run reports the
scored count per system and warns when they diverge.

    python scripts/run_final_comparison.py --tasks 60 --delay 2
"""
import os, sys, json, time, random, argparse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "scripts"))

try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError: pass
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from src.regression import VersionedAgent, PromptVersion
from src.strategy import apply as apply_strategy
from src.metrics import repair_report, est_tokens
from src.parser import is_api_failure
from src.llm import provider, model_name, call_stats, reset_calls
from src.council.prosecutor import ProsecutorAgent
from src.council.defender import DefenderAgent
from src.council.coroner import CoronerAgent

# one task generator, one baseline prompt, shared with the evolution study
from run_evolution import make_task, run_agent, diagnose, BASE_PROMPT

console = Console(); DATA = os.path.join(BASE, "data")

def system(name, tasks, repair, gate, ledger_on, P, D, C, delay, price):
    console.print("\n[bold]{}[/bold]".format(name))
    reset_calls()
    va = VersionedAgent(BASE_PROMPT)
    led = {}; hits = saved = 0
    rows = []; lat = []; toks = 0; consec_api = 0

    for c in tasks:
        t0 = time.time()
        out = run_agent(va.prompt, c)
        if is_api_failure(out):
            consec_api += 1
            rows.append({"id": c["id"], "excluded": True, "reason": out[:40]})
            if consec_api >= 5:
                console.print("  [red]5 consecutive API failures — stopping[/red]")
                break
            if delay: time.sleep(delay)
            continue
        consec_api = 0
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
                        v.strategy = st["strategy"]; v.diagnosis = ft
                        v.modification = st["clause"]; v.target_result = True
                        va.versions.append(v); va.accepted += 1
                    else:
                        va.rejected += 1
                    row["decision"] = "accepted" if ok2 else "rejected"
                    row["target_passed"] = ok2
                if row.get("decision") == "accepted": led[sig] = (ft, fix)
            else:
                row["decision"] = "rejected"; row["target_passed"] = False
        lat.append(time.time() - t0); rows.append(row)
        if delay: time.sleep(delay)

    scored = [r for r in rows if not r.get("excluded")]
    excluded = [r for r in rows if r.get("excluded")]
    passed = sum(1 for r in scored if r.get("passed"))
    rr = repair_report(scored)
    st = call_stats()
    lat_s = sorted(lat)
    console.print("  {}/{} passed  ·  {} repairs attempted  ·  {} excluded  ·  {} calls".format(
        passed, len(scored), rr["repairs_attempted"], len(excluded), st["calls"]))
    return {"system": name, "tasks": len(scored), "excluded": len(excluded),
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
    for c in ("system","tasks","excl","task success","repair success","regression",
              "false repair","ledger hits","calls","median s","tokens","cost"):
        t.add_column(c, style="bold" if c=="system" else "white")
    for k in ("S1","S2","S3","S4"):
        r = S[k]
        t.add_row(r["system"], str(r["tasks"]), str(r["excluded"]),
                  "{}%".format(r["task_success_rate_pct"]),
                  "{}%".format(r["repair_success_rate_pct"]),
                  "{}%".format(r["regression_rate_pct"]),
                  "{}%".format(r["false_repair_rate_pct"]),
                  str(r["ledger_hits"]), str(r["model_calls"]),
                  str(r["latency_median_s"]), str(r["tokens_est"]),
                  "${}".format(r["cost_usd_est"]) if r["cost_usd_est"] else "—")
    console.print(); console.print(t)

    # ── validity checks, before anyone reads the numbers ──
    counts = [S[k]["tasks"] for k in ("S1","S2","S3","S4")]
    attempts = [S[k]["repairs_attempted"] for k in ("S2","S3","S4")]
    problems = []
    if max(counts) - min(counts) > 3:
        problems.append("The four systems were scored on different task counts "
                        "({}). API failures excluded different tasks from different "
                        "systems, so the comparison is not like-for-like. Re-run "
                        "with a larger --delay or fewer --tasks.".format(counts))
    if S["S1"]["task_success_rate_pct"] > 85:
        problems.append("S1 succeeded on {}% of tasks. The baseline barely fails, "
                        "so there is almost nothing to repair and every repair "
                        "column will read 0%. Weaken BASE_PROMPT in "
                        "scripts/run_evolution.py and re-run.".format(
                            S["S1"]["task_success_rate_pct"]))
    if sum(attempts) == 0:
        problems.append("No repairs were attempted in any condition, so the repair "
                        "columns carry no information.")

    if problems:
        console.print(Panel("\n\n".join("• " + p for p in problems),
                            title="[bold red]This run is not interpretable[/bold red]"))
    else:
        console.print(Panel(
            "S2 will often show the highest repair success rate. It is not the best "
            "system — it is the one that never checks what it broke. Compare S2's "
            "repair success against S4's regression rate to see the difference.\n\n"
            "S4 against S3 isolates the ledger: same gate, memory on versus off. "
            "The difference is model calls saved, not accuracy.\n\n"
            "[dim]Every figure is computed from raw counts. Tokens are estimated "
            "from payload size and labelled as estimates.[/dim]",
            title="[bold]How to read this[/bold]"))

    json.dump({"provider": provider(), "model": model_name(), "tasks": n,
               "seed": seed, "price_per_m_usd": price, "base_prompt": BASE_PROMPT,
               "validity_problems": problems, "systems": S,
               "generated": time.strftime("%Y-%m-%d %H:%M:%S")},
              open(os.path.join(DATA, "final_comparison.json"), "w"), indent=2)
    console.print("[green]Saved -> data/final_comparison.json[/green]")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=int, default=60)
    ap.add_argument("--delay", type=float, default=0.0)
    ap.add_argument("--price", type=float, default=0.20)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args(); main(a.tasks, a.delay, a.price, a.seed)