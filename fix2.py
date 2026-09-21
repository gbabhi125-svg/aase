"""fix2.py — repair run_environments.py signature and source filter."""
import os, ast, sys

p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "scripts", "run_environments.py")
s = open(p, encoding="utf-8").read()

# 1. signature
if "def main(n, only, price, delay, source" not in s:
    s = s.replace("def main(n, only, price, delay):",
                  "def main(n, only, price, delay, source=''):")

# 2. source filter, if the manual edit did not land
anchor = '    recs = [r for r in load(path) if r.get("Failure_Present") == "Yes"]'
if anchor in s and 'r.get("_dataset") == source' not in s:
    s = s.replace(anchor, anchor + "\n"
        '    if source:\n'
        '        recs = [r for r in recs if r.get("_dataset") == source]\n'
        '        if not recs:\n'
        '            console.print("[red]No records with _dataset == \'{}\'. Run "\n'
        '                          "build_dataset.py and check its source table.[/red]"\n'
        '                          .format(source)); return\n'
        '        console.print("[dim]filtered to {} traces[/dim]".format(source))')

# 3. tidy the call line
s = s.replace("main(a.n, a.only, a.price, a.delay,a.source)",
              "main(a.n, a.only, a.price, a.delay, a.source)")

open(p, "w", encoding="utf-8").write(s)

try:
    ast.parse(s)
except SyntaxError as e:
    print("FAIL line {}: {}".format(e.lineno, e.msg)); sys.exit(1)

print("OK  signature :", "def main(n, only, price, delay, source" in s)
print("OK  filter    :", 'r.get("_dataset") == source' in s)
print("\npython scripts/run_environments.py --n 3 --source real")