# Fig. 1: training/compression (top) and collaborative inference (bottom). No data values.
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parents[1]
W, H = 3.052, 2.104  # inches: same size as the template figure box
plt.rcParams.update(
    {"font.family": "Times New Roman", "font.size": 7.5, "pdf.fonttype": 42}
)

fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(0, 69)
ax.axis("off")


def box(x, y, w, h, text, fill="white"):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=1.2",
            fc=fill,
            ec="black",
            lw=0.7,
        )
    )
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", linespacing=1.15)


def arrow(a, b, label=None, at=None):
    ax.annotate(
        "",
        xy=b,
        xytext=a,
        arrowprops=dict(
            arrowstyle="-|>",
            lw=0.7,
            color="black",
            shrinkA=0,
            shrinkB=0,
            mutation_scale=7,
        ),
    )
    if label:
        ax.text(*at, label, ha="center", va="center", fontsize=7)


ax.text(
    2, 66, "(a) Training and compression", ha="left", va="center", fontweight="bold"
)
box(2, 49, 24, 12, "Teacher\nResNet32x4", "0.85")
box(41, 49, 24, 12, "Student\nResNet8x4")
box(76, 49, 22, 12, "Quantization\nPTQ / QAT")
arrow((26, 55), (41, 55), "Z-score\nKD", (33.5, 60))
arrow((65, 55), (76, 55))

ax.plot([2, 98], [43.5, 43.5], color="0.6", lw=0.6, ls="--")
ax.text(
    2, 39.5, "(b) Collaborative inference", ha="left", va="center", fontweight="bold"
)
box(2, 21, 24, 13, "IoT device\nquantized\nstudent")
box(37, 21, 24, 13, "Confidence\nreadout\n(raw / std.)")
box(73, 21, 25, 13, "Edge server\nteacher", "0.85")
box(37, 2, 24, 10, "Local result")
arrow((26, 27.5), (37, 27.5), "logits", (31.5, 30.5))
arrow((61, 27.5), (73, 27.5), "conf. < t\noffload", (67, 33.5))
arrow((49, 21), (49, 12), "conf. ≥ t", (59, 16.5))

fig.savefig(OUT / "fig_system.png", dpi=600)
fig.savefig(OUT / "fig_system.pdf")
