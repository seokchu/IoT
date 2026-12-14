"""EXPECTED values for the temporary draft. NOT MEASURED. No experiment has been run.

Replace this file with numbers from experiments/runs/*/results.json before any submission.

Anchors used for the guesses:
- Teacher / Scratch / KD / Z-KD top-1: Table 1 of Sun et al. (CVPR 2024): 79.42 / 72.50 / 73.33 / 76.62.
- Z-KD under-confidence: baseline repository log (test cross-entropy 3.88 at 76.28 % accuracy,
  close to uniform for 100 classes). The log does not state the mean confidence.
- Everything else is a guess that follows hypotheses H1-H5 (specs/EXPERIMENT_GUIDE.md).
MODEL (parameters, size, MACs) is NOT a guess: computed from the model definitions in the repository.

The paper tables (content_ikeee.py) and figures (figures/src/fig_results.py) read every number from
this module. To switch to measured numbers, write a module with the same names (see
specs/EXPERIMENT_GUIDE.md, section 9) and set PAPER_VALUES=<module name> before building.
"""

import numpy as np

METHODS = ["Scratch", "KD", "KD w/o std.", "Z-KD"]
BITS = ["w8a8", "w4a8", "w4a4"]

# computed, not guessed (KB: first/last layer 8-bit, BatchNorm and bias 32-bit)
MODEL = {
    "teacher": {
        "params": 7_433_860,
        "macs": 1_083_040_768,
        "fp32": 29038.5,
        "w8": 7289.0,
        "w4": 3677.0,
    },
    "student": {
        "params": 1_233_540,
        "macs": 177_071_104,
        "fp32": 4818.5,
        "w8": 1213.0,
        "w4": 625.0,
    },
}

# method: (top-1 %, ECE %, mean confidence %, AUROC %, logit std)
TEACHER = (79.4, 4.9, 84.1, 87.6, 3.31)
FP32 = {
    "Scratch": (72.5, 7.4, 79.9, 84.9, 3.05),
    "KD": (73.3, 2.6, 75.1, 85.8, 2.41),
    "KD w/o std.": (74.2, 6.4, 80.6, 86.0, 3.12),
    "Z-KD": (76.6, 71.8, 4.8, 86.4, 0.16),
}

# FP32 readout comparison: method -> {readout: (ECE %, AUROC %)}; pNorm is not a probability
READOUT = {
    "KD": {
        "MSP": (2.6, 85.8),
        "MSP+TS": (2.4, 85.8),
        "Std.": (4.1, 85.9),
        "pNorm": (None, 86.0),
    },
    "KD w/o std.": {
        "MSP": (6.4, 86.0),
        "MSP+TS": (3.0, 86.1),
        "Std.": (4.6, 86.2),
        "pNorm": (None, 86.3),
    },
    "Z-KD": {
        "MSP": (71.8, 86.4),
        "MSP+TS": (3.6, 86.5),
        "Std.": (1.4, 86.6),
        "pNorm": (None, 86.7),
    },
}

# (method, "PTQ"|"QAT", bits): (top-1 %, ECE %, AUROC %)
QUANT = {
    ("Scratch", "PTQ", "w8a8"): (72.1, 7.7, 84.7),
    ("Scratch", "QAT", "w8a8"): (72.4, 7.4, 84.8),
    ("Scratch", "PTQ", "w4a8"): (65.8, 11.2, 82.3),
    ("Scratch", "QAT", "w4a8"): (71.3, 8.0, 84.4),
    ("Scratch", "PTQ", "w4a4"): (54.1, 17.9, 78.6),
    ("Scratch", "QAT", "w4a4"): (68.7, 9.3, 83.3),
    ("KD", "PTQ", "w8a8"): (72.9, 2.7, 85.6),
    ("KD", "QAT", "w8a8"): (73.2, 2.5, 85.7),
    ("KD", "PTQ", "w4a8"): (66.9, 5.0, 83.2),
    ("KD", "QAT", "w4a8"): (72.2, 2.9, 85.3),
    ("KD", "PTQ", "w4a4"): (55.4, 10.6, 79.5),
    ("KD", "QAT", "w4a4"): (69.8, 4.0, 84.3),
    ("KD w/o std.", "PTQ", "w8a8"): (73.8, 6.7, 85.8),
    ("KD w/o std.", "QAT", "w8a8"): (74.1, 6.4, 85.9),
    ("KD w/o std.", "PTQ", "w4a8"): (67.6, 10.1, 83.4),
    ("KD w/o std.", "QAT", "w4a8"): (73.0, 6.9, 85.4),
    ("KD w/o std.", "PTQ", "w4a4"): (56.0, 16.7, 79.6),
    ("KD w/o std.", "QAT", "w4a4"): (70.4, 8.2, 84.4),
    ("Z-KD", "PTQ", "w8a8"): (76.2, 71.4, 86.2),
    ("Z-KD", "QAT", "w8a8"): (76.5, 71.7, 86.3),
    ("Z-KD", "PTQ", "w4a8"): (70.1, 64.9, 83.8),
    ("Z-KD", "QAT", "w4a8"): (75.5, 70.5, 85.9),
    ("Z-KD", "PTQ", "w4a4"): (58.6, 53.2, 80.1),
    ("Z-KD", "QAT", "w4a4"): (73.0, 67.8, 84.9),
}

# QAT with cross-entropy only (Z-KD student): bits -> (top-1 %, AUROC %)
QAT_CE = {"w8a8": (76.2, 86.1), "w4a8": (74.4, 85.4), "w4a4": (71.1, 84.0)}

# CE weight sweep (Z-KD): weight -> (logit std, mean conf %, top-1 %, ECE %)
CE_SWEEP = {
    0.1: (0.16, 4.8, 76.6, 71.8),
    0.5: (0.55, 18.4, 76.1, 57.7),
    1.0: (0.96, 38.2, 75.3, 37.1),
}

# base temperature sweep (Z-KD): T -> (top-1 %, mean conf %, ECE %)
TEMP_SWEEP = {
    1: (75.8, 4.6, 71.2),
    2: (76.6, 4.8, 71.8),
    3: (76.4, 5.0, 71.4),
    4: (75.9, 5.1, 70.8),
}

# per-sample affine fit z_q = a z_fp + b (QAT): (method, bits) -> (mean a, std a, R^2, affine share %)
AFFINE = {
    ("KD", "w8a8"): (1.00, 0.01, 0.999, 22),
    ("KD", "w4a8"): (1.04, 0.06, 0.964, 31),
    ("KD", "w4a4"): (1.09, 0.12, 0.897, 36),
    ("Z-KD", "w8a8"): (1.01, 0.03, 0.998, 38),
    ("Z-KD", "w4a8"): (1.18, 0.15, 0.958, 57),
    ("Z-KD", "w4a4"): (1.37, 0.27, 0.886, 63),
}


# confidence gap G = mean confidence - accuracy (%p), H1 and H3.
def gap_fp32(m):
    """G of an FP32 model (m may be "Teacher"); measured: mean confidence - accuracy on the evaluation split."""
    acc, _, conf, _, _ = TEACHER if m == "Teacher" else FP32[m]
    return conf - acc


def gap_quant(m, mode, bits):
    """Guess: |G| follows the ECE change from FP32 and keeps the FP32 sign."""
    _, ece_fp, _, _, _ = FP32[m]
    g = gap_fp32(m)
    _, ece_q, _ = QUANT[m, mode, bits]
    return float(np.sign(g)) * (ece_q - (ece_fp - abs(g)))


# readouts re-fitted (T, tau, p) on the calibration split of each model itself, QAT for the quantized
# models: (method, "FP32"|bits) -> {readout: (ECE %, AUROC %)}; pNorm is not a probability (no ECE).
READOUT_Q = {(m, "FP32"): v for m, v in READOUT.items()}
READOUT_Q.update(
    {
        ("KD", "w4a8"): {
            "MSP": (2.9, 85.3),
            "MSP+TS": (2.6, 85.3),
            "Std.": (4.3, 85.4),
            "pNorm": (None, 85.5),
        },
        ("KD", "w4a4"): {
            "MSP": (4.0, 84.3),
            "MSP+TS": (3.1, 84.3),
            "Std.": (4.9, 84.4),
            "pNorm": (None, 84.5),
        },
        ("KD w/o std.", "w4a8"): {
            "MSP": (6.9, 85.4),
            "MSP+TS": (3.3, 85.5),
            "Std.": (4.8, 85.6),
            "pNorm": (None, 85.7),
        },
        ("KD w/o std.", "w4a4"): {
            "MSP": (8.2, 84.4),
            "MSP+TS": (3.9, 84.5),
            "Std.": (5.3, 84.6),
            "pNorm": (None, 84.7),
        },
        ("Z-KD", "w4a8"): {
            "MSP": (70.5, 85.9),
            "MSP+TS": (4.4, 86.0),
            "Std.": (1.8, 86.2),
            "pNorm": (None, 86.3),
        },
        ("Z-KD", "w4a4"): {
            "MSP": (67.8, 84.9),
            "MSP+TS": (6.1, 85.0),
            "Std.": (2.6, 85.3),
            "pNorm": (None, 85.4),
        },
    }
)
READOUT_BITS = ["FP32", "w4a8", "w4a4"]


def advantage(m, bits):
    """H5: ECE(MSP+TS) - ECE(Std.), %p. Positive = the standardized readout is better calibrated."""
    r = READOUT_Q[m, bits]
    return r["MSP+TS"][0] - r["Std."][0]


# placeholder seed standard deviations for error bars (a guess like everything else here)
SEED_SD = {"gap": 0.6, "std": 0.02, "conf": 0.8, "acc": 0.25, "adv": 0.3}


def seed_sd(kind, *key):
    """Seed standard deviation for one plotted point. kind: gap (key: m, mode, bits; mode=None for FP32),
    std / conf / acc (key: CE weight), adv (key: m, bits). The guess ignores the key."""
    return SEED_SD[kind]


# offloading with thresholds re-fitted on each model (server = teacher). Simulated from accuracy and
# AUROC with a binormal confidence model, so that the curve and the table come from the same guess.
R_GRID = np.round(np.arange(0, 1.0001, 0.01), 2)
R_STAR = (0.1, 0.2, 0.3)


def offload_curve(m, bits="FP32", mode="QAT", n=200_000, seed=0):
    from scipy.stats import norm

    acc_s, auroc = (
        (FP32[m][0], FP32[m][3])
        if bits == "FP32"
        else (QUANT[m, mode, bits][0], QUANT[m, mode, bits][2])
    )
    acc_t, p1 = TEACHER[0] / 100, 0.93  # P(teacher correct | student correct)
    p0 = (acc_t - acc_s / 100 * p1) / (1 - acc_s / 100)
    rng = np.random.default_rng(seed)
    hs = rng.random(n) < acc_s / 100
    ht = np.where(hs, rng.random(n) < p1, rng.random(n) < p0)
    score = rng.normal(np.where(hs, np.sqrt(2) * norm.ppf(auroc / 100), 0.0), 1.0)
    order = np.argsort(score)  # lowest confidence offloaded first
    gain = np.concatenate(
        [[0], np.cumsum(ht[order].astype(int) - hs[order].astype(int))]
    )
    k = np.round(R_GRID * n).astype(int)
    return R_GRID, 100 * (hs.mean() + gain[k] / n)


def offload_at(m, bits, r, mode="QAT"):
    grid, acc = offload_curve(m, bits, mode)
    return float(acc[np.argmin(abs(grid - r))])


# reliability bins (FP32, MSP): method -> [(share, mean conf, bin accuracy)] for 10 equal-width bins
_SHARE = {
    "under": [0.96, 0.04] + [0.0] * 8,
    "over": [0.004, 0.012, 0.022, 0.03, 0.038, 0.046, 0.058, 0.074, 0.106, 0.61],
}
_CONF = [0.05 + 0.1 * i for i in range(10)]


def _bins(kind, top1, mean_conf):
    """Bins whose shares follow `kind` and whose mean confidence and accuracy match the inputs."""
    share = _SHARE[kind]
    base = sum(s * c for s, c in zip(share, _CONF))
    conf = [min(max(c + (mean_conf / 100 - base), 0.01), 0.995) for c in _CONF]
    gap = top1 / 100 - sum(s * c for s, c in zip(share, conf))
    return [(s, c, min(max(c + gap, 0.0), 1.0)) for s, c in zip(share, conf)]


RELIABILITY = {
    m: _bins("under" if FP32[m][2] < 50 else "over", FP32[m][0], FP32[m][2])
    for m in ("KD", "KD w/o std.", "Z-KD")
}


def summary(bins):
    """(accuracy, mean confidence, ECE) in percent from reliability bins."""
    acc = sum(s * a for s, _, a in bins)
    conf = sum(s * c for s, c, _ in bins)
    ece = sum(s * abs(a - c) for s, c, a in bins)
    return 100 * acc, 100 * conf, 100 * ece


def check():
    """Internal consistency of the guesses."""
    for m, (acc, ece, conf, _, _) in FP32.items():
        assert ece >= abs(acc - conf) - 0.05, (m, ece, acc, conf)
    for m, bins in RELIABILITY.items():
        assert abs(sum(s for s, _, _ in bins) - 1) < 1e-9, m
        acc, conf, _ = summary(bins)
        assert abs(acc - FP32[m][0]) < 0.2 and abs(conf - FP32[m][2]) < 0.2, (
            m,
            acc,
            conf,
        )
    for (
        m,
        bits,
    ), r in READOUT_Q.items():  # the MSP column repeats Table quant / Table fp32
        ref = FP32[m][1] if bits == "FP32" else QUANT[m, "QAT", bits][1]
        assert r["MSP"][0] == ref, (m, bits)
    assert CE_SWEEP[0.1][1] == FP32["Z-KD"][2] and TEMP_SWEEP[2][0] == FP32["Z-KD"][0]
    grid, acc = offload_curve("Z-KD")
    assert abs(acc[0] - FP32["Z-KD"][0]) < 0.3 and abs(acc[-1] - TEACHER[0]) < 0.3


if __name__ == "__main__":
    check()
    for m, bins in RELIABILITY.items():
        print(m, "acc %.2f conf %.2f ece %.2f" % summary(bins))
    for m in METHODS:
        print(
            m,
            "G fp32 %+.1f" % gap_fp32(m),
            ["%+.1f" % gap_quant(m, mo, b) for mo in ("PTQ", "QAT") for b in BITS],
        )
    for m in METHODS:
        print(
            m,
            [round(offload_at(m, b, 0.2), 1) for b in ["FP32"] + BITS],
            [round(offload_at(m, "FP32", r), 1) for r in R_STAR],
        )
    for m in READOUT:
        print(m, ["%+.1f" % advantage(m, b) for b in READOUT_BITS])
