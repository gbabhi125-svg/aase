"""fix3.py — insert the source filter by locating the line, not matching it."""
import os, ast, sys, re

p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "scripts", "run_environments.py")
lines = open(p, encoding="utf-8").read().split("\n")

if any('_dataset") == source' in l for l in lines):
    print("filter already present"); sys.exit(0)

# find the line that builds recs from the dataset
idx = None
for i, l in enumerate(lines):
    if "recs" in l and "Failure_Present" in l:
        idx = i
        break

if idx is None:
    print("could not find the recs line. Paste these lines and I'll fix it:")
    for i, l in enumerate(lines):
        if "recs" in l or "load(path)" in l:
            print("  {:>4}: {}".format(i + 1, l))
    sys.exit(1)

indent = re.match(r"^(\s*)", lines[idx]).group(1)
block = [
 indent + 'if source:',
 indent + '    recs = [r for r in recs if r.get("_dataset") == source]',
 indent + '    if not recs:',
 indent + '        console.print("[red]No records with _dataset == \'{}\'. Run "',
 indent + '                      "build_dataset.py and check its source table.[/red]"',
 indent + '                      .format(source)); return',
 indent + '    console.print("[dim]filtered to {} traces[/dim]".format(source))',
]
lines[idx + 1:idx + 1] = block
out = "\n".join(lines)

try:
    ast.parse(out)
except SyntaxError as e:
    print("FAIL line {}: {}".format(e.lineno, e.msg)); sys.exit(1)

open(p, "w", encoding="utf-8").write(out)
print("inserted after line {}:".format(idx + 1))
print("  " + lines[idx].strip())
print("\npython scripts/run_environments.py --n 3 --source real")