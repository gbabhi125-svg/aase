"""
AASE - Figure 4: Sequence Diagram for "Diagnose and Repair a Failing Trace"
UML-style lifelines with activation bars, rendered with matplotlib.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

fig, ax = plt.subplots(figsize=(10.5, 8.6), dpi=300)
ax.set_xlim(0, 13)
ax.set_ylim(0, 13.5)
ax.axis("off")

FONT = "DejaVu Sans"
NAVY = "#1b2a4a"
DARK = "#17202b"
GREY = "#5a6472"

actors = [
    ("Operator\nConsole", 0.9),
    ("FastAPI\nServer", 2.9),
    ("Prosecutor/\nDefender/Coroner", 5.1),
    ("Strategy\nSelector + Surgeon", 7.4),
    ("Regression\nGate", 9.6),
    ("Repair\nLedger", 11.1),
    ("LLM\nProvider", 12.4),
]

TOP = 13.0
BOTTOM = 0.6
for name, x in actors:
    ax.add_patch(Rectangle((x - 0.78, TOP - 0.55), 1.56, 0.55, linewidth=1.2,
                            edgecolor=NAVY, facecolor="#eef1f8"))
    ax.text(x, TOP - 0.28, name, ha="center", va="center", fontsize=7.0,
            family=FONT, color=DARK)
    ax.plot([x, x], [TOP - 0.55, BOTTOM], color=GREY, lw=0.9, linestyle="dashed")

def act(x, y0, y1, w=0.11):
    ax.add_patch(Rectangle((x - w / 2, y0), w, y1 - y0, facecolor="#d7e0f2",
                            edgecolor=NAVY, linewidth=0.9))

def msg(x1, x2, y, text, dashed=False, fs=6.9):
    ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>", mutation_scale=9,
                                  color=DARK, linewidth=1.0,
                                  linestyle=("dashed" if dashed else "solid")))
    mx = (x1 + x2) / 2
    ax.text(mx, y + 0.1, text, ha="center", fontsize=fs, family=FONT, color=DARK)

xO, xS, xC, xT, xG, xL, xP = [a[1] for a in actors]

act(xO, 11.9, 12.4)
act(xS, 10.3, 12.4)
msg(xO, xS, 12.15, "1. submit trace(JSON)")

act(xC, 10.5, 11.9)
msg(xS, xC, 11.85, "2. runCouncil(trace)")

act(xP, 10.6, 11.6)
msg(xC, xP, 11.55, "2a. generate(prompt)")
msg(xP, xC, 11.35, "2b. hypothesis/root-cause", dashed=True)

msg(xC, xS, 11.1, "3. diagnosis report")

act(xL, 9.4, 10.2)
msg(xS, xL, 9.95, "4. queryLedger(embedding)")
msg(xL, xS, 9.7, "4a. nearest-match / miss", dashed=True)

act(xT, 8.4, 9.4)
msg(xS, xT, 9.15, "5. selectStrategy + draftFix")
act(xP, 8.6, 9.3)
msg(xT, xP, 9.05, "5a. generate(repair patch)")
msg(xP, xT, 8.85, "5b. candidate fix", dashed=True)
msg(xT, xS, 8.55, "6. proposed repair")

act(xG, 7.3, 8.4)
msg(xS, xG, 8.15, "7. verify(fix, task + regression suite)")
msg(xG, xG, 7.85, "7a. re-execute target + held-out cases")
msg(xG, xS, 7.5, "8. accept / rollback / reject", dashed=True)

act(xL, 6.5, 7.3)
msg(xS, xL, 7.05, "9. recordOutcome(fix, verdict)")

act(xO, 5.9, 6.5)
msg(xS, xO, 6.3, "10. diagnosis + repair result (SSE)")

ax.text(6.4, 5.4,
        "alt  [Check Passes? == No]  ->  run diagnostic council\n"
        "alt  [Ledger Hit? == Yes]   ->  apply stored fix directly (skip council)\n"
        "alt  [Regression Gate fails]->  roll back / reject, report as limitation",
        fontsize=7.4, family=FONT, color=GREY, ha="center",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#fdf6e3", edgecolor="#8a4b08", linewidth=0.8))

ax.text(6.5, 13.35, "Sequence Diagram -- Diagnose-and-Repair Interaction", ha="center",
        fontsize=12.5, fontweight="bold", color=NAVY, family=FONT)

plt.tight_layout()
plt.savefig("/home/claude/report/figs/fig4_sequence.png", dpi=300, bbox_inches="tight")
print("saved fig4_sequence.png")
