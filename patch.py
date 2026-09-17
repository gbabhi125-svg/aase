"""patch.py — applies the two fixes. Run once, then delete."""
import os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
changed = []

# ── 1. run_environments.py imports HierarchicalClassifier but never uses it ──
p = os.path.join(BASE, "scripts", "run_environments.py")
s = open(p, encoding="utf-8").read()
if "from src.hierarchical import" in s:
    s = re.sub(r"^from src\.hierarchical import.*\n", "", s, flags=re.M)
    changed.append("run_environments.py: removed unused hierarchical import")

# ── 2. add --source to both scripts ──
def add_source(path, sig_old, sig_new, call_old, call_new, name):
    out = []
    t = open(path, encoding="utf-8").read()
    if "--source" in t:
        return t, None
    t = t.replace(sig_old, sig_new)
    old = '    recs = [r for r in load(path) if r.get("Failure_Present") == "Yes"]'
    new = (old + "\n"
           '    if source:\n'
           '        recs = [r for r in recs if r.get("_dataset") == source]\n'
           '        if not recs:\n'
           '            console.print("[red]No records with _dataset == \'{}\'. Run "\n'
           '                          "build_dataset.py and check its source table.[/red]"\n'
           '                          .format(source)); return\n'
           '        console.print("[dim]filtered to {} traces[/dim]".format(source))')
    if old in t:
        t = t.replace(old, new)
    t = t.replace('    a = ap.parse_args()',
                  '    ap.add_argument("--source", default="", '
                  'choices=["", "synthetic", "real"])\n    a = ap.parse_args()')
    t = t.replace(call_old, call_new)
    return t, "{}: added --source".format(name)

s, note = add_source(
    p,
    "def main(n, only, price, delay):",
    "def main(n, only, price, delay, source=''):",
    "main(a.n, a.only, a.price, a.delay)",
    "main(a.n, a.only, a.price, a.delay, a.source)",
    "run_environments.py")
if note:
    changed.append(note)
open(p, "w", encoding="utf-8").write(s)

p2 = os.path.join(BASE, "scripts", "run_ablation.py")
s2, note2 = add_source(
    p2,
    "def main(n, price, delay, only):",
    "def main(n, price, delay, only, source=''):",
    "main(a.n, a.price, a.delay, a.only)",
    "main(a.n, a.price, a.delay, a.only, a.source)",
    "run_ablation.py")
if note2:
    changed.append(note2)
open(p2, "w", encoding="utf-8").write(s2)

# ── verify ──
import ast
for f in ("scripts/run_environments.py", "scripts/run_ablation.py"):
    try:
        ast.parse(open(os.path.join(BASE, f), encoding="utf-8").read())
        print("  OK   {}".format(f))
    except SyntaxError as e:
        print("  FAIL {}  line {}: {}".format(f, e.lineno, e.msg))
        sys.exit(1)

print()
for c in changed:
    print("  " + c)
print("\nNow run:")
print("  python scripts/run_environments.py --n 3 --source real")
print("  python scripts/run_ablation.py --n 3 --source real")