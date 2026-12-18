"""
AASE - Figure 3: Use Case Diagram (UML-style, matplotlib primitives).
Actors: Operator (primary), Target Agent System (secondary/external).
Routing note: actor associations go only to the left-hand (primary) use
cases via a vertical spine to the left of the frame, so no line ever
cuts diagonally across an unrelated oval. Right-hand (paired) use cases
are reached by a short horizontal connector from their left-hand partner,
never directly from the actor.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle

fig, ax = plt.subplots(figsize=(9.2, 7.6), dpi=300)
ax.set_xlim(0, 11)
ax.set_ylim(0, 9)
ax.axis("off")

FONT = "DejaVu Sans"
NAVY = "#1b2a4a"
DARK = "#17202b"
GREY = "#5a6472"

ax.add_patch(Rectangle((2.1, 0.6), 7.0, 7.7, fill=False, linewidth=1.4, edgecolor=NAVY))
ax.text(5.6, 8.1, "AASE  (Agent Autopsy & Self-Evolution Engine)", ha="center",
        fontsize=10.5, fontweight="bold", color=NAVY, family=FONT)

def stick_actor(x, y, label):
    head = plt.Circle((x, y + 1.15), 0.18, fill=False, linewidth=1.4, edgecolor=DARK)
    ax.add_patch(head)
    ax.plot([x, x], [y + 0.97, y + 0.35], color=DARK, lw=1.4)
    ax.plot([x - 0.3, x + 0.3], [y + 0.75, y + 0.75], color=DARK, lw=1.4)
    ax.plot([x - 0.3, x], [y, y + 0.35], color=DARK, lw=1.4)
    ax.plot([x + 0.3, x], [y, y + 0.35], color=DARK, lw=1.4)
    ax.text(x, y - 0.25, label, ha="center", fontsize=8.6, family=FONT, color=DARK)

def usecase(cx, cy, w, h, text, fs=7.6):
    ax.add_patch(Ellipse((cx, cy), w, h, linewidth=1.25, edgecolor=NAVY, facecolor="#eef1f8"))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, family=FONT, color=DARK)

def link(p1, p2, style="solid"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-", color=GREY, lw=1.1,
                                  linestyle=style, shrinkA=2, shrinkB=2))

def spine_link(actor_xy, target_xy, spine_x=1.55):
    """Elbow path: actor -> spine (vertical) -> straight into target's left edge.
    The spine sits left of every oval (leftmost oval edge is at x=2.95), so this
    never crosses any oval that is not the target."""
    ax_, ay_ = actor_xy
    tx, ty = target_xy
    xs = [ax_, spine_x, spine_x, tx]
    ys = [ay_, ay_, ty, ty]
    ax.plot(xs, ys, color=GREY, lw=1.1, solid_capstyle="round")

stick_actor(0.9, 4.0, "Operator")
stick_actor(10.1, 2.3, "Target Agent\nSystem")

ucs = {
    "submit": (4.0, 7.0, 2.1, 0.85, "Submit Agent\nTrace for Diagnosis"),
    "livemon": (6.6, 7.0, 2.1, 0.85, "Monitor Live\nDiagnosis Stream"),
    "evidence": (4.0, 5.55, 2.1, 0.85, "View Diagnostic\nEvidence"),
    "ledger": (6.6, 5.55, 2.1, 0.85, "Inspect Repair\nLedger"),
    "strategy": (4.0, 4.1, 2.1, 0.85, "View Repair\nStrategy + Fix"),
    "gate": (6.6, 4.1, 2.1, 0.85, "View Regression\nGate Outcome"),
    "dist": (4.0, 2.65, 2.1, 0.85, "View Distributed\nNode Status"),
    "export": (6.6, 2.65, 2.1, 0.85, "Export Diagnostic\nReport"),
    "ingest": (8.6, 2.65, 1.65, 0.85, "Provide\nExecution\nTrace"),
}
for k, (cx, cy, w, h, t) in ucs.items():
    usecase(cx, cy, w, h, t)

# Operator -> primary (left-column) use cases only, routed via a left-hand spine
for k in ["submit", "evidence", "strategy", "dist"]:
    cx, cy, w, h, _ = ucs[k]
    spine_link((0.9, 4.0 + 0.35), (cx - w / 2 + 0.05, cy))

# Target Agent System -> ingest (unchanged)
link((10.1, 2.3 + 0.35), (8.6 + 0.0, 2.65 + 0.1))
link((8.6 - 0.82, 2.65), (6.6 + 1.05, 2.65), style="dashed")
ax.text(7.6, 2.95, "<<include>>", fontsize=6.6, family=FONT, color=GREY, style="italic")

# Right-column (paired) use cases are reached from their left-column partner,
# not directly from the actor -- this keeps every connector inside its own row.
link((4.0 + 1.05, 7.0), (6.6 - 1.05, 7.0))
ax.text(5.3, 7.25, "<<extend>>", fontsize=6.4, family=FONT, color=GREY, style="italic")

link((4.0 + 1.05, 5.55), (6.6 - 1.05, 5.55))
ax.text(5.3, 5.8, "<<extend>>", fontsize=6.4, family=FONT, color=GREY, style="italic")

link((4.0 + 1.05, 4.1), (6.6 - 1.05, 4.1))
ax.text(5.3, 4.35, "<<extend>>", fontsize=6.4, family=FONT, color=GREY, style="italic")

link((4.0 + 1.05, 2.65), (6.6 - 1.05, 2.65))
ax.text(5.3, 2.9, "<<extend>>", fontsize=6.4, family=FONT, color=GREY, style="italic")

ax.text(5.6, 0.75,
        "Actors: Operator (primary, human user of the console) | Target Agent System (secondary, supplies traces)",
        ha="center", fontsize=7.6, family=FONT, color=GREY)

plt.tight_layout()
plt.savefig("/home/claude/report/figs/fig3_usecase.png", dpi=300, bbox_inches="tight")
print("saved fig3_usecase.png")
