"""
AASE - Figure 2: Whole-system Process Flow / Decision Flowchart
Submit trace -> execute+check -> council diagnosis -> strategy+repair ->
regression gate -> accept / roll back / reject.
Rendered as a clean technical flowchart (rounded process boxes, diamond
decision nodes, directional arrows) using matplotlib shape primitives.

v2: all connectors are orthogonal (elbow) routes confined to their own
lane; no line crosses another node or another line. The "ledger hit"
shortcut and the final accept/reject outcomes are merged through a single
dedicated lane at the bottom margin so the fast path never cuts back
across the main spine.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon

fig, ax = plt.subplots(figsize=(8.9, 10.4), dpi=300)
ax.set_xlim(-0.6, 10)
ax.set_ylim(2.6, 24)
ax.axis("off")

FONT = "DejaVu Sans"
NAVY = "#1b2a4a"
GREEN = "#1f7a3d"
RED = "#9c2b2b"
GREY = "#5a6472"
DARK = "#17202b"


def proc(cx, cy, w, h, text, fc="#eef1f8", ec=NAVY, fs=8.4, bold=False):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                 boxstyle="round,pad=0.02,rounding_size=0.1",
                                 linewidth=1.3, edgecolor=ec, facecolor=fc))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, family=FONT,
            color=DARK, fontweight=("bold" if bold else "normal"))
    return cx, cy


def diamond(cx, cy, w, h, text, fc="#fff3e0", ec="#8a4b08", fs=7.8):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, linewidth=1.3, edgecolor=ec, facecolor=fc))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, family=FONT, color=DARK)
    return cx, cy


def term(cx, cy, w, h, text, fc=NAVY, tc="white", fs=8.8):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                 boxstyle="round,pad=0.02,rounding_size=0.35",
                                 linewidth=1.3, edgecolor=fc, facecolor=fc))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, family=FONT,
            color=tc, fontweight="bold")
    return cx, cy


def arrow(p1, p2, color=GREY, lw=1.3, ls="solid"):
    a = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11, color=color,
                         linewidth=lw, linestyle=ls, shrinkA=1, shrinkB=1, zorder=1)
    ax.add_patch(a)


def elbow(points, color=GREY, lw=1.3, ls="solid"):
    """Draw a sequence of straight segments (an orthogonal path) and put
    one arrowhead only on the final segment."""
    for i in range(len(points) - 2):
        p1, p2 = points[i], points[i + 1]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, linewidth=lw,
                linestyle=ls, solid_capstyle="round", zorder=1)
    arrow(points[-2], points[-1], color=color, lw=lw, ls=ls)


ax.text(5, 23.5, "AASE Process Flow", ha="center", fontsize=14.5, fontweight="bold",
        color=NAVY, family=FONT)
ax.text(5, 23.05, "Diagnose -> Repair -> Verify decision flow", ha="center",
        fontsize=9.3, color=GREY, family=FONT, style="italic")

y = 21.9
term(5, y, 4.0, 0.95, "Submit Agent Trace")
arrow((5, y - 0.48), (5, y - 1.0))

y -= 1.55
proc(5, y, 5.6, 1.0, "Execute Trace + Run Deterministic\nValidators (Checker)")
arrow((5, y - 0.5), (5, y - 1.0))

y -= 1.55
d1 = diamond(5, y, 4.4, 1.3, "Check\nPasses?")
arrow((d1[0] + 2.2, d1[1]), (8.6, d1[1]))
ax.text(7.2, d1[1] + 0.3, "Yes", fontsize=7.6, family=FONT, color=GREEN)
term(8.9, d1[1], 1.9, 0.85, "No Failure\nLogged", fc=GREEN, fs=7.4)

arrow((d1[0], d1[1] - 0.65), (d1[0], d1[1] - 1.1))
ax.text(5.25, d1[1] - 0.9, "No", fontsize=7.6, family=FONT, color=RED)

y -= 2.2
d2 = diamond(5, y, 4.4, 1.3, "Repair Ledger\nHit (similar\npast fix)?")
arrow((d2[0] - 2.2, d2[1]), (2.3, d2[1]))
ax.text(3.3, d2[1] + 0.3, "Yes", fontsize=7.6, family=FONT, color=GREEN)
ledger_box = proc(0.9, d2[1], 2.0, 1.1, "Apply Stored\nFix Directly", fs=7.4)

arrow((d2[0], d2[1] - 0.65), (d2[0], d2[1] - 1.1))
ax.text(5.25, d2[1] - 0.9, "No", fontsize=7.6, family=FONT, color=RED)

y -= 2.2
proc(5, y, 6.4, 1.15, "Diagnostic Council:\nProsecutor -> Defender -> Coroner", fs=8.2)
arrow((5, y - 0.57), (5, y - 1.05))

y -= 1.65
proc(5, y, 6.0, 1.0, "Strategy Selector chooses repair\nstrategy; Surgeon drafts fix", fs=8.2)
arrow((5, y - 0.5), (5, y - 1.0))

y -= 1.55
proc(5, y, 5.0, 0.9, "Regression Gate: re-run target task\n+ held-out regression suite", fc="#fff3e0",
     ec="#8a4b08", fs=8.0)
arrow((5, y - 0.45), (5, y - 0.95))

y -= 1.6
d3 = diamond(5, y, 5.4, 1.5, "Fixed Target AND\nNothing Else Broke?")

# Bottom outcome row, well clear of the diamond and of each other.
y_term = y - 2.6
term(8.4, y_term, 2.3, 0.95, "Accept +\nStore in Ledger", fc=GREEN)
term(1.6, y_term, 2.3, 0.95, "Roll Back /\nReject Fix", fc=RED)

# Fixed-target diamond -> its two outcomes: short elbow routes straight
# down into each terminal, no diagonal, no shared lane with anything else.
elbow([(d3[0] + 2.7, d3[1]), (8.4, d3[1]), (8.4, y_term + 0.5)], color=GREEN)
ax.text(6.7, d3[1] + 0.3, "Yes", fontsize=7.6, family=FONT, color=GREEN)

elbow([(d3[0] - 2.7, d3[1]), (1.6, d3[1]), (1.6, y_term + 0.5)], color=RED)
ax.text(3.3, d3[1] + 0.3, "No", fontsize=7.6, family=FONT, color=RED)

# Ledger-hit fast path: its own lane at the far left margin, running
# straight down below the "No" spine and then right along the bottom
# margin (below every other node) to merge into the Accept terminal.
# This never overlaps the Yes/No elbows above, which sit in the x=1.6-8.4
# band well above y_bottom_lane.
y_bottom_lane = y_term - 1.0
lane_x = -0.35
elbow([
    (ledger_box[0], ledger_box[1] - 0.55),
    (ledger_box[0], ledger_box[1] - 0.9),
    (lane_x, ledger_box[1] - 0.9),
    (lane_x, y_bottom_lane),
    (8.4, y_bottom_lane),
    (8.4, y_term - 0.5),
], color=GREEN, ls="dashed")

plt.tight_layout()
plt.savefig("/home/claude/report/figs/fig2_processflow.png", dpi=300, bbox_inches="tight")
print("saved fig2_processflow.png")
