"""
scripts/make_graphs.py — Task 10. Every graph, generated from stored results.

Nothing here invents a value. Each figure reads a JSON file written by an
experiment; if that file is absent the figure is skipped and reported as
skipped. Pure-Python SVG, so there is no matplotlib dependency.

    python scripts/make_graphs.py
"""
import os, sys, json, math, time, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rich.console import Console
from rich.table import Table

console = Console(); BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data"); OUT = os.path.join(DATA, "graphs")

INK="#1A1A1A"; MUT="#5A5A5A"; GRID="#E4E4DE"; BG="#FFFFFF"
PAL=["#1B4D3E","#2C4A7C","#9B2C2C","#8A5200","#5B3E86","#0F6E6E","#7A4E1D"]

def load(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p): return None
    try: return json.load(open(p))
    except Exception: return None

def _svg(w,h,body,title,sub=""):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
      'viewBox="0 0 {w} {h}" font-family="Calibri,sans-serif">'
      '<rect width="{w}" height="{h}" fill="{bg}"/>'
      '<text x="42" y="34" font-size="17" font-weight="700" fill="{ink}">{t}</text>'
      '<text x="42" y="54" font-size="12" fill="{mut}">{s}</text>{b}</svg>').format(
      w=w,h=h,bg=BG,ink=INK,mut=MUT,t=title,s=sub,b=body)

def bar(path,title,labels,series,snames=None,sub="",ymax=None,fmt="{:.0f}"):
    if not labels or not series or not any(series): return False
    W,H,P=940,440,78
    ymax=ymax or max(max(s) for s in series if s) or 1
    ymax=ymax*1.15
    bw=(W-2*P)/max(1,len(labels)); gw=bw/(len(series)+0.6)
    b=[]
    for i in range(6):
        y=H-P-(H-2*P-30)*i/5
        b.append('<line x1="{}" y1="{:.0f}" x2="{}" y2="{:.0f}" stroke="{}"/>'.format(P,y,W-P,y,GRID))
        b.append('<text x="{}" y="{:.0f}" font-size="10" fill="{}" text-anchor="end">{}</text>'.format(
            P-8,y+3,MUT,fmt.format(ymax*i/5)))
    for si,s in enumerate(series):
        for i,v in enumerate(s):
            if v is None: continue
            hh=(H-2*P-30)*(v/ymax); x=P+i*bw+gw*si+gw*0.3; y=H-P-hh
            b.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" fill="{}" rx="2"/>'.format(
                x,y,gw*0.85,max(hh,1),PAL[si%len(PAL)]))
            b.append('<text x="{:.1f}" y="{:.1f}" font-size="9.5" fill="{}" text-anchor="middle">{}</text>'.format(
                x+gw*0.42,y-4,MUT,fmt.format(v)))
    for i,l in enumerate(labels):
        b.append('<text x="{:.1f}" y="{}" font-size="10" fill="{}" text-anchor="middle" '
                 'transform="rotate(-18 {:.1f} {})">{}</text>'.format(
            P+i*bw+bw/2,H-P+18,MUT,P+i*bw+bw/2,H-P+18,str(l)[:18]))
    if snames:
        for i,nm in enumerate(snames):
            b.append('<rect x="{}" y="{}" width="11" height="11" fill="{}" rx="2"/>'.format(
                P+i*150,H-26,PAL[i%len(PAL)]))
            b.append('<text x="{}" y="{}" font-size="11" fill="{}">{}</text>'.format(
                P+i*150+16,H-16,MUT,nm[:20]))
    open(path,"w",encoding="utf-8").write(_svg(W,H,"".join(b),title,sub)); return True

def line(path,title,xs,series,snames,sub="",ylab=""):
    if not xs or not series: return False
    W,H,P=940,420,78
    flat=[v for s in series for v in s if v is not None]
    if not flat: return False
    ymax=max(flat)*1.2 or 1
    b=[]
    for i in range(6):
        y=H-P-(H-2*P-20)*i/5
        b.append('<line x1="{}" y1="{:.0f}" x2="{}" y2="{:.0f}" stroke="{}"/>'.format(P,y,W-P,y,GRID))
        b.append('<text x="{}" y="{:.0f}" font-size="10" fill="{}" text-anchor="end">{:.0f}</text>'.format(P-8,y+3,MUT,ymax*i/5))
    sx=(W-2*P)/max(1,len(xs)-1) if len(xs)>1 else 0
    for si,s in enumerate(series):
        pts=[]
        for i,v in enumerate(s):
            if v is None: continue
            x=P+i*sx; y=H-P-(H-2*P-20)*(v/ymax); pts.append((x,y))
        if not pts: continue
        b.append('<polyline points="{}" fill="none" stroke="{}" stroke-width="2.4"/>'.format(
            " ".join("{:.1f},{:.1f}".format(*p) for p in pts),PAL[si%len(PAL)]))
        for x,y in pts:
            b.append('<circle cx="{:.1f}" cy="{:.1f}" r="3.4" fill="{}"/>'.format(x,y,PAL[si%len(PAL)]))
    for i,x in enumerate(xs):
        b.append('<text x="{:.1f}" y="{}" font-size="10" fill="{}" text-anchor="middle">{}</text>'.format(
            P+i*sx,H-P+18,MUT,str(x)[:12]))
    for i,nm in enumerate(snames):
        b.append('<rect x="{}" y="{}" width="11" height="11" fill="{}" rx="2"/>'.format(P+i*190,H-26,PAL[i%len(PAL)]))
        b.append('<text x="{}" y="{}" font-size="11" fill="{}">{}</text>'.format(P+i*190+16,H-16,MUT,nm[:24]))
    if ylab: b.append('<text x="14" y="{}" font-size="11" fill="{}" transform="rotate(-90 14 {})">{}</text>'.format(H/2,MUT,H/2,ylab))
    open(path,"w",encoding="utf-8").write(_svg(W,H,"".join(b),title,sub)); return True

def heat(path,title,cm,labels,sub=""):
    present=[l for l in labels if sum(cm.get(l,{}).values()) or any(cm.get(a,{}).get(l,0) for a in labels)]
    if not present: return False
    n=len(present); cell=54; P=168; W=P+n*cell+40; H=96+n*cell+60
    mx=max((cm[a][b] for a in present for b in present), default=1) or 1
    b=[]
    for i,a in enumerate(present):
        b.append('<text x="{}" y="{}" font-size="10.5" fill="{}" text-anchor="end">{}</text>'.format(
            P-8,96+i*cell+cell/2+4,MUT,a[:20]))
        b.append('<text x="{}" y="{}" font-size="10" fill="{}" text-anchor="start" '
                 'transform="rotate(-42 {} 90)">{}</text>'.format(
            P+i*cell+cell/2,90,MUT,P+i*cell+cell/2,a[:16]))
    for i,a in enumerate(present):
        for j,c in enumerate(present):
            v=cm[a][c]; o=0.08+0.85*(v/mx) if v else 0.04
            col="#1B4D3E" if i==j else "#9B2C2C"
            b.append('<rect x="{}" y="{}" width="{}" height="{}" fill="{}" opacity="{:.2f}" stroke="#fff"/>'.format(
                P+j*cell,96+i*cell,cell-2,cell-2,col,o))
            if v: b.append('<text x="{}" y="{}" font-size="12" font-weight="600" fill="{}" text-anchor="middle">{}</text>'.format(
                P+j*cell+cell/2,96+i*cell+cell/2+4,"#fff" if o>0.5 else INK,v))
    b.append('<text x="{}" y="{}" font-size="11" fill="{}">predicted (columns) vs actual (rows)</text>'.format(P,H-22,MUT))
    open(path,"w",encoding="utf-8").write(_svg(W,H,"".join(b),title,sub)); return True

def main():
    os.makedirs(OUT, exist_ok=True)
    made=[]; skipped=[]
    envs=load("environments_results.json"); abl=load("ablation_results.json")
    evo=load("evolution_results.json"); fin=load("final_comparison.json")
    gen=load("generalisation_refuse_aase.json"); rank=load("ranked_results_real.json")

    # 1 confusion matrix
    if envs and "D" in envs.get("results",{}):
        r=envs["results"]["D"]
        if heat(os.path.join(OUT,"01_confusion_matrix.svg"),"Failure classification confusion matrix",
                r["confusion"],list(r["per_class"].keys()),
                "AASE multi-agent council, N={}".format(r["n"])): made.append("01_confusion_matrix.svg")
    else: skipped.append("01 confusion — needs environments_results.json")

    # 2 P/R/F1 by category
    if envs and "D" in envs.get("results",{}):
        pc=envs["results"]["D"]["per_class"]
        labs=[k for k in pc if pc[k]["support"]>0]
        if bar(os.path.join(OUT,"02_prf_by_category.svg"),"Precision, recall and F1 by failure category",
               labs,[[pc[k]["precision"] for k in labs],[pc[k]["recall"] for k in labs],
                     [pc[k]["f1"] for k in labs]],["precision","recall","F1"],
               "AASE council",ymax=1.0,fmt="{:.2f}"): made.append("02_prf_by_category.svg")
    else: skipped.append("02 P/R/F1 — needs environments_results.json")

    # 3 performance by method
    if envs:
        R=envs["results"]; ks=[k for k in ("A","B","C","D") if k in R]
        if ks and bar(os.path.join(OUT,"03_performance_by_method.svg"),
               "Classification performance by method",
               ["{} {}".format(k,R[k]["environment"][:14]) for k in ks],
               [[R[k]["accuracy"] for k in ks],[R[k]["macro_f1"] for k in ks],
                [R[k]["weighted_f1"] for k in ks]],["accuracy","macro-F1","weighted-F1"],
               "identical test traces",ymax=1.0,fmt="{:.2f}"): made.append("03_performance_by_method.svg")
    else: skipped.append("03 method comparison — needs environments_results.json")

    # 4 ablation
    if abl:
        R=abl["results"]; ks=[k for k in ("A0","A1","A2","A3","A4") if k in R]
        if ks and bar(os.path.join(OUT,"04_ablation.svg"),"AASE ablation — contribution of each agent",
               ["{} {}".format(k,R[k]["label"][:16]) for k in ks],
               [[R[k]["macro_f1"] for k in ks]],["macro-F1"],
               "same traces, agents removed one at a time",ymax=1.0,fmt="{:.2f}"): made.append("04_ablation.svg")
    else: skipped.append("04 ablation — needs ablation_results.json")

    # 5 repair success by category
    if evo:
        aase=next((c for c in evo["conditions"] if c["condition"].startswith("aase")),None)
        if aase:
            from collections import Counter
            acc=Counter(); att=Counter()
            for r in aase["log"]:
                if r.get("diagnosis"):
                    att[r["diagnosis"]]+=1
                    if r.get("decision")=="accepted": acc[r["diagnosis"]]+=1
            labs=sorted(att)
            if labs and bar(os.path.join(OUT,"05_repair_success_by_category.svg"),
                   "Repair success rate by failure category",labs,
                   [[round(acc[l]/att[l]*100,1) for l in labs]],["accepted %"],
                   "accepted = failing task passes AND regression stays clean",
                   ymax=100,fmt="{:.0f}"): made.append("05_repair_success_by_category.svg")
    else: skipped.append("05 repair by category — needs evolution_results.json")

    # 6 generalisation
    if gen:
        p=gen.get("probe",{}); c=gen.get("control",{})
        if p and bar(os.path.join(OUT,"06_generalisation.svg"),"Repair generalisation and collateral damage",
               ["probe (same mode)","control (unrelated)"],
               [[p.get("before",0),c.get("before",0)],[p.get("after",0),c.get("after",0)]],
               ["before repair","after repair"],
               "unseen tasks; control tasks must not regress",fmt="{:.0f}"): made.append("06_generalisation.svg")
    else: skipped.append("06 generalisation — needs generalisation_*.json")

    # 7 regression rate
    if evo:
        cs=evo["conditions"]
        if bar(os.path.join(OUT,"07_regression_rate.svg"),"Regression rate by condition",
               [c["condition"][:22] for c in cs],
               [[c["agent"]["rolled_back_regression"] for c in cs],
                [c["agent"]["accepted"] for c in cs]],["rolled back","accepted"],
               "rolled back = the repair broke a previously passing task",fmt="{:.0f}"):
            made.append("07_regression_rate.svg")
    else: skipped.append("07 regression — needs evolution_results.json")

    # 8,9,10 over time
    if evo:
        cs=evo["conditions"]; nb=max(len(c["blocks"]) for c in cs)
        xs=["block {}".format(i+1) for i in range(nb)]
        if line(os.path.join(OUT,"09_failure_rate_over_time.svg"),"Failure rate over time",
                xs,[c["blocks"] for c in cs],[c["condition"][:24] for c in cs],
                "lower is better","failure %"): made.append("09_failure_rate_over_time.svg")
        hits=[c["ledger_hits"] for c in cs]
        if bar(os.path.join(OUT,"08_ledger_hits.svg"),"Ledger hits and model calls saved",
               [c["condition"][:22] for c in cs],[hits,[c["calls_saved"] for c in cs]],
               ["ledger hits","calls saved"],"a hit costs zero model calls",fmt="{:.0f}"):
            made.append("08_ledger_hits.svg")
        if bar(os.path.join(OUT,"11_latency_by_condition.svg"),"Model calls by condition",
               [c["condition"][:22] for c in cs],[[c["calls"]["calls"] for c in cs]],
               ["model calls"],"total over the run",fmt="{:.0f}"): made.append("11_latency_by_condition.svg")
    else: skipped.append("08/09/11 over time — needs evolution_results.json")

    # 12,13 tokens and cost
    if envs:
        R=envs["results"]; ks=[k for k in ("A","B","C","D") if k in R]
        if ks and bar(os.path.join(OUT,"12_tokens_by_configuration.svg"),"Estimated token usage by configuration",
               ks,[[R[k]["tokens_total_est"] for k in ks]],["tokens (est)"],
               "estimated from payload size, not metered",fmt="{:.0f}"): made.append("12_tokens_by_configuration.svg")
        costs=[R[k]["cost_usd_est"] or 0 for k in ks]
        if ks and any(costs) and bar(os.path.join(OUT,"13_cost_by_configuration.svg"),"Estimated cost by configuration",
               ks,[costs],["USD (est)"],"from estimated tokens at the stated price",fmt="{:.4f}"):
            made.append("13_cost_by_configuration.svg")
    else: skipped.append("12/13 tokens and cost — needs environments_results.json")

    # 10 final comparison
    if fin:
        S=fin.get("systems",{}); ks=[k for k in ("S1","S2","S3","S4") if k in S]
        if ks and bar(os.path.join(OUT,"10_final_comparison.svg"),"Final comparative experiment",
               ks,[[S[k].get("task_success_rate_pct",0) for k in ks],
                   [S[k].get("repair_success_rate_pct",0) for k in ks]],
               ["task success %","repair success %"],"same evaluation set",ymax=100,fmt="{:.0f}"):
            made.append("10_final_comparison.svg")
    else: skipped.append("10 final comparison — needs final_comparison.json")

    t=Table(title="Graphs"); t.add_column("file",style="bold"); t.add_column("status",style="green")
    for m in sorted(made): t.add_row(m,"written")
    console.print(t)
    if skipped:
        console.print("\n[yellow]Skipped — the source experiment has not been run:[/yellow]")
        for s in skipped: console.print("  [dim]{}[/dim]".format(s))
    console.print("\n[green]{} figures -> data/graphs/[/green]".format(len(made)))
    console.print("[dim]Every value is read from a stored result file. Nothing is "
                  "generated for presentation.[/dim]")

if __name__ == "__main__":
    main()