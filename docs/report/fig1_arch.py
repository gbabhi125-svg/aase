"""
AASE - Figure 1: Whole-system Architecture Diagram
4-layer architecture: Presentation / Application / Data / External

v2 corrections:
  * Regression Gate moved into the APPLICATION layer, where Chapter 5's
    text places it (it was previously drawn inside the Data layer).
  * All connectors are orthogonal; nothing crosses a box or another line.
  * The target agent-under-diagnosis is drawn outside the four layers,
    since it is the system being diagnosed and not part of AASE.
  * Dead vertical whitespace below the External layer removed.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

fig, ax = plt.subplots(figsize=(11.2, 9.0), dpi=300)
ax.set_xlim(-2.6, 10.0)
ax.set_ylim(2.35, 13.25)
ax.axis("off")

FONT = "DejaVu Sans"
NAVY = "#1b2a4a"
BLUE = "#2f5aa8"
LBLUE = "#eaf0fb"
BROWN = "#8a4b08"
PURPLE = "#6b2d6b"
GREY = "#5a6472"
DARK = "#17202b"
WHITE = "#ffffff"


def layer_band(y0, y1, label, color):
    ax.add_patch(FancyBboxPatch((0.25, y0), 9.5, y1 - y0,
                                 boxstyle="round,pad=0.02,rounding_size=0.08",
                                 linewidth=1.1, edgecolor=color, facecolor=color,
                                 alpha=0.07))
    ax.text(0.45, y1 - 0.24, label, fontsize=10, fontweight="bold",
            color=color, family=FONT, va="top")


def box(x, y, w, h, text, fc=WHITE, ec=NAVY, tc=DARK, fs=8.6, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                 boxstyle="round,pad=0.015,rounding_size=0.07",
                                 linewidth=1.3, edgecolor=ec, facecolor=fc))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, family=FONT, color=tc,
            fontweight=("bold" if bold else "normal"))


def arrow(p1, p2, color=GREY, style="-|>", lw=1.2, ls="solid"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=11,
                                 color=color, linewidth=lw, linestyle=ls,
                                 shrinkA=2, shrinkB=2, zorder=3))


def elbow(points, color=GREY, lw=1.2, ls="solid", style="-|>"):
    """Orthogonal multi-segment connector; arrowhead on the last segment only."""
    for i in range(len(points) - 2):
        p1, p2 = points[i], points[i + 1]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, linewidth=lw,
                linestyle=ls, solid_capstyle="round", zorder=3)
    arrow(points[-2], points[-1], color=color, lw=lw, ls=ls, style=style)


# ---- Title ----
ax.text(3.7, 12.95, "AASE System Architecture", ha="center", fontsize=14.5,
        fontweight="bold", color=NAVY, family=FONT)
ax.text(3.7, 12.58, "Agent Autopsy & Self-Evolution Engine", ha="center",
        fontsize=9.5, color=GREY, family=FONT, style="italic")

# ---- Layer bands ----
layer_band(10.60, 12.20, "PRESENTATION LAYER", BLUE)
layer_band(6.50, 10.40, "APPLICATION LAYER", NAVY)
layer_band(4.90, 6.30, "DATA LAYER", BROWN)
layer_band(2.90, 4.70, "EXTERNAL / PROVIDER LAYER", PURPLE)

CL, CR = 1.00, 8.50          # content left / right edge
LANE = 9.20                  # clear right-hand corridor for provider calls

# ---- Presentation layer ----
box(CL, 10.80, CR - CL, 0.80,
    "Operator Console  (Web UI)\n"
    "Live agent-trace viewer   •   Repair Ledger panel   •   SSE event stream   •   Evidence cards",
    fc=LBLUE, ec=BLUE, fs=8.6)

# ---- Application layer ----
box(CL, 9.45, CR - CL, 0.50,
    "FastAPI Application Server   (REST  +  Server-Sent Events)",
    fc="#eef1f8", ec=NAVY, bold=True, fs=8.8)

bw, gap = 1.68, 0.26
agents = [
    ("Prosecutor\nAgent\n(failure hypothesis)", ),
    ("Defender\nAgent\n(deterministic validators)", ),
    ("Coroner\nAgent\n(root-cause report)", ),
    ("Strategy Selector\n+ Surgeon\n(repair proposal)", ),
]
agent_cx = []
for i, (label, ) in enumerate(agents):
    x = CL + i * (bw + gap)
    box(x, 7.90, bw, 1.05, label, fs=7.3)
    agent_cx.append(x + bw / 2)

box(CL, 6.75, CR - CL, 0.62,
    "Regression Gate   (re-run target task + held-out suite  →  accept / roll back / reject)",
    fc="#fff3e0", ec=BROWN, fs=8.2, bold=True)

# Console <-> server (requests down, SSE events up)
arrow((3.7, 10.80), (3.7, 9.95), style="<|-|>")

# Server -> each agent
for cx in agent_cx:
    arrow((cx, 9.45), (cx, 8.95))

# Surgeon's proposal -> Regression Gate
arrow((agent_cx[3], 7.90), (agent_cx[3], 7.37))

# ---- Data layer ----
box(CL, 5.05, CR - CL, 0.75,
    "Repair Ledger   +   Run History Store\n(embedding-indexed JSON document store)",
    fc="#fdebd0", ec=BROWN, fs=8.2)

# Gate <-> ledger: accepted repairs stored, prior signatures queried
arrow((3.7, 6.75), (3.7, 5.80), color=BROWN, style="<|-|>")
ax.text(3.88, 6.28, "store accepted repairs  /  query prior signatures",
        fontsize=6.8, color=BROWN, family=FONT, va="center")

# ---- External / provider layer ----
box(2.50, 3.10, 4.10, 0.90, "Groq-hosted LLM Provider\n(Qwen3-27B inference API)",
    fc="#f3e6f3", ec=PURPLE, fs=8.6, bold=True)

# Every reasoning agent calls the provider: single corridor down the right
# gutter, clear of every box and of the layer labels on the left.
elbow([(CR, 8.42), (LANE, 8.42), (LANE, 3.55), (6.60, 3.55)], color=PURPLE)
ax.text(LANE + 0.16, 6.05, "LLM inference calls", fontsize=7.0, color=PURPLE,
        family=FONT, rotation=90, va="center")

# ---- Target agent under diagnosis: outside AASE's four layers ----
box(-2.35, 7.90, 1.90, 1.05, "Target\nAgent-under-Diagnosis\n(not part of AASE)",
    fc="#f2f2f2", ec=GREY, fs=7.0)
arrow((-0.45, 8.42), (CL, 8.42), color=GREY, ls="dashed")
ax.text(0.28, 8.62, "trace\ningestion", fontsize=6.6, color=GREY, family=FONT,
        ha="center", va="bottom")

# ---- Legend ----
ly = 2.58
ax.plot([1.05, 1.75], [ly, ly], color=GREY, lw=1.2)
ax.text(1.88, ly, "Control / data flow", fontsize=7.4, color=DARK, family=FONT,
        va="center")
ax.plot([4.30, 5.00], [ly, ly], color=GREY, lw=1.2, linestyle="dashed")
ax.text(5.13, ly, "Trace ingestion from the agent being diagnosed", fontsize=7.4,
        color=DARK, family=FONT, va="center")

plt.tight_layout()
plt.savefig("/home/claude/report/figs/fig1_architecture.png", dpi=300, bbox_inches="tight")
print("saved fig1_architecture.png")
