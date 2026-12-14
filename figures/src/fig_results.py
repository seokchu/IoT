# Result figures. Numbers come from the values module (default: expected_values.py, NOT measurements).
# Set PAPER_VALUES=<module in paper/build> to draw the same figures from measured values.
import importlib
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "paper" / "build"))
E = importlib.import_module(os.environ.get("PAPER_VALUES", "expected_values"))

OUT = ROOT / "figures" / "clean"
W = 3.052  # inches, width of the template figure box
plt.rcParams.update(
    {
        "font.family": "Times New Roman",
        "font.size": 7.5,
        "axes.linewidth": 0.6,
        "hatch.linewidth": 0.5,
        "legend.frameon": False,
        "pdf.fonttype": 42,
        "errorbar.capsize": 1.5,
    }
)
STYLE = {  # distinguishable in black and white
    "KD w/o std.": dict(color="0.35", marker="v", ls="--"),
    "Z-KD": dict(color="black", marker="o", ls="-"),
}
FILL = {  # bar fills, distinguishable in black and white
    "Teacher": dict(color="white", edgecolor="black"),
    "KD w/o std.": dict(color="white", edgecolor="black", hatch="////"),
    "Z-KD": dict(color="0.2", edgecolor="black"),
}
ERR = dict(ecolor="black", elinewidth=0.5)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=600)
    plt.close(fig)


def grouped_bars(ax, groups, methods, value, sd):
    """Bars of value(m, g) grouped by g, one bar per method, with +-sd error bars."""
    w = 0.8 / len(methods)
    for i, m in enumerate(methods):
        xs = [j + (i - (len(methods) - 1) / 2) * w for j in range(len(groups))]
        ax.bar(
            xs,
            [value(m, g) for g in groups],
            w * 0.92,
            yerr=[sd(m, g) for g in groups],
            linewidth=0.5,
            label=m,
            error_kw=ERR,
            **FILL[m],
        )
    ax.axhline(0, color="black", lw=0.5)
    ax.set_xticks(range(len(groups)), groups)


def bars(ax, names, values, sd=None):
    ax.bar(
        range(len(names)),
        values,
        0.6,
        yerr=sd,
        linewidth=0.5,
        error_kw=ERR,
        color=[FILL[m]["color"] for m in names],
        edgecolor="black",
        hatch=[FILL[m].get("hatch", "") for m in names],
    )
    ax.axhline(0, color="black", lw=0.5)
    ax.set_xticks(range(len(names)), [m.replace(" w/o", "\nw/o") for m in names], fontsize=6.5)


def reliability():
    """H1, H2: reliability diagrams of the FP32 students (MSP), the gap G, and the logit std."""
    fig, axes = plt.subplots(2, 2, figsize=(W, 3.0), layout="constrained")
    for ax, m, tag in zip(axes[0], E.METHODS, "ab"):
        b = E.RELIABILITY[m]
        centers = [0.05 + 0.1 * i for i in range(len(b))]
        shown = [(c, a) for c, (s, _, a) in zip(centers, b) if s > 0]
        ax.bar([c for c, _ in shown], [a for _, a in shown], 0.09, color="0.7", edgecolor="black",
               linewidth=0.5, label="Accuracy")
        ax.plot(centers, [s for s, _, _ in b], color="black", marker=".", ms=3, lw=0.8, label="Sample share")
        ax.plot([0, 1], [0, 1], color="black", ls=":", lw=0.8, label="Ideal")
        ax.set_title(f"({tag}) {m}", fontsize=7.5, pad=2)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.set_xlabel("Confidence", labelpad=1)
    axes[0][0].set_ylabel("Fraction")
    names = ["Teacher"] + E.METHODS
    bars(axes[1][0], names, [E.gap(m) for m in names], [0] + [E.seed_sd("gap", m) for m in E.METHODS])
    axes[1][0].set_title("(c) Conf. - acc.", fontsize=7.5, pad=2)
    axes[1][0].set_ylabel("Gap (%p)")
    axes[1][0].set_ylim(-80, 20)
    bars(axes[1][1], names, [E.TEACHER[4]] + [E.FP32[m][4] for m in E.METHODS])
    axes[1][1].set_title("(d) Logit std.", fontsize=7.5, pad=2)
    fig.legend(*axes[0][0].get_legend_handles_labels(), loc="outside upper center", ncol=3, fontsize=6.5)
    save(fig, "fig_reliability")


def bits():
    """H3: change of the confidence gap from FP32 by quantization setting."""
    fig, ax = plt.subplots(figsize=(W, 1.8), layout="constrained")
    grouped_bars(
        ax,
        E.SETTINGS,
        E.METHODS,
        lambda m, s: E.gap(m, s) - E.gap(m),
        lambda m, s: E.seed_sd("gap", m, s),
    )
    ax.set_ylabel("Gap change (%p)")
    ax.legend(ncol=2, loc="upper left", fontsize=6.5)
    save(fig, "fig_bits")


def readout():
    """H4: ECE advantage of the standardized readout over temperature scaling, by student and setting."""
    fig, ax = plt.subplots(figsize=(W, 1.75), layout="constrained")
    grouped_bars(ax, E.ALL, E.METHODS, E.advantage, lambda m, s: E.seed_sd("adv", m, s))
    ax.set_ylabel("ECE(TS) - ECE(Std.) (%p)")
    ax.legend(ncol=2, loc="upper left", fontsize=6.5)
    save(fig, "fig_readout")


def offload():
    """System accuracy by offloading ratio with thresholds re-fitted on each model (MSP readout)."""
    fig, axes = plt.subplots(1, 2, figsize=(W, 1.9), sharey=True, layout="constrained")
    t_only = getattr(E, "TEACHER_EVAL", E.TEACHER[0])  # same evaluation half as the curves
    for ax, s, tag in zip(axes, ("FP32", "W4"), "ab"):
        for m in E.METHODS:
            r, a = E.offload_curve(m, s)
            ax.plot(100 * r, a, lw=0.9, color=STYLE[m]["color"], ls=STYLE[m]["ls"], label=m)
        ax.axhline(t_only, color="0.5", lw=0.6, ls=(0, (1, 2)))
        for rs in E.R_STAR:
            ax.axvline(100 * rs, color="0.8", lw=0.5, zorder=0)
        ax.set_title(f"({tag}) {s}", fontsize=7.5, pad=2)
        ax.set_xlim(0, 100)
        ax.set_xlabel("Offloading ratio (%)")
    axes[0].set_ylabel("System accuracy (%)")
    axes[0].set_ylim(60, 85)
    axes[1].text(98, t_only + 0.6, "Teacher only", ha="right", va="bottom", fontsize=6, color="0.4")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncol=2, fontsize=6.5,
               handlelength=1.8)
    save(fig, "fig_offload")


E.check()
reliability()
bits()
readout()
offload()
