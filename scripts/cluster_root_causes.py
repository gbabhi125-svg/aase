"""
scripts/cluster_root_causes.py

MAIN GAP 2 — is the seven-type taxonomy real, or imposed?

Every taxonomy in the reviewed literature is hand-written. Who&When defines
its categories. MAST defines fourteen failure modes. TRAIL defines its own.
AgentErrorTaxonomy defines its own. AASE defines seven. Not one is derived
from data.

Our own failure DNA run already suggested ours does not hold: six of seven
declared types overlapped in embedding space, leaving two geometrically
distinguishable groups rather than seven.

This script tests the same question from a different and more meaningful
direction. It clusters the ROOT_CAUSE text the Coroner emits on every
diagnosis, and the FIX text the Surgeon writes, rather than the failure
signatures. The reasoning:

    symptom space asks   what did the failure look like?
    cause space asks     what mechanism produced it?
    repair space asks    what clause made it stop?

Two failures wearing different labels but cured by the same clause share a
defect, whatever the labels say. Repair-equivalence is the only grouping
that matters for a system whose purpose is repair.

Lin et al. (ICASSP 2026) did exactly this in a different domain: their
contribution was not detecting hallucination but building a root-cause
taxonomy underneath the failure label, and showing that interpretation
improves mitigation. Nobody has done it for agent failures.

Zero API calls. Reads the ledger and any saved result files.

    python scripts/cluster_root_causes.py
    python scripts/cluster_root_causes.py --k 4
    python scripts/cluster_root_causes.py --field fix
"""

import os
import re
import sys
import json
import math
import glob
import time
import random
import argparse
from collections import defaultdict, Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.parser import FAILURE_TYPES, parse_field

console = Console()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")


# ══════════════════════════════════════════════════════════════════════
# Gather (failure_type, root_cause, fix) triples from everything on disk
# ══════════════════════════════════════════════════════════════════════

def from_ledger():
    rows = []
    try:
        from src.ledger.ledger import RepairLedger
        led = RepairLedger()
        if not getattr(led, "compatible", True):
            console.print("[yellow]Ledger embedder mismatch — run rebuild_ledger.py[/yellow]")
            return rows, None
        raw = led.collection.get(include=["metadatas", "documents"])
        metas = raw.get("metadatas", []) or []
        docs = raw.get("documents", []) or []
        for i, m in enumerate(metas):
            m = m or {}
            fix = docs[i] if i < len(docs) else ""
            rows.append({"failure_type": m.get("failure_type", "unknown"),
                         "root_cause": (m.get("root_cause") or "").strip(),
                         "fix": (fix or "").strip(),
                         "source": "ledger"})
        return rows, led
    except Exception as e:
        console.print("[yellow]Ledger unavailable ({}) — using saved files only[/yellow]"
                      .format(type(e).__name__))
        return rows, None


def from_result_files():
    """Coroner verdicts are stored verbatim in several result files."""
    rows = []
    for fp in glob.glob(os.path.join(DATA, "*.json")):
        try:
            d = json.load(open(fp))
        except Exception:
            continue
        buckets = []
        if isinstance(d, list):
            buckets.append(d)
        elif isinstance(d, dict):
            for k in ("all_results", "rows", "results"):
                v = d.get(k)
                if isinstance(v, list):
                    buckets.append(v)
        for rows_list in buckets:
            for r in rows_list:
                if not isinstance(r, dict):
                    continue
                verdict = r.get("verdict") or r.get("coroner") or r.get("raw") or ""
                ft = (r.get("diagnosed") or r.get("primary")
                      or r.get("failure_type") or r.get("actual") or "unknown")
                rc = (r.get("root_cause") or
                      (parse_field(verdict, "ROOT_CAUSE") if verdict else ""))
                fx = r.get("fix") or r.get("clause") or ""
                if rc or fx:
                    rows.append({"failure_type": ft, "root_cause": rc.strip(),
                                 "fix": str(fx).strip(),
                                 "source": os.path.basename(fp)})
    return rows


# ══════════════════════════════════════════════════════════════════════
# Embedding — reuse the ledger's embedder so nothing new is introduced
# ══════════════════════════════════════════════════════════════════════

def embedder(led):
    if led is not None:
        return lambda t: _tolist(led._embed(t)), getattr(led, "mode", "ledger")
    try:
        import ssl
        ssl._create_default_https_context = ssl._create_unverified_context
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer("all-MiniLM-L6-v2")
        return lambda t: m.encode(t).tolist(), "minilm"
    except Exception:
        return _bow_embed, "bag-of-words"


def _tolist(v):
    try:
        return v.tolist()
    except AttributeError:
        return list(v)


_VOCAB = {}


def _bow_embed(text, dim=256):
    """Deterministic fallback so the script always runs."""
    vec = [0.0] * dim
    for tok in re.findall(r"[a-z]{3,}", str(text).lower()):
        vec[hash(tok) % dim] += 1.0
    n = math.sqrt(sum(v * v for v in vec))
    return [v / n for v in vec] if n else vec


def cos(a, b):
    d = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return d / (na * nb) if na and nb else 0.0


# ══════════════════════════════════════════════════════════════════════
# k-means, pure Python
# ══════════════════════════════════════════════════════════════════════

def kmeans(X, k, iters=40, seed=7):
    rng = random.Random(seed)
    n, d = len(X), len(X[0])
    # k-means++ seeding
    cents = [X[rng.randrange(n)]]
    while len(cents) < k:
        dists = [min(1 - cos(x, c) for c in cents) for x in X]
        tot = sum(dists) or 1.0
        r = rng.random() * tot
        acc = 0.0
        for i, dd in enumerate(dists):
            acc += dd
            if acc >= r:
                cents.append(X[i])
                break
        else:
            cents.append(X[rng.randrange(n)])

    assign = [0] * n
    for _ in range(iters):
        moved = False
        for i, x in enumerate(X):
            best, bd = 0, -2.0
            for j, c in enumerate(cents):
                s = cos(x, c)
                if s > bd:
                    bd, best = s, j
            if assign[i] != best:
                assign[i] = best
                moved = True
        for j in range(k):
            members = [X[i] for i in range(n) if assign[i] == j]
            if members:
                cents[j] = [sum(m[t] for m in members) / len(members) for t in range(d)]
        if not moved:
            break
    return assign, cents


def silhouette(X, assign, k):
    """Mean silhouette over a sample, to pick k honestly."""
    n = len(X)
    idx = list(range(n))
    if n > 220:
        idx = random.Random(3).sample(idx, 220)
    groups = defaultdict(list)
    for i in range(n):
        groups[assign[i]].append(i)
    total = 0.0
    counted = 0
    for i in idx:
        own = groups[assign[i]]
        if len(own) < 2:
            continue
        a = sum(1 - cos(X[i], X[j]) for j in own if j != i) / (len(own) - 1)
        b = None
        for j in range(k):
            if j == assign[i] or not groups[j]:
                continue
            m = sum(1 - cos(X[i], X[t]) for t in groups[j]) / len(groups[j])
            b = m if b is None else min(b, m)
        if b is None:
            continue
        total += (b - a) / max(a, b) if max(a, b) else 0
        counted += 1
    return total / counted if counted else 0.0


# ══════════════════════════════════════════════════════════════════════

def main(field, kfix, kmax):
    console.print(Panel(
        "[bold cyan]Root-cause clustering[/bold cyan]\n"
        "[dim]Is the seven-type taxonomy real, or imposed?  ·  zero API calls[/dim]",
        title="AASE"))

    led_rows, led = from_ledger()
    file_rows = from_result_files()
    rows = [r for r in (led_rows + file_rows) if r.get(field)]

    if len(rows) < 10:
        console.print("[red]Only {} records carry a '{}' field.[/red]".format(len(rows), field))
        console.print("[dim]The Coroner emits ROOT_CAUSE on every verdict, but older "
                      "runs did not store it. Run a diagnosis experiment once, then "
                      "re-run this script, or try --field fix.[/dim]")
        return

    console.print("[bold]{}[/bold] records with a '{}' field".format(len(rows), field))
    by_src = Counter(r["source"] for r in rows)
    console.print("[dim]{}[/dim]\n".format(", ".join("{}={}".format(k, v)
                                                     for k, v in by_src.most_common(5))))

    emb, mode = embedder(led)
    console.print("[dim]embedder: {}[/dim]".format(mode))
    X = [emb(r[field]) for r in rows]
    labels = [r["failure_type"] for r in rows]

    # ── choose k honestly ────────────────────────────────────────────
    console.print("\n[bold]1. How many distinct mechanisms are present?[/bold]")
    t = Table(show_header=True)
    t.add_column("k", style="bold")
    t.add_column("silhouette", style="cyan")
    t.add_column("", style="dim")
    best_k, best_s = 2, -2.0
    scores = {}
    for k in range(2, kmax + 1):
        a, _ = kmeans(X, k)
        s = silhouette(X, a, k)
        scores[k] = s
        mark = ""
        if s > best_s:
            best_s, best_k = s, k
        t.add_row(str(k), "{:.3f}".format(s), mark)
    console.print(t)
    monotonic = all(scores[i] <= scores[i + 1] for i in range(2, kmax))
    console.print("  best silhouette at [bold]k = {}[/bold] ({:.3f})".format(best_k, best_s))
    console.print("  [dim]declared failure types: {}[/dim]".format(len(FAILURE_TYPES)))
    if monotonic:
        console.print("  [yellow]Silhouette rises monotonically, so the data does not "
                      "constrain k.[/yellow]")
        console.print("  [dim]This happens when the embedder is weak. Install "
                      "sentence-transformers for a semantic embedder, or set --k "
                      "explicitly and read the purity instead.[/dim]")

    k = kfix or best_k
    assign, _ = kmeans(X, k)

    # ── do clusters respect the declared labels? ─────────────────────
    console.print("\n[bold]2. Do the discovered mechanisms follow the declared types?[/bold]")
    grid = defaultdict(Counter)
    for i, c in enumerate(assign):
        grid[c][labels[i]] += 1

    ct = Table(title="cluster \u00d7 declared failure type")
    ct.add_column("cluster", style="bold")
    ct.add_column("n", style="white")
    ct.add_column("declared types present", style="cyan")
    ct.add_column("purity", style="green")
    purities = []
    for c in sorted(grid):
        counts = grid[c]
        n = sum(counts.values())
        top, topn = counts.most_common(1)[0]
        pur = topn / n
        purities.append(pur)
        spread = ", ".join("{} {}".format(v, kk) for kk, v in counts.most_common(4))
        ct.add_row(str(c), str(n), spread, "{:.0%} {}".format(pur, top))
    console.print(ct)

    mean_pur = sum(purities) / len(purities)
    console.print("  mean purity [bold]{:.0%}[/bold]".format(mean_pur))
    console.print("  [dim]100% would mean cause-space exactly reproduces the declared "
                  "taxonomy; lower means the mechanisms cut across the labels.[/dim]")

    # ── which declared types share a mechanism? ──────────────────────
    console.print("\n[bold]3. Which declared types share a mechanism?[/bold]")
    shared = defaultdict(set)
    for c in sorted(grid):
        present = [kk for kk, v in grid[c].items() if v >= 2 and kk in FAILURE_TYPES]
        if len(present) > 1:
            for p in present:
                shared[c].add(p)
    if shared:
        for c, s in shared.items():
            console.print("  cluster {}: [yellow]{}[/yellow]".format(c, ", ".join(sorted(s))))
        console.print("\n  [dim]These types are distinguished in the taxonomy but share "
                      "a mechanism in the data.[/dim]")
    else:
        console.print("  [green]none — every cluster is dominated by one declared type[/green]")

    # ── representative text per cluster ──────────────────────────────
    console.print("\n[bold]4. What is each discovered mechanism?[/bold]")
    for c in sorted(grid):
        members = [rows[i][field] for i in range(len(rows)) if assign[i] == c]
        # the member closest to the cluster mean is the readable exemplar
        idxs = [i for i in range(len(rows)) if assign[i] == c]
        if not idxs:
            continue
        d = len(X[0])
        mean = [sum(X[i][t] for i in idxs) / len(idxs) for t in range(d)]
        best_i = max(idxs, key=lambda i: cos(X[i], mean))
        console.print("\n  [bold cyan]cluster {}[/bold cyan]  ({} records, mostly {})"
                      .format(c, len(idxs), grid[c].most_common(1)[0][0]))
        console.print("    [dim]{}[/dim]".format(rows[best_i][field][:200]))

    # ── verdict ──────────────────────────────────────────────────────
    console.print()
    if k < len(FAILURE_TYPES) and mean_pur < 0.7:
        verdict = ("[bold yellow]The taxonomy is coarser than it claims.[/bold yellow]\n\n"
                   "{} mechanisms best explain the data against {} declared failure "
                   "types, and clusters are only {:.0%} pure with respect to those "
                   "labels. Several declared types share a mechanism.\n\n"
                   "If the council is being asked to separate categories that are not "
                   "separate, its run-to-run instability is a category problem rather "
                   "than a classifier problem."
                   .format(k, len(FAILURE_TYPES), mean_pur))
    elif mean_pur >= 0.7:
        verdict = ("[bold green]The taxonomy holds.[/bold green]\n\n"
                   "Clusters are {:.0%} pure with respect to the declared types, so "
                   "cause-space largely reproduces the taxonomy. The seven types "
                   "correspond to distinct mechanisms."
                   .format(mean_pur))
    else:
        verdict = ("[bold]Mixed.[/bold] {} mechanisms, {:.0%} purity. Some declared "
                   "types are distinct and some are not."
                   .format(k, mean_pur))
    console.print(Panel(verdict, title="[bold]Finding[/bold]"))

    out = {"field": field, "records": len(rows), "embedder": mode,
           "silhouette_by_k": {str(a): round(b, 4) for a, b in scores.items()},
           "best_k": best_k, "k_used": k, "silhouette_monotonic": monotonic,
           "declared_types": len(FAILURE_TYPES),
           "mean_purity": round(mean_pur, 4),
           "clusters": {str(c): dict(grid[c]) for c in grid},
           "shared_mechanisms": {str(c): sorted(s) for c, s in shared.items()},
           "generated": time.strftime("%Y-%m-%d %H:%M:%S")}
    fp = os.path.join(DATA, "root_cause_clusters_{}.json".format(field))
    json.dump(out, open(fp, "w"), indent=2)
    console.print("[green]Saved -> data/root_cause_clusters_{}.json[/green]".format(field))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", default="root_cause", choices=["root_cause", "fix"])
    ap.add_argument("--k", type=int, default=0, help="force a cluster count")
    ap.add_argument("--kmax", type=int, default=9)
    a = ap.parse_args()
    main(a.field, a.k, a.kmax)