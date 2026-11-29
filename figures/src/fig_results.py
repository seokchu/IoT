# Result figures from EXPECTED values (not measured). Every figure carries a watermark.
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "paper" / "build"))
import expected_values as E

OUT = ROOT / "figures"
W = 3.052  # inches, width of the template figure box
plt.rcParams.update(
    {
        "font.family": "Times New Roman",
        "font.size": 7.5,
        "axes.linewidth": 0.6,
        "hatch.linewidth": 0.5,
        "legend.frameon": False,
        "pdf.fonttype": 42,
    }
)
STYLE = {  # distinguishable in black and white
    "Scratch": dict(color="0.55", marker="s", ls=":"),
    "KD": dict(color="0.35", marker="^", ls="--"),
    "KD w/o std.": dict(color="0.15", marker="v", ls="-."),
    "Z-KD": dict(color="black", marker="o", ls="-"),
}


def save(fig, name):
    fig.text(
        0.5,
        0.5,
        "EXPECTED - NOT MEASURED",
        ha="center",
        va="center",
        rotation=28,
        fontsize=13,
        color="red",
        alpha=0.22,
        zorder=10,
    )
    fig.savefig(OUT / f"{name}.png", dpi=600)
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)


def mechanism():
    x = list(E.CE_SWEEP)
    std, conf, acc, _ = zip(*E.CE_SWEEP.values())
    fig, (a, b) = plt.subplots(
        2, 1, figsize=(W, 2.5), sharex=True, layout="constrained"
    )
    a.plot(x, std, color="black", marker="o", ms=4)
    a.set_ylabel("Logit std.")
    a.set_ylim(0, 1.15)
    b.plot(x, acc, color="black", marker="s", ms=4, ls="--", label="Top-1 accuracy")
    b.plot(x, conf, color="black", marker="o", ms=4, label="Mean confidence")
    b.set_ylabel("Percent")
    b.set_ylim(0, 100)
    b.set_xlabel("Cross-entropy weight")
    b.set_xticks(x)
    b.legend(loc="center left", bbox_to_anchor=(0.02, 0.56))
    save(fig, "fig_mechanism")


def bits():
    labels = ["FP32"] + E.BITS
    fig, axes = plt.subplots(2, 2, figsize=(W, 2.9), sharex=True, layout="constrained")
    for col, mode in enumerate(["PTQ", "QAT"]):
        for m in E.METHODS:
            acc = [E.FP32[m][0]] + [E.QUANT[m, mode, b][0] for b in E.BITS]
            auc = [E.FP32[m][3]] + [E.QUANT[m, mode, b][2] for b in E.BITS]
            axes[0][col].plot(range(4), acc, ms=3, lw=0.9, label=m, **STYLE[m])
            axes[1][col].plot(range(4), auc, ms=3, lw=0.9, **STYLE[m])
        axes[0][col].set_title(f"({'ab'[col]}) {mode}", fontsize=8)
        axes[0][col].set_ylim(50, 80)
        axes[1][col].set_ylim(77, 88)
        axes[1][col].set_xticks(range(4), labels, rotation=35)
    axes[0][0].set_ylabel("Accuracy (%)")
    axes[1][0].set_ylabel("AUROC (%)")
    fig.legend(
        *axes[0][0].get_legend_handles_labels(),
        loc="outside upper center",
        ncol=4,
        fontsize=6.5,
        handlelength=1.8,
        columnspacing=0.8,
    )
    save(fig, "fig_bits")


def offload():
    readouts = ["MSP", "MSP+TS", "Std."]
    fills = [dict(color="0.2"), dict(color="0.65"), dict(color="white", hatch="////")]
    methods = ["KD", "KD w/o std.", "Z-KD"]
    fig, axes = plt.subplots(
        3, 1, figsize=(W, 3.4), sharex=True, sharey=True, layout="constrained"
    )
    for ax, m, tag in zip(axes, methods, "abc"):
        for i, (r, f) in enumerate(zip(readouts, fills)):
            vals = [d for d, _ in E.OFFLOAD_REUSE[m, r]]
            ax.bar(
                [j + (i - 1) * 0.26 for j in range(3)],
                vals,
                0.24,
                edgecolor="black",
                linewidth=0.5,
                label=r,
                **f,
            )
        ax.set_title(f"({tag}) {m}", fontsize=7.5, loc="left", pad=2)
        ax.set_ylim(0, 30)
    axes[0].legend(ncol=3, loc="upper left")
    axes[1].set_ylabel("Offloading ratio deviation (%p)")
    axes[2].set_xticks(range(3), E.BITS)
    save(fig, "fig_offload")


def reliability():
    fig, axes = plt.subplots(
        2, 2, figsize=(W, 3.0), sharex=True, sharey=True, layout="constrained"
    )
    panels = [("MSP", "FP32"), ("Std.", "FP32"), ("MSP", "w4a8"), ("Std.", "w4a8")]
    centers = [0.05 + 0.1 * i for i in range(10)]
    for ax, key, tag in zip(axes.flat, panels, "abcd"):
        bins = E.RELIABILITY[key]
        shown = [(c, a, s) for c, (s, _, a) in zip(centers, bins) if s > 0]
        ax.bar(
            [c for c, _, _ in shown],
            [a for _, a, _ in shown],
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
        ax.set_title(f"({tag}) {key[0]}, {key[1]}", fontsize=7.5)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
    fig.supxlabel("Confidence", fontsize=7.5)
    fig.supylabel("Fraction", fontsize=7.5)
    fig.legend(
        *axes[0][0].get_legend_handles_labels(),
        loc="outside upper center",
        ncol=3,
        fontsize=6.5,
    )
    save(fig, "fig_reliability")


E.check()
mechanism()
bits()
offload()
reliability()
