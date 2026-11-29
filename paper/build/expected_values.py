"""EXPECTED values for the temporary draft. NOT MEASURED. No experiment has been run.

Replace this file with numbers from experiments/runs/*/results.json before any submission.

Anchors used for the guesses:
- Teacher / Scratch / KD / Z-KD top-1: Table 1 of Sun et al. (CVPR 2024): 79.42 / 72.50 / 73.33 / 76.62.
- Z-KD under-confidence: baseline repository log (test cross-entropy 3.88 at 76.28 % accuracy,
  close to uniform for 100 classes). The log does not state the mean confidence.
- Everything else is a guess that follows hypotheses H1-H5.
MODEL (parameters, size, MACs) is NOT a guess: computed from the model definitions in the repository.
"""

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

# threshold reused from FP32, r* = 20 %, QAT: (method, readout) -> [(delta r %p, system acc %) per bits]
OFFLOAD_REUSE = {
    ("KD", "MSP"): [(0.6, 78.6), (3.8, 78.4), (9.5, 77.9)],
    ("KD", "MSP+TS"): [(0.6, 78.6), (3.5, 78.3), (8.8, 77.7)],
    ("KD", "Std."): [(0.5, 78.6), (3.1, 78.2), (7.9, 77.4)],
    ("KD", "pNorm"): [(0.5, 78.7), (3.2, 78.3), (8.0, 77.5)],
    ("KD w/o std.", "MSP"): [(0.9, 78.9), (4.6, 78.9), (11.2, 78.4)],
    ("KD w/o std.", "MSP+TS"): [(0.8, 78.9), (4.0, 78.7), (10.1, 78.1)],
    ("KD w/o std.", "Std."): [(0.7, 78.9), (3.4, 78.5), (8.6, 77.6)],
    ("KD w/o std.", "pNorm"): [(0.7, 79.0), (3.5, 78.6), (8.7, 77.7)],
    ("Z-KD", "MSP"): [(3.9, 80.9), (14.8, 81.4), (27.6, 81.2)],
    ("Z-KD", "MSP+TS"): [(2.4, 80.6), (9.6, 80.8), (19.3, 80.4)],
    ("Z-KD", "Std."): [(0.4, 80.2), (2.1, 79.5), (5.2, 78.2)],
    ("Z-KD", "pNorm"): [(0.4, 80.2), (2.0, 79.5), (5.0, 78.2)],
}

# threshold re-fitted on each model, r* = 20 %, QAT: method -> system acc % for [FP32] + BITS (Std. readout)
OFFLOAD_REFIT = {
    "Scratch": [78.0, 77.9, 77.2, 75.6],
    "KD": [78.6, 78.5, 77.8, 76.2],
    "KD w/o std.": [78.9, 78.8, 78.0, 76.4],
    "Z-KD": [80.2, 80.1, 79.2, 77.4],
}

# Z-KD, QAT w4a8, reused threshold: readout -> delta r (%p) at r* = 10, 20, 30 %
R_SWEEP = {
    "MSP": (9.1, 14.8, 17.9),
    "MSP+TS": (6.0, 9.6, 11.8),
    "Std.": (1.3, 2.1, 2.6),
}

# reliability bins, Z-KD: key -> (target top-1 %, [(share, mean conf, bin accuracy or None)])
_STD_SHARE = [0.0, 0.015, 0.04, 0.06, 0.08, 0.08, 0.09, 0.10, 0.125, 0.41]
_STD_CONF = [0.05, 0.17, 0.26, 0.35, 0.45, 0.55, 0.65, 0.75, 0.855, 0.97]
RELIABILITY = {
    ("MSP", "FP32"): [(0.96, 0.045, 0.757), (0.04, 0.12, 0.970)]
    + [(0.0, 0.0, 0.0)] * 8,
    ("MSP", "w4a8"): [(0.95, 0.046, 0.744), (0.05, 0.12, 0.964)]
    + [(0.0, 0.0, 0.0)] * 8,
}


def _std_bins(top1, shift):
    """Shift the bin confidences so that (accuracy - mean confidence) equals the intended gap."""
    conf = [min(c + shift, 0.995) for c in _STD_CONF]
    mean_conf = sum(s * c for s, c in zip(_STD_SHARE, conf))
    gap = top1 / 100 - mean_conf
    return [(s, c, min(max(c + gap, 0.0), 1.0)) for s, c in zip(_STD_SHARE, conf)]


RELIABILITY[("Std.", "FP32")] = _std_bins(76.6, 0.0)
RELIABILITY[("Std.", "w4a8")] = _std_bins(75.5, 0.012)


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
    for key, bins in RELIABILITY.items():
        assert abs(sum(s for s, _, _ in bins) - 1) < 1e-9, key
    acc, conf, ece = summary(RELIABILITY[("MSP", "FP32")])
    assert (
        abs(acc - FP32["Z-KD"][0]) < 0.2
        and abs(ece - FP32["Z-KD"][1]) < 0.3
        and abs(conf - FP32["Z-KD"][2]) < 0.2
    )
    acc, _, ece = summary(RELIABILITY[("MSP", "w4a8")])
    assert (
        abs(acc - QUANT["Z-KD", "QAT", "w4a8"][0]) < 0.2
        and abs(ece - QUANT["Z-KD", "QAT", "w4a8"][1]) < 0.3
    )
    acc, _, ece = summary(RELIABILITY[("Std.", "FP32")])
    assert abs(ece - READOUT["Z-KD"]["Std."][0]) < 0.3, ece
    assert CE_SWEEP[0.1][1] == FP32["Z-KD"][2] and TEMP_SWEEP[2][0] == FP32["Z-KD"][0]


if __name__ == "__main__":
    check()
    for key, bins in RELIABILITY.items():
        print(key, "acc %.2f conf %.2f ece %.2f" % summary(bins))
