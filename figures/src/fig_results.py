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
    "Scratch": dict(color="0.55", marker="s", ls=":"),
    "KD": dict(color="0.35", marker="^", ls="--"),
    "KD w/o std.": dict(color="0.15", marker="v", ls="-."),
    "Z-KD": dict(color="black", marker="o", ls="-"),
}
FILL = {  # bar fills, distinguishable in black and white
    "Scratch": dict(color="white", edgecolor="black"),
    "KD": dict(color="0.75", edgecolor="black"),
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


def reliability():
    """H1: reliability diagrams of FP32 students (MSP) and the confidence gap of every model."""
    fig, axes = plt.subplots(2, 2, figsize=(W, 3.0), layout="constrained")
    for ax, m, tag in zip(axes.flat, ("KD", "KD w/o std.", "Z-KD"), "abc"):
        bins = E.RELIABILITY[m]
        centers = [0.05 + 0.1 * i for i in range(len(bins))]
        shown = [(c, a) for c, (s, _, a) in zip(centers, bins) if s > 0]
        ax.bar(
            [c for c, _ in shown],
            [a for _, a in shown],
            0.09,
            color="0.7",
            edgecolor="black",
            linewidth=0.5,
            label="Accuracy",
        )
        ax.plot(
            centers,
            [s for s, _, _ in bins],
            color="black",
            marker=".",
            ms=3,
            lw=0.8,
            label="Sample share",
        )
        ax.plot([0, 1], [0, 1], color="black", ls=":", lw=0.8, label="Ideal")
        ax.set_title(f"({tag}) {m}", fontsize=7.5, pad=2)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.set_xlabel("Confidence", labelpad=1)
    axes[0][0].set_ylabel("Fraction")
    axes[1][0].set_ylabel("Fraction")
    ax = axes[1][1]
    ms = E.METHODS
    ax.bar(
        range(len(ms)),
        [E.gap_fp32(m) for m in ms],
        0.6,
        yerr=[E.seed_sd("gap", m, None, "FP32") for m in ms],
        linewidth=0.5,
        error_kw=ERR,
        color=[FILL[m]["color"] for m in ms],
        edgecolor="black",
        hatch=[FILL[m].get("hatch", "") for m in ms],
    )
    ax.axhline(0, color="black", lw=0.5)
    ax.set_xticks(range(len(ms)), ["Scr.", "KD", "KD\nw/o std.", "Z-KD"], fontsize=6.5)
    ax.set_title("(d) Conf. - acc.", fontsize=7.5, pad=2)
    ax.set_ylabel("Gap (%p)")
    ax.set_ylim(-80, 15)
    fig.legend(
        *axes[0][0].get_legend_handles_labels(),
        loc="outside upper center",
        ncol=3,
        fontsize=6.5,
    )
    save(fig, "fig_reliability")


def mechanism():
    """H2: logit std, mean confidence, and accuracy of Z-KD by the cross-entropy weight."""
    x = list(E.CE_SWEEP)
    std, conf, acc, _ = zip(*E.CE_SWEEP.values())
    fig, (a, b) = plt.subplots(
        2, 1, figsize=(W, 2.5), sharex=True, layout="constrained"
    )
    a.errorbar(
        x, std, yerr=[E.seed_sd("std", a) for a in x], color="black", marker="o", ms=4, lw=0.9, **ERR
    )
    a.set_ylabel("Logit std.")
    a.set_ylim(0, 1.15)
    a.text(
        0.98,
        0.08,
        "Teacher: %.2f" % E.TEACHER[4],
        transform=a.transAxes,
        ha="right",
        fontsize=6.5,
    )
    b.errorbar(
        x,
        acc,
        yerr=[E.seed_sd("acc", a) for a in x],
        color="black",
        marker="s",
        ms=4,
        lw=0.9,
        ls="--",
        label="Top-1 accuracy",
        **ERR,
    )
    b.errorbar(
        x,
        conf,
        yerr=[E.seed_sd("conf", a) for a in x],
        color="black",
        marker="o",
        ms=4,
        lw=0.9,
        label="Mean confidence",
        **ERR,
    )
    b.set_ylabel("Percent")
    b.set_ylim(0, 100)
    b.set_xlabel("Cross-entropy weight")
    b.set_xticks(x)
    b.legend(loc="center left", bbox_to_anchor=(0.02, 0.56))
    save(fig, "fig_mechanism")


def bits():
    """H3: change of the confidence gap from FP32 by bit setting, PTQ and QAT."""
    fig, axes = plt.subplots(
        2, 1, figsize=(W, 3.0), sharex=True, sharey=True, layout="constrained"
    )
    for ax, mode, tag in zip(axes, ("PTQ", "QAT"), "ab"):
        grouped_bars(
            ax,
            E.BITS,
            E.METHODS,
            lambda m, b: E.gap_quant(m, mode, b) - E.gap_fp32(m),
            lambda m, b: E.seed_sd("gap", m, mode, b),
        )
        ax.set_title(f"({tag}) {mode}", fontsize=7.5, loc="left", pad=2)
        ax.set_ylabel("Gap change (%p)")
    axes[0].legend(
        ncol=4, loc="upper left", fontsize=6.5, handlelength=1.5, columnspacing=0.8
    )
    axes[0].set_ylim(-2, 24)
    save(fig, "fig_bits")


def readout():
    """H5: ECE advantage of the standardized readout over temperature scaling, by student and bits."""
    fig, ax = plt.subplots(figsize=(W, 1.75), layout="constrained")
    ms = ["KD", "KD w/o std.", "Z-KD"]
    grouped_bars(ax, E.READOUT_BITS, ms, E.advantage, lambda m, b: E.seed_sd("adv", m, b))
    ax.set_ylabel("ECE(TS) - ECE(Std.) (%p)")
    ax.set_xticks(range(3), ["FP32", "w4a8 (QAT)", "w4a4 (QAT)"])
    ax.legend(ncol=3, loc="upper left", fontsize=6.5)
    ax.set_ylim(-3, 5.5)
    save(fig, "fig_readout")


def offload():
    """System accuracy by offloading ratio with thresholds re-fitted on each model (MSP readout)."""
    fig, axes = plt.subplots(1, 2, figsize=(W, 1.9), sharey=True, layout="constrained")
    for ax, bits, tag in zip(axes, ("FP32", "w4a8"), "ab"):
        for m in E.METHODS:
            r, acc = E.offload_curve(m, bits)
            ax.plot(
                100 * r,
                acc,
                lw=0.9,
                color=STYLE[m]["color"],
                ls=STYLE[m]["ls"],
                label=m,
            )
        ax.axhline(E.TEACHER[0], color="0.5", lw=0.6, ls=(0, (1, 2)))
        for rs in E.R_STAR:
            ax.axvline(100 * rs, color="0.8", lw=0.5, zorder=0)
        ax.set_title(
            f"({tag}) {bits if bits == 'FP32' else bits + ' (QAT)'}",
            fontsize=7.5,
            pad=2,
        )
        ax.set_xlim(0, 100)
        ax.set_xlabel("Offloading ratio (%)")
    axes[0].set_ylabel("System accuracy (%)")
    axes[0].set_ylim(65, 85)
    axes[1].text(
        98,
        E.TEACHER[0] - 0.6,
        "Teacher only",
        ha="right",
        va="top",
        fontsize=6,
        color="0.4",
    )
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="outside upper center",
        ncol=4,
        fontsize=6.5,
        handlelength=1.8,
    )
    save(fig, "fig_offload")


E.check()
reliability()
mechanism()
bits()
readout()
offload()
