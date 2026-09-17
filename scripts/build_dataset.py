"""
scripts/build_dataset.py — Task 2. Convert everything on disk into the
standard 15-field record, and report honestly what cannot be upgraded.

Archived traces carry no system prompt, so they cannot be replayed. Rather
than inventing one, those records are marked __NOT_IN_ARCHIVE__ and excluded
from any experiment that needs replay. The count is reported.

    python scripts/build_dataset.py
"""
import os, sys, json, glob, time, argparse
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from src.schema import (from_legacy, validate, replay_ready, save, FIELDS,
                        FAILURE_TYPES, DEFINITIONS)

console = Console(); BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")

SOURCES = [("injected_manifest.json", "injected", "synthetic"),
           ("real_failures_manifest.json", "real_failures", "real")]

def main(limit):
    console.print(Panel("[bold cyan]Standard Agent Failure Dataset[/bold cyan]\n"
                        "[dim]Task 2 — 15-field records, zero API calls[/dim]", title="AASE"))
    records = []; skipped = 0
    for mfile, folder, tag in SOURCES:
        mp = os.path.join(DATA, mfile)
        if not os.path.exists(mp):
            console.print("[yellow]missing {}[/yellow]".format(mfile)); continue
        try: entries = json.load(open(mp))
        except Exception as e:
            console.print("[red]{}: {}[/red]".format(mfile, e)); continue
        n = 0
        for e in entries:
            ft = e.get("failure_type")
            if ft not in FAILURE_TYPES: continue
            path = None
            for c in (os.path.join(BASE, e.get("file","")),
                      os.path.join(DATA, folder, ft, os.path.basename(e.get("file","")))):
                if c and os.path.exists(c): path = c; break
            if not path: skipped += 1; continue
            try: d = json.load(open(path))
            except Exception: skipped += 1; continue
            d["_source_file"] = os.path.relpath(path, BASE)
            rec = from_legacy(d)
            rec["_dataset"] = tag
            problems = validate(rec)
            if problems:
                rec["_validation_problems"] = problems
            records.append(rec); n += 1
            if limit and n >= limit: break
        console.print("  {:<12} {} records".format(tag, n))

    if not records:
        console.print("[red]Nothing converted. Check data/ manifests.[/red]"); return

    ready = [r for r in records if replay_ready(r)]
    bad = [r for r in records if r.get("_validation_problems")]
    by_type = Counter(r["Primary_Failure_Type"] for r in records)
    by_src = Counter(r["Failure_Source"] for r in records)

    t = Table(title="Dataset")
    t.add_column("measure", style="bold"); t.add_column("value", style="cyan")
    t.add_row("records", str(len(records)))
    t.add_row("fields per record", str(len(FIELDS)))
    t.add_row("files unreadable / missing", str(skipped))
    t.add_row("failing schema validation", str(len(bad)))
    t.add_row("replay-ready (have a system prompt)", "{} / {}".format(len(ready), len(records)))
    console.print(); console.print(t)

    tt = Table(title="By primary failure type")
    tt.add_column("type", style="bold"); tt.add_column("n", style="cyan")
    for ft in FAILURE_TYPES:
        tt.add_row(ft, str(by_type.get(ft, 0)))
    console.print(tt)

    console.print("\n[bold]Failure_Source[/bold]  " +
                  "  ".join("{}={}".format(k, v) for k, v in by_src.most_common()))

    save(records, os.path.join(DATA, "agent_failure_dataset.json"))
    console.print(Panel(
        "[bold]{}[/bold] records written with all 15 fields and the class "
        "definitions embedded.\n\n"
        "[yellow]{} of {} are NOT replay-ready[/yellow] — archived traces carry no "
        "system prompt, so they cannot be re-executed. Rather than inventing one, "
        "they are marked __NOT_IN_ARCHIVE__ and excluded from any experiment that "
        "needs replay.\n\n"
        "[dim]Failure_Source is 'Ambiguous' for every legacy record: the original "
        "data never recorded it. Running the hierarchical classifier is what "
        "populates it.[/dim]".format(len(records), len(records) - len(ready), len(records)),
        title="[bold]Result[/bold]"))
    console.print("[green]Saved -> data/agent_failure_dataset.json[/green]")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=0)
    main(ap.parse_args().limit)