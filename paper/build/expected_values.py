"""EXPECTED values for the temporary draft v3. NOT FINAL MEASUREMENTS.

Scope follows specs/EXPERIMENT_GUIDE_LITE.md: two students (KD w/o std. = M1p, Z-KD = M2), three seeds,
weight-only PTQ (W8/W6/W4/W3) and PyTorch FX static INT8 (W8A8), no new training.

Anchors:
- "PR" = Paper Review extension notebook (Paper Review/확장실험.ipynb), mean of seeds 42-44. Those numbers were
  measured on `student_best` (a checkpoint picked on the test set), so they may NOT go into the paper. The lite
  guide re-runs the same code on `student_latest`; the measured module will replace this file.
- "guess" = no measurement yet; follows the hypotheses H1-H4 of the lite guide.

The paper tables (content_ikeee.py) and figures (figures/src/fig_results.py) read every number from this
module. To switch to measured numbers, write a module with the same names and set PAPER_VALUES=<module>.
"""

import numpy as np

METHODS = ["KD w/o std.", "Z-KD"]
SETTINGS = [
    "W8",
    "W6",
    "W4",
    "W3",
    "INT8",
]  # quantized students; W = weight-only PTQ, INT8 = FX static W8A8
ALL = ["FP32"] + SETTINGS

# PR, efficiency cell (identical for both methods: same architecture). Size = saved state_dict, MB.
# Latency = CPU, batch 1, median of 300 runs after 50 warm-up runs, ms. Server CPU, not an IoT device.
MODEL = {
    "teacher": dict(
        params=7_433_860, macs=1_083_040_768, size_mb=29.841, lat1=21.193, lat4=9.020
    ),
    "student": dict(
        params=1_233_540, macs=177_071_104, size_mb=4.965, lat1=3.570, lat4=1.673
    ),
    "student_int8": dict(
        params=1_233_540, macs=177_071_104, size_mb=1.283, lat1=1.277, lat4=0.792
    ),
}

# (top-1 %, ECE %, mean confidence %, AUROC %, logit std). top-1 / ECE / conf: PR; AUROC: guess.
# Teacher: top-1 and ECE from PR; confidence, AUROC, and logit std are guesses.
TEACHER = (79.42, 8.45, 87.87, 87.6, 3.80)
FP32 = {
    "KD w/o std.": (73.98, 11.86, 85.84, 86.0, 3.667),
    "Z-KD": (76.26, 73.73, 2.53, 86.4, 0.115),
}

# (method, setting): (top-1 %, ECE %, mean confidence %, AUROC %). top-1 / ECE / conf: PR; AUROC: guess.
QUANT = {
    ("KD w/o std.", "W8"): (73.95, 11.88, 85.82, 86.0),
    ("KD w/o std.", "W6"): (73.32, 12.45, 85.77, 85.8),
    ("KD w/o std.", "W4"): (65.53, 16.60, 82.12, 84.5),
    ("KD w/o std.", "W3"): (21.76, 57.29, 79.05, 70.0),
    ("KD w/o std.", "INT8"): (73.25, 12.34, 85.55, 85.8),
    ("Z-KD", "W8"): (76.27, 73.73, 2.53, 86.4),
    ("Z-KD", "W6"): (76.02, 73.51, 2.51, 86.2),
    ("Z-KD", "W4"): (71.30, 69.07, 2.24, 85.2),
    ("Z-KD", "W3"): (44.20, 42.49, 1.71, 76.0),
    ("Z-KD", "INT8"): (75.00, 72.41, 2.59, 86.0),
}


def acc(m, s):
    return FP32[m][0] if s == "FP32" else QUANT[m, s][0]


def ece(m, s):
    return FP32[m][1] if s == "FP32" else QUANT[m, s][1]


def auroc(m, s):
    return FP32[m][3] if s == "FP32" else QUANT[m, s][3]


def gap(m, s="FP32"):
    """G = mean confidence - accuracy (%p). m may be "Teacher" (FP32 only)."""
    if m == "Teacher":
        return TEACHER[2] - TEACHER[0]
    conf = FP32[m][2] if s == "FP32" else QUANT[m, s][2]
    return conf - acc(m, s)


# readout ECE (%) after fitting T / tau on the calibration half of each model.
# MSP = table value; MSP+TS FP32 and INT8: PR (11-1 cell); the rest: guess.
_TS = {
    "KD w/o std.": dict(FP32=2.04, W8=2.05, W6=2.10, W4=3.00, W3=8.00, INT8=1.94),
    "Z-KD": dict(FP32=8.31, W8=8.30, W6=8.40, W4=9.50, W3=14.00, INT8=7.51),
}
_STD = {  # guess
    "KD w/o std.": dict(FP32=3.50, W8=3.50, W6=3.60, W4=4.40, W3=9.50, INT8=3.40),
    "Z-KD": dict(FP32=2.50, W8=2.50, W6=2.60, W4=3.20, W3=6.00, INT8=2.70),
}
READOUT = {
    (m, s): {"MSP": ece(m, s), "MSP+TS": _TS[m][s], "Std.": _STD[m][s]}
    for m in METHODS
    for s in ALL
}


def advantage(m, s):
    """H4: ECE(MSP+TS) - ECE(Std.), %p. Positive = the standardized readout is better calibrated."""
    r = READOUT[m, s]
    return r["MSP+TS"] - r["Std."]


# placeholder seed standard deviations for error bars (guess)
SEED_SD = {"gap": 0.6, "adv": 0.4}


def seed_sd(kind, *key):
    return SEED_SD[kind]


# offloading with thresholds re-fitted on each model (server = teacher, MSP). Simulated from accuracy and
# AUROC with a binormal confidence model so that curve and table come from the same guess.
R_GRID = np.round(np.arange(0, 1.0001, 0.01), 2)
R_STAR = (0.1, 0.2, 0.3)


def offload_curve(m, s="FP32", n=200_000, seed=0):
    from scipy.stats import norm

    acc_s, au = acc(m, s) / 100, auroc(m, s) / 100
    acc_t, p1 = TEACHER[0] / 100, 0.93  # P(teacher correct | student correct)
    p0 = min((acc_t - acc_s * p1) / (1 - acc_s), 1.0)
    rng = np.random.default_rng(seed)
    hs = rng.random(n) < acc_s
    ht = np.where(hs, rng.random(n) < p1, rng.random(n) < p0)
    score = rng.normal(np.where(hs, np.sqrt(2) * norm.ppf(au), 0.0), 1.0)
    order = np.argsort(score)  # lowest confidence offloaded first
    gain = np.concatenate(
        [[0], np.cumsum(ht[order].astype(int) - hs[order].astype(int))]
    )
    k = np.round(R_GRID * n).astype(int)
    return R_GRID, 100 * (hs.mean() + gain[k] / n)


def offload_at(m, s, r):
    grid, a = offload_curve(m, s)
    return float(a[np.argmin(abs(grid - r))])


# threshold reuse (guess): the FP32 readout parameters and threshold applied to the quantized model.
# (method, readout, setting) -> actual offloading ratio - r* (%p) at r* = 20 %.
REUSE_SETTINGS = ["W8", "W4", "INT8"]
REUSE_DEV = {
    ("KD w/o std.", "MSP", "W8"): 0.1,
    ("KD w/o std.", "MSP", "W4"): 6.5,
    ("KD w/o std.", "MSP", "INT8"): 0.9,
    ("KD w/o std.", "MSP+TS", "W8"): 0.1,
    ("KD w/o std.", "MSP+TS", "W4"): 6.3,
    ("KD w/o std.", "MSP+TS", "INT8"): 0.8,
    ("KD w/o std.", "Std.", "W8"): 0.1,
    ("KD w/o std.", "Std.", "W4"): 6.0,
    ("KD w/o std.", "Std.", "INT8"): 0.8,
    ("Z-KD", "MSP", "W8"): 0.2,
    ("Z-KD", "MSP", "W4"): 9.8,
    ("Z-KD", "MSP", "INT8"): 1.6,
    ("Z-KD", "MSP+TS", "W8"): 0.2,
    ("Z-KD", "MSP+TS", "W4"): 9.5,
    ("Z-KD", "MSP+TS", "INT8"): 1.5,
    ("Z-KD", "Std.", "W8"): 0.1,
    ("Z-KD", "Std.", "W4"): 4.1,
    ("Z-KD", "Std.", "INT8"): 0.7,
}

# reliability bins (FP32, MSP): method -> [(share, mean conf, bin accuracy)] for 10 equal-width bins (guess)
_SHARE = {
    "under": [0.99, 0.01] + [0.0] * 8,
    "over": [0.004, 0.012, 0.022, 0.03, 0.038, 0.046, 0.058, 0.074, 0.106, 0.61],
}
_CONF = [0.05 + 0.1 * i for i in range(10)]


def _bins(kind, top1, mean_conf):
    share = _SHARE[kind]
    base = sum(s * c for s, c in zip(share, _CONF))
    conf = [min(max(c + (mean_conf / 100 - base), 0.01), 0.995) for c in _CONF]
    g = top1 / 100 - sum(s * c for s, c in zip(share, conf))
    return [(s, c, min(max(c + g, 0.0), 1.0)) for s, c in zip(share, conf)]


RELIABILITY = {
    m: _bins("under" if FP32[m][2] < 50 else "over", FP32[m][0], FP32[m][2])
    for m in METHODS
}


def check():
    """Internal consistency of the expected values."""
    for m in METHODS:
        for s in ALL:
            assert ece(m, s) >= abs(gap(m, s)) - 0.05, (m, s)
            assert READOUT[m, s]["MSP"] == ece(m, s)
        assert abs(sum(sh for sh, _, _ in RELIABILITY[m]) - 1) < 1e-9, m
    for k in REUSE_DEV:
        assert (
            k[0] in METHODS
            and k[1] in ("MSP", "MSP+TS", "Std.")
            and k[2] in REUSE_SETTINGS
        ), k
    grid, a = offload_curve("Z-KD")
    assert abs(a[0] - FP32["Z-KD"][0]) < 0.3 and abs(a[-1] - TEACHER[0]) < 0.3


if __name__ == "__main__":
    check()
    for m in METHODS:
        print(m, "G", ["%+.1f" % gap(m, s) for s in ALL])
        print(m, "adv", ["%+.1f" % advantage(m, s) for s in ALL])
        print(m, "offload r*=0.2", [round(offload_at(m, s, 0.2), 1) for s in ALL])
