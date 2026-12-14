#!/usr/bin/env python3
"""KCI 논문 실험 코드 (8조 밭밭특공대) - specs/EXPERIMENT_GUIDE.md (2026-12-14판) 구현.

이 파일 하나에 학습 실행, 양자화(PTQ/QAT), 로짓 저장, 분석, 집계가 모두 들어 있다.
KCI_experiment.ipynb가 이 파일을 하위 프로세스로 실행한다. 명령줄에서 직접 써도 된다.

폴더 (BASE = 이 파일이 있는 폴더, 예: /home/user/Documents/이서영)
  BASE/logit-standardization-KD/   기존 구현체. 읽기만 한다 (수정하지 않음).
  BASE/results, BASE/results_ext   기존 실험 결과. 읽기만 한다.
  BASE/kci_exp/                    이 코드가 만드는 모든 파일
      fp32/<이름>/                 새로 학습한 FP32 학생 (구현체 train.py가 저장)
      qat_ckpt/<run_id>/           QAT 이어 학습용 체크포인트
      runs/<run_id>/               실행별 config.yaml, env.txt, train.log, logits_test.npz, results.json
      runs/split.npz               보정용/평가용 분할 (한 번 만들고 모든 실행이 공유)
      runs/summary.csv             seed 평균 집계 (summarize가 다시 만든다)
      logs/                        작업별 로그, 대기열 상태

명령 예
  python kci.py check
  python kci.py train --method M2 --T 2 --ce 0.5 --seed 42
  python kci.py eval-fp32
  python kci.py ptq
  python kci.py qat --method M2 --bits w4a8 --seed 42 [--ce-only]
  python kci.py analyze
  python kci.py summarize
  python kci.py report
  python kci.py queue --stage A --parallel 1
GPU는 CUDA_VISIBLE_DEVICES로 한 장만 보이게 해서 실행한다 (노트북이 설정한다).
"""

import argparse
import copy
import csv
import glob
import json
import math
import os
import platform
import random
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

# ----------------------------------------------------------------------------
# 경로와 고정 설정
# ----------------------------------------------------------------------------
BASE = Path(os.environ.get("KCI_BASE", Path(__file__).resolve().parent))
REPO = BASE / "logit-standardization-KD"
EXP = BASE / "kci_exp"
RUNS = EXP / "runs"
FP32_DIR = EXP / "fp32"
QAT_DIR = EXP / "qat_ckpt"
LOGS = EXP / "logs"
THIS = Path(__file__).resolve()

SEEDS = [42, 43, 44]          # 기존 체크포인트와 맞춤 (지침서의 0, 1, 2 대신)
BITS = ["w8a8", "w4a8", "w4a4"]
KD_YAML = "configs/cifar100/kd/resnet32x4_resnet8x4.yaml"
VANILLA_YAML = "configs/cifar100/vanilla.yaml"
TEACHER_CKPT = REPO / "download_ckpts" / "cifar_teachers" / "resnet32x4_vanilla" / "ckpt_epoch_240.pth"
TEACHER_TOP1_PAPER = 79.42    # Sun et al. 표 2
M2_REPO_LOG_LAST = 76.28      # 구현체 로그 logs/KD/kd,resnet32x4,resnet8x4,2,9.txt 마지막 epoch

# 방법 정의 (지침서 3절). T=0은 온도 없음(M0).
METHOD = {
    "M0": dict(name="Scratch", yaml=VANILLA_YAML, ce=1.0, kd=0.0, T=0, std=False),
    "M1": dict(name="KD", yaml=KD_YAML, ce=0.1, kd=0.9, T=4, std=False),
    "M1p": dict(name="KD w/o std.", yaml=KD_YAML, ce=0.1, kd=9.0, T=2, std=False),
    "M2": dict(name="Z-KD", yaml=KD_YAML, ce=0.1, kd=9.0, T=2, std=True),
}

# 기존 실험(main 브랜치 노트북)에서 학습한 체크포인트. 설정이 M1p, M2와 같다 (check에서 확인).
EXISTING = {
    ("M1p", 42): "results/cifar100_baselines/baseline_KD_g1",
    ("M1p", 43): "results_ext/cifar100_baselines/baseline_KD_s43",
    ("M1p", 44): "results_ext/cifar100_baselines/baseline_KD_s44",
    ("M2", 42): "results/cifar100_baselines/zscore_KD",
    ("M2", 43): "results_ext/cifar100_baselines/zscore_KD_s43",
    ("M2", 44): "results_ext/cifar100_baselines/zscore_KD_s44",
}
EXISTING_CONSOLE = {
    ("M1p", 42): "results/baseline_KD_g1_console.txt",
    ("M1p", 43): "results_ext/baseline_KD_s43_console.txt",
    ("M1p", 44): "results_ext/baseline_KD_s44_console.txt",
    ("M2", 42): "results/zscore_KD_console.txt",
    ("M2", 43): "results_ext/zscore_KD_s43_console.txt",
    ("M2", 44): "results_ext/zscore_KD_s44_console.txt",
}

# QAT 설정 (지침서 4.3, 고정)
QAT_EPOCHS = 30
QAT_LR = 0.005
N_CALIB = 1024
R_GRID = [round(i / 100, 2) for i in range(101)]


def ce_str(ce):
    return f"{float(ce):.1f}"


def run_id(m, T, ce, quant, bits, seed):
    """지침서 7절: <M>_t<온도>_ce<α>_<fp32|ptq|qat|qatce>_<fp|w8a8|w4a8|w4a4>_s<seed>"""
    return f"{m}_t{int(T)}_ce{ce_str(ce)}_{quant}_{bits}_s{seed}"


def train_name(m, T, ce, seed):
    return f"{m}_t{int(T)}_ce{ce_str(ce)}_s{seed}"


def default_variant(m):
    d = METHOD[m]
    return (m, d["T"], d["ce"])


def fp32_variants():
    """FP32로 학습하는 9개 설정 (지침서 3절)."""
    v = [default_variant(m) for m in ["M0", "M1", "M1p", "M2"]]
    v += [("M2", 2, 0.5), ("M2", 2, 1.0)]          # α 조절 (H2)
    v += [("M2", 1, 0.1), ("M2", 3, 0.1), ("M2", 4, 0.1)]  # 온도 조절 (표 5)
    return v


def is_default(m, T, ce):
    d = METHOD[m]
    return int(T) == int(d["T"]) and abs(float(ce) - d["ce"]) < 1e-9


def fp32_ckpt_dir(m, T, ce, seed):
    if is_default(m, T, ce) and (m, seed) in EXISTING:
        return BASE / EXISTING[(m, seed)]
    return FP32_DIR / train_name(m, T, ce, seed)


def fp32_done(m, T, ce, seed):
    d = fp32_ckpt_dir(m, T, ce, seed)
    w = d / "worklog.txt"
    return (d / "student_240").is_file() and w.is_file() and "best_acc" in w.read_text(encoding="utf-8", errors="replace")


def log(msg):
    print(time.strftime("[%m-%d %H:%M:%S] ") + str(msg), flush=True)


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=_json_default), encoding="utf-8")
    os.replace(tmp, path)


def _json_default(o):
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def clean(x):
    """NaN/inf를 None으로 (JSON용)."""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else float(x)
    return x


# ----------------------------------------------------------------------------
# 환경 정보
# ----------------------------------------------------------------------------
def env_text():
    lines = [f"python: {sys.version}", f"platform: {platform.platform()}"]
    try:
        import torch
        lines.append(f"torch: {torch.__version__} | cuda build: {torch.version.cuda}")
        if torch.cuda.is_available():
            lines.append(f"gpu: {torch.cuda.get_device_name(0)} | CUDA_VISIBLE_DEVICES={os.environ.get('CUDA_VISIBLE_DEVICES')}")
    except Exception as e:  # noqa
        lines.append(f"torch: import failed ({e})")
    smi = subprocess.run(["nvidia-smi", "--query-gpu=index,name,driver_version", "--format=csv,noheader"],
                         capture_output=True, text=True)
    lines.append("nvidia-smi:\n" + smi.stdout.strip())
    pf = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True)
    lines.append("pip freeze:\n" + pf.stdout.strip())
    return "\n".join(lines) + "\n"


def env_file():
    p = EXP / "env.txt"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(env_text(), encoding="utf-8")
    return p


def prepare_run_dir(rid, config, train_log_text=None):
    d = RUNS / rid
    d.mkdir(parents=True, exist_ok=True)
    (d / "config.yaml").write_text(json.dumps(config, ensure_ascii=False, indent=1, default=_json_default), encoding="utf-8")
    shutil.copy(env_file(), d / "env.txt")
    if train_log_text is not None:
        (d / "train.log").write_text(train_log_text, encoding="utf-8")
    return d


# ----------------------------------------------------------------------------
# torch 관련 (모델, 데이터, 양자화)
# ----------------------------------------------------------------------------
def torch_setup(seed=None):
    import torch
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    dev = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    if dev.type == "cpu":
        log("경고: CUDA가 없어 CPU로 실행합니다.")
    return dev


def load_net(arch, path):
    import torch
    from mdistiller.models import cifar_model_dict
    net = cifar_model_dict[arch][0](num_classes=100)
    state = torch.load(path, map_location="cpu", weights_only=False)
    net.load_state_dict(state["model"])
    return net.eval()


def test_transform():
    from mdistiller.dataset.cifar100 import get_cifar100_test_transform
    return get_cifar100_test_transform()


def train_transform():
    from mdistiller.dataset.cifar100 import get_cifar100_train_transform
    return get_cifar100_train_transform()


_CACHE = {}


def test_tensors():
    """시험 영상 10,000장 (시험용 전처리)."""
    if "test" not in _CACHE:
        import torch
        from torchvision.datasets import CIFAR100
        ds = CIFAR100(str(REPO / "data"), train=False, download=False, transform=test_transform())
        xs = torch.stack([ds[i][0] for i in range(len(ds))])
        ys = torch.tensor(ds.targets, dtype=torch.long)
        _CACHE["test"] = (xs, ys)
    return _CACHE["test"]


def calib_tensors():
    """PTQ 활성값 범위용: 학습 영상 중 1,024장, 증강 없는 시험용 전처리 (지침서 4.2)."""
    if "calib" not in _CACHE:
        import torch
        from torchvision.datasets import CIFAR100
        ds = CIFAR100(str(REPO / "data"), train=True, download=False, transform=test_transform())
        idx = np.random.default_rng(0).choice(50000, N_CALIB, replace=False)
        _CACHE["calib"] = torch.stack([ds[int(i)][0] for i in idx])
    return _CACHE["calib"]


def predict(net, dev, X, bs=500):
    import torch
    net = net.to(dev).eval()
    outs = []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            out = net(X[i:i + bs].to(dev, non_blocking=True))
            if isinstance(out, (tuple, list)):
                out = out[0]
            outs.append(out.float().cpu())
    return torch.cat(outs).numpy().astype(np.float32)


def model_stats(net):
    """파라미터 수, MAC, 비트별 크기(KB). 첫 Conv·마지막 FC는 8비트, BatchNorm과 bias는 32비트."""
    import torch
    import torch.nn as nn
    net = copy.deepcopy(net).cpu().eval()
    macs = 0

    def hook(mod, inp, out):
        nonlocal macs
        if isinstance(mod, nn.Conv2d):
            macs += out.numel() // out.shape[0] * (mod.in_channels // mod.groups) * mod.kernel_size[0] * mod.kernel_size[1]
        elif isinstance(mod, nn.Linear):
            macs += mod.in_features * mod.out_features

    hs = [m.register_forward_hook(hook) for m in net.modules() if isinstance(m, (nn.Conv2d, nn.Linear))]
    with torch.no_grad():
        net(torch.zeros(1, 3, 32, 32))
    for h in hs:
        h.remove()
    params = sum(p.numel() for p in net.parameters())
    layers = [m for m in net.modules() if isinstance(m, (nn.Conv2d, nn.Linear))]
    first, last = layers[0], layers[-1]
    w_ids = {id(m.weight) for m in layers}

    def size_kb(wbits):
        bits = 0
        for p in net.parameters():
            if id(p) in w_ids:
                mod = next(m for m in layers if m.weight is p)
                b = 8 if (mod is first or mod is last) else wbits
                bits += p.numel() * b
            else:
                bits += p.numel() * 32
        return bits / 8 / 1024

    return {"params": int(params), "macs": int(macs),
            "size_kb": {"fp": params * 4 / 1024, "w8": size_kb(8), "w4": size_kb(4)}}


# --- fake quantization (지침서 4.1, 논문 식 (11)-(15)) ---------------------------
def fq_weight(w, bits):
    """출력 채널별 대칭: s_c = max|w_c| / (2^(b-1)-1). 역전파는 그대로 통과(STE)."""
    import torch
    q = 2 ** (bits - 1) - 1
    dims = tuple(range(1, w.dim()))
    s = w.detach().abs().amax(dim=dims, keepdim=True).clamp(min=1e-12) / q
    wq = torch.clamp(torch.round(w / s), -q, q) * s
    return w + (wq - w).detach()


def fq_act(x, xmin, xmax, bits):
    """텐서별 비대칭: s = (x_max-x_min)/(2^b-1), p = round(-x_min/s).
    역전파: [x_min, x_max] 안에서는 1, 밖에서는 0 (식 (15))."""
    import torch
    n = 2 ** bits - 1
    s = torch.clamp((xmax - xmin) / n, min=1e-12)
    p = torch.round(-xmin / s)
    xq = (torch.clamp(torch.round(x / s) + p, 0, n) - p) * s
    xc = torch.maximum(torch.minimum(x, xmax), xmin)
    return xc + (xq - xc).detach()


def _qmodules():
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    class ActQ(nn.Module):
        """mode: calib(최솟값·최댓값 기록, 양자화 안 함) / ema(학습 중 지수이동평균 갱신) / fixed"""

        def __init__(self, bits):
            super().__init__()
            self.bits = bits
            self.mode = "fixed"
            self.momentum = 0.9
            self.register_buffer("xmin", torch.tensor(0.0))
            self.register_buffer("xmax", torch.tensor(0.0))
            self.register_buffer("inited", torch.tensor(False))

        def forward(self, x):
            if self.mode == "calib":
                mn, mx = x.detach().min(), x.detach().max()
                if not bool(self.inited):
                    self.xmin.copy_(mn)
                    self.xmax.copy_(mx)
                    self.inited.fill_(True)
                else:
                    self.xmin.copy_(torch.minimum(self.xmin, mn))
                    self.xmax.copy_(torch.maximum(self.xmax, mx))
                return x
            if self.mode == "ema" and self.training:
                mn, mx = x.detach().min(), x.detach().max()
                self.xmin.mul_(self.momentum).add_((1 - self.momentum) * mn)
                self.xmax.mul_(self.momentum).add_((1 - self.momentum) * mx)
            return fq_act(x, self.xmin, self.xmax, self.bits)

    class QConv(nn.Module):
        def __init__(self, conv, wbits, abits):
            super().__init__()
            self.conv, self.wbits = conv, wbits
            self.in_q = ActQ(abits)
            self.quant_weight = True

        def forward(self, x):
            x = self.in_q(x)
            w = fq_weight(self.conv.weight, self.wbits) if self.quant_weight else self.conv.weight
            c = self.conv
            return F.conv2d(x, w, c.bias, c.stride, c.padding, c.dilation, c.groups)

    class QLinear(nn.Module):
        def __init__(self, fc, wbits, abits, out_bits=None):
            super().__init__()
            self.fc, self.wbits = fc, wbits
            self.in_q = ActQ(abits)
            self.out_q = ActQ(out_bits) if out_bits else None
            self.quant_weight = True

        def forward(self, x):
            x = self.in_q(x)
            w = fq_weight(self.fc.weight, self.wbits) if self.quant_weight else self.fc.weight
            y = F.linear(x, w, self.fc.bias)
            return self.out_q(y) if self.out_q is not None else y

    return ActQ, QConv, QLinear


def quantize_model(net, wbits, abits):
    """ResNet8x4에 fake quantization을 씌운다.
    첫 Conv와 마지막 FC: 가중치·입력 8비트. 출력 로짓: 8비트. 나머지 Conv(downsample 포함): wbits/abits.
    BatchNorm은 접지 않고 32비트로 둔다. 잔차 덧셈과 평균 풀링은 양자화하지 않는다."""
    import torch.nn as nn
    ActQ, QConv, QLinear = _qmodules()
    net = copy.deepcopy(net)
    net.conv1 = QConv(net.conv1, 8, 8)
    net.fc = QLinear(net.fc, 8, 8, out_bits=8)

    def rec(mod):
        for name, ch in mod.named_children():
            if isinstance(ch, (QConv, QLinear)):
                continue
            if isinstance(ch, nn.Conv2d):
                setattr(mod, name, QConv(ch, wbits, abits))
            elif isinstance(ch, nn.Linear):
                setattr(mod, name, QLinear(ch, wbits, abits))
            else:
                rec(ch)

    rec(net)
    return net


def parse_bits(bits):
    m = re.fullmatch(r"w(\d+)a(\d+)", bits)
    return int(m.group(1)), int(m.group(2))


def set_qmode(net, mode):
    for m in net.modules():
        if type(m).__name__ == "ActQ":
            m.mode = mode


def set_quant_weight(net, flag):
    for m in net.modules():
        if hasattr(m, "quant_weight"):
            m.quant_weight = flag


def calibrate(qnet, dev, X, bs=256):
    """FP32 가중치 상태에서 1,024장을 통과시켜 층별 입력과 로짓의 최솟값·최댓값을 기록한다."""
    import torch
    qnet = qnet.to(dev).eval()
    set_quant_weight(qnet, False)
    set_qmode(qnet, "calib")
    with torch.no_grad():
        for i in range(0, len(X), bs):
            qnet(X[i:i + bs].to(dev))
    set_quant_weight(qnet, True)
    set_qmode(qnet, "fixed")
    return qnet


def check_weight_levels(qnet):
    """자가 점검: 채널별 양자화 가중치의 서로 다른 값 개수 <= 2^b."""
    import torch
    for name, m in qnet.named_modules():
        if hasattr(m, "quant_weight"):
            w = m.conv.weight if hasattr(m, "conv") else m.fc.weight
            wq = fq_weight(w.detach(), m.wbits)
            for c in range(wq.shape[0]):
                k = torch.unique(wq[c]).numel()
                assert k <= 2 ** m.wbits, f"{name} 채널 {c}: 값 {k}개 > 2^{m.wbits}"


# ----------------------------------------------------------------------------
# 명령: check
# ----------------------------------------------------------------------------
def console_cfg(path):
    t = Path(path).read_text(encoding="utf-8", errors="replace")

    def g(k):
        m = re.search(k + r":\s*(\S+)", t)
        return m.group(1) if m else None

    return dict(ce=g("CE_WEIGHT"), kd=g("KD_WEIGHT"), T=g("TEMPERATURE"), std=g("LOGIT_STAND"),
                epochs=g("EPOCHS"), wd=g("WEIGHT_DECAY"), done="Best accuracy" in t)


def cmd_check(args):
    ok = True

    def bad(msg):
        nonlocal ok
        ok = False
        print("  [문제] " + msg)

    print("BASE:", BASE)
    for p in [REPO, REPO / "data" / "cifar-100-python", TEACHER_CKPT, REPO / KD_YAML, REPO / VANILLA_YAML]:
        print(("  있음 " if p.exists() else "  없음 ") + str(p))
        if not p.exists():
            bad(f"{p} 가 없습니다")
    tr = (REPO / "tools" / "train.py").read_text(encoding="utf-8")
    if 'experiment_name += ",".join(addtional_tags)' in tr:
        bad("tools/train.py에 폴더 이름 수정(이전 노트북 08번)이 적용되어 있지 않습니다. 실험 폴더 이름이 달라집니다.")
    else:
        print("  train.py 폴더 이름 수정: 적용됨")
    ut = (REPO / "mdistiller" / "engine" / "utils.py").read_text(encoding="utf-8")
    print("  utils.py torch.load weights_only 수정:", "적용됨" if "weights_only=False" in ut else "없음")
    if "weights_only=False" not in ut:
        bad("utils.py에 weights_only=False 수정이 없습니다 (torch 2.6 이상에서 교사 로딩 실패).")

    print("\n기존 체크포인트 (main 브랜치 실험) 설정 확인:")
    want = {"M1p": ("0.1", "9", "2", "false"), "M2": ("0.1", "9", "2", "true")}
    for (m, s), d in EXISTING.items():
        c = console_cfg(BASE / EXISTING_CONSOLE[(m, s)])
        got = (str(float(c["ce"])), str(int(float(c["kd"]))), str(int(float(c["T"]))), c["std"].lower())
        exp = want[m]
        match = got == (str(float(exp[0])), exp[1], exp[2], exp[3]) and c["epochs"] == "240" and c["done"]
        has = (BASE / d / "student_240").is_file()
        print(f"  {m:4s} seed {s}: CE {c['ce']} KD {c['kd']} T {c['T']} std {c['std']} epochs {c['epochs']} "
              f"student_240 {'있음' if has else '없음'} -> {'일치' if match and has else '불일치'}")
        if not (match and has):
            bad(f"{m} seed {s} 체크포인트 설정이 지침서와 다릅니다: {d}")

    du = shutil.disk_usage(BASE)
    print(f"\n디스크 여유: {du.free / 1e9:.0f} GB (필요량 대략: FP32 학습 1회 0.1 GB, QAT 1회 0.02 GB, 로짓 1회 4 MB)")
    if du.free < 10e9:
        bad("디스크 여유가 10 GB 미만입니다")
    EXP.mkdir(parents=True, exist_ok=True)
    print("환경 정보:", env_file())
    print("\n결과:", "모두 정상" if ok else "문제 있음 (위 [문제] 확인)")
    return 0 if ok else 1


# ----------------------------------------------------------------------------
# 명령: train (FP32, 구현체 train.py를 그대로 실행)
# ----------------------------------------------------------------------------
def cmd_train(args):
    m, T, ce, seed = args.method, args.T, args.ce, args.seed
    d = METHOD[m]
    T = d["T"] if T is None else T
    ce = d["ce"] if ce is None else ce
    if (m, seed) in EXISTING and is_default(m, T, ce) and not args.name:
        log(f"건너뜀: {m} seed {seed}는 기존 체크포인트를 씁니다 ({EXISTING[(m, seed)]})")
        return 0
    name = args.name or train_name(m, T, ce, seed)
    project = "smoke" if args.name else "fp32"
    out = EXP / project / name
    epochs = args.epochs or 240
    if not args.name and fp32_done(m, T, ce, seed):
        log(f"건너뜀 (이미 완료): {out}")
        return 0
    resume = (out / "latest").is_file() and not args.name
    # 구현체 cfg.py의 기본값은 KD_WEIGHT=9, TEMPERATURE=2 (정수)라서 yacs가 0.9 같은 실수 값을 거부한다.
    # 파일은 고치지 않고, 실행 직전에 메모리 안의 기본값만 실수형으로 바꾼다 (값은 그대로).
    launcher = (
        "import random, numpy as np, torch, runpy, sys; "
        f"random.seed({seed}); np.random.seed({seed}); "
        f"torch.manual_seed({seed}); torch.cuda.manual_seed_all({seed}); "
        "from mdistiller.engine.cfg import CFG as _C; "
        "_C.KD.TEMPERATURE = float(_C.KD.TEMPERATURE); "
        "_C.KD.LOSS.KD_WEIGHT = float(_C.KD.LOSS.KD_WEIGHT); "
        "_C.KD.LOSS.CE_WEIGHT = float(_C.KD.LOSS.CE_WEIGHT); "
        "sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
    )
    cmd = [sys.executable, "-u", "-c", launcher, "tools/train.py", "--cfg", d["yaml"]]
    if resume:
        cmd.append("--resume")
    if d["std"]:
        cmd += ["--logit-stand", "--base-temp", str(float(T)), "--kd-weight", str(float(d["kd"]))]
    opts = []
    if m != "M0":
        opts += ["KD.TEMPERATURE", str(float(T)), "KD.LOSS.CE_WEIGHT", str(float(ce)),
                 "KD.LOSS.KD_WEIGHT", str(float(d["kd"])), "EXPERIMENT.LOGIT_STAND", str(d["std"])]
    opts += ["EXPERIMENT.NAME", name, "EXPERIMENT.PROJECT", project, "LOG.PREFIX", str(EXP),
             "LOG.WANDB", "False", "LOG.SAVE_CHECKPOINT_FREQ", str(epochs), "SOLVER.EPOCHS", str(epochs),
             "DATASET.NUM_WORKERS", str(args.workers)]
    cmd += opts
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "TQDM_DISABLE": "1",
           "PYTHONPATH": os.pathsep.join(p for p in [str(REPO), os.environ.get("PYTHONPATH", "")] if p)}
    out.mkdir(parents=True, exist_ok=True)
    console = out / "console.txt"
    log(f"학습 시작: {name} | {d['name']} | CE {ce} KD {d['kd']} T {T} std {d['std']} | seed {seed} | "
        f"epochs {epochs} | resume {resume} | CUDA_VISIBLE_DEVICES={os.environ.get('CUDA_VISIBLE_DEVICES')}")
    log("명령: " + " ".join(cmd[4:]))
    t0 = time.time()
    with console.open("a", encoding="utf-8") as f:
        f.write(f"\n===== {time.ctime()} resume={resume}\n")
        p = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
        import io
        reader = io.TextIOWrapper(p.stdout, encoding="utf-8", errors="replace", newline="")
        line = ""
        while True:
            ch = reader.read(1)
            if not ch:
                break
            if ch == "\r":
                line = ""          # 진행바 갱신 줄은 버린다
            elif ch == "\n":
                f.write(line + "\n")
                f.flush()
                if "[EVAL] Top-1" in line or "INFO" in line or "Error" in line or "Traceback" in line:
                    print(line, flush=True)
                line = ""
            else:
                line += ch
        if line:
            f.write(line + "\n")
        rc = p.wait()
    log(f"종료: {name} rc={rc} ({(time.time() - t0) / 60:.1f}분)")
    if rc == 0 and not args.name:
        c = console_cfg(console)
        log(f"실제 사용된 설정: CE {c['ce']} KD {c['kd']} T {c['T']} LOGIT_STAND {c['std']} EPOCHS {c['epochs']}")
        if m == "M1" and c["T"] is not None and float(c["T"]) != 4:
            log("경고: M1인데 온도가 4가 아닙니다. 설정을 확인하세요.")
    return rc


# ----------------------------------------------------------------------------
# 명령: eval-fp32 (교사 포함, 로짓 저장)
# ----------------------------------------------------------------------------
def last_epoch_from_worklog(d):
    w = (Path(d) / "worklog.txt").read_text(encoding="utf-8", errors="replace")
    eps = re.findall(r"epoch: (\d+)\s*\nlr: [\d.]+\s*\ntrain_acc: [\d.]+\s*\ntrain_loss: [\d.]+\s*\ntest_acc: ([\d.]+)", w)
    return (int(eps[-1][0]), float(eps[-1][1])) if eps else (None, None)


def save_logits(d, logits, labels):
    np.savez(Path(d) / "logits_test.npz", logits=logits.astype(np.float32), labels=labels.astype(np.int64))


def cmd_eval_fp32(args):
    dev = torch_setup(0)
    X, y = test_tensors()
    yn = y.numpy()
    # 교사
    td = RUNS / "teacher"
    if not (td / "logits_test.npz").exists() or args.force:
        teacher = load_net("resnet32x4", TEACHER_CKPT)
        lg = predict(teacher, dev, X)
        top1 = float((lg.argmax(1) == yn).mean() * 100)
        prepare_run_dir("teacher", {"run_id": "teacher", "arch": "resnet32x4", "ckpt": str(TEACHER_CKPT),
                                    "stats": model_stats(teacher)})
        save_logits(td, lg, yn)
        log(f"교사 ResNet32x4: top-1 {top1:.2f}% (논문 {TEACHER_TOP1_PAPER})")
        if abs(top1 - TEACHER_TOP1_PAPER) > 0.5:
            log("멈춤: 교사 정확도가 논문값과 0.5%p 넘게 다릅니다 (지침서 11절 1).")
            return 2
    # 학생
    for (m, T, ce) in fp32_variants():
        for s in SEEDS:
            rid = run_id(m, T, ce, "fp32", "fp", s)
            if (RUNS / rid / "logits_test.npz").exists() and not args.force:
                continue
            if not fp32_done(m, T, ce, s):
                continue
            src = fp32_ckpt_dir(m, T, ce, s)
            net = load_net("resnet8x4", src / "student_240")
            lg = predict(net, dev, X)
            top1 = float((lg.argmax(1) == yn).mean() * 100)
            ep, logged = last_epoch_from_worklog(src)
            d = METHOD[m]
            cfg = {"run_id": rid, "method": m, "method_name": d["name"], "base_temp": None if m == "M0" else T,
                   "ce_weight": ce, "kd_weight": d["kd"], "logit_stand": d["std"], "quant": "fp32", "bits": "fp",
                   "seed": s, "ckpt": str(src / "student_240"), "epochs_completed": ep,
                   "existing_checkpoint": (m, s) in EXISTING and is_default(m, T, ce)}
            text = (src / "worklog.txt").read_text(encoding="utf-8", errors="replace")
            cons = src / "console.txt"
            if cons.exists():
                text += "\n\n===== console.txt\n" + cons.read_text(encoding="utf-8", errors="replace")
            elif (m, s) in EXISTING_CONSOLE and cfg["existing_checkpoint"]:
                text += "\n\n===== " + EXISTING_CONSOLE[(m, s)] + "\n" + (BASE / EXISTING_CONSOLE[(m, s)]).read_text(
                    encoding="utf-8", errors="replace")
            rd = prepare_run_dir(rid, cfg, text)
            save_logits(rd, lg, yn)
            flag = "" if logged is None or abs(top1 - logged) <= 0.05 else f"  [확인 필요: 로그 {logged}]"
            log(f"{rid}: top-1(마지막 epoch {ep}) {top1:.2f}%{flag}")
            if rid == run_id("M2", 2, 0.1, "fp32", "fp", 42):
                diff = top1 - M2_REPO_LOG_LAST
                log(f"점검 2: M2 seed 42 마지막 epoch {top1:.2f}% vs 구현체 로그 {M2_REPO_LOG_LAST} (차이 {diff:+.2f}%p)"
                    + ("  -> 1%p 넘게 다름, 원인 확인 필요" if abs(diff) > 1 else "  -> 통과"))
    return 0


# ----------------------------------------------------------------------------
# 명령: ptq
# ----------------------------------------------------------------------------
def cmd_ptq(args):
    dev = torch_setup(0)
    X, y = test_tensors()
    yn = y.numpy()
    Xc = calib_tensors()
    rc = 0
    for m in ["M0", "M1", "M1p", "M2"]:
        _, T, ce = default_variant(m)
        for s in SEEDS:
            fp_id = run_id(m, T, ce, "fp32", "fp", s)
            fp_path = RUNS / fp_id / "logits_test.npz"
            if not fp_path.exists():
                continue
            todo = [b for b in BITS if args.force or not (RUNS / run_id(m, T, ce, "ptq", b, s) / "logits_test.npz").exists()]
            if not todo:
                continue
            src = fp32_ckpt_dir(m, T, ce, s)
            net = load_net("resnet8x4", src / "student_240")
            z = np.load(fp_path)["logits"]
            fp_top1 = float((z.argmax(1) == yn).mean() * 100)
            errs = {}
            for b in BITS:
                wb, ab = parse_bits(b)
                q = calibrate(quantize_model(net, wb, ab), dev, Xc)
                check_weight_levels(q)
                lg = predict(q, dev, X)
                errs[b] = float(((lg - z) ** 2).mean())
                if b not in todo:
                    continue
                rid = run_id(m, T, ce, "ptq", b, s)
                top1 = float((lg.argmax(1) == yn).mean() * 100)
                d = METHOD[m]
                rd = prepare_run_dir(rid, {"run_id": rid, "method": m, "method_name": d["name"],
                                           "base_temp": None if m == "M0" else T, "ce_weight": ce, "kd_weight": d["kd"],
                                           "logit_stand": d["std"], "quant": "ptq", "bits": b, "seed": s,
                                           "ckpt": str(src / "student_240"), "calib": "train idx default_rng(0).choice(50000,1024)",
                                           "quant_cfg": "w per-channel sym, a per-tensor asym (layer inputs), first conv/fc/logit 8-bit, BN fp32"},
                                     f"PTQ {b} from {src / 'student_240'}\nFP32 top-1 {fp_top1:.2f}\nPTQ top-1 {top1:.2f}\n")
                save_logits(rd, lg, yn)
                log(f"{rid}: top-1 {top1:.2f}% (FP32 {fp_top1:.2f}%, 감소 {fp_top1 - top1:.2f}%p) logit MSE {errs[b]:.3g}")
                if b == "w8a8" and fp_top1 - top1 > 1.0:
                    log("멈춤: w8a8 PTQ 정확도가 FP32보다 1%p 넘게 떨어졌습니다. 양자화 구현을 확인하세요 (지침서 4.4).")
                    rc = 3
            assert errs["w8a8"] < errs["w4a8"] and errs["w8a8"] < errs["w4a4"], \
                f"자가 점검 실패: 8비트 로짓 오차가 4비트보다 작지 않습니다 {errs}"
            if rc:
                return rc
    return rc


# ----------------------------------------------------------------------------
# 명령: qat
# ----------------------------------------------------------------------------
def cmd_qat(args):
    import torch
    import torch.nn.functional as F
    m, b, s, ce_only = args.method, args.bits, args.seed, args.ce_only
    _, T, ce = default_variant(m)
    quant = "qatce" if ce_only else "qat"
    if ce_only and m != "M2":
        log("QAT-CE는 M2만 대상입니다 (지침서 4.3).")
    rid = run_id(m, T, ce, quant, b, s)
    if (RUNS / rid / "logits_test.npz").exists():
        log(f"건너뜀 (이미 완료): {rid}")
        return 0
    if not fp32_done(m, T, ce, s):
        log(f"건너뜀: FP32 체크포인트가 아직 없습니다 ({m} seed {s})")
        return 0
    dev = torch_setup(s)
    from torchvision.datasets import CIFAR100
    from mdistiller.distillers.KD import kd_loss
    src = fp32_ckpt_dir(m, T, ce, s)
    net = load_net("resnet8x4", src / "student_240")
    wb, ab = parse_bits(b)
    q = quantize_model(net, wb, ab)
    calibrate(q, dev, calib_tensors())          # PTQ 범위로 시작
    d = METHOD[m]
    use_kd = (not ce_only) and m != "M0"
    teacher = load_net("resnet32x4", TEACHER_CKPT).to(dev).eval() if use_kd else None
    ce_w = 1.0 if (ce_only or m == "M0") else d["ce"]
    kd_w = 0.0 if not use_kd else d["kd"]
    ds = CIFAR100(str(REPO / "data"), train=True, download=False, transform=train_transform())
    g = torch.Generator()
    g.manual_seed(s)
    loader = torch.utils.data.DataLoader(ds, batch_size=64, shuffle=True, num_workers=args.workers,
                                         generator=g, pin_memory=True, persistent_workers=args.workers > 0)
    q = q.to(dev)
    opt = torch.optim.SGD(q.parameters(), lr=QAT_LR, momentum=0.9, weight_decay=5e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=QAT_EPOCHS)
    ck = QAT_DIR / rid / "latest.pt"
    start = 1
    if ck.exists():
        st = torch.load(ck, map_location="cpu", weights_only=False)
        q.load_state_dict(st["model"])
        opt.load_state_dict(st["optimizer"])
        sched.load_state_dict(st["sched"])
        start = st["epoch"] + 1
        log(f"이어서 학습: epoch {start}부터")
    ck.parent.mkdir(parents=True, exist_ok=True)
    tlog = QAT_DIR / rid / "train.log"
    log(f"QAT 시작: {rid} | 손실 CE×{ce_w} + KD×{kd_w} (T {T}, std {d['std'] and use_kd}) | {QAT_EPOCHS} epoch lr {QAT_LR} cosine")
    X, y = test_tensors()
    yn = y.numpy()
    for ep in range(start, QAT_EPOCHS + 1):
        t0 = time.time()
        q.train()
        set_qmode(q, "ema")
        tot, n, correct = 0.0, 0, 0
        for xb, yb in loader:
            xb, yb = xb.to(dev, non_blocking=True), yb.to(dev, non_blocking=True)
            ls, _ = q(xb)
            loss = ce_w * F.cross_entropy(ls, yb)
            if use_kd:
                with torch.no_grad():
                    lt, _ = teacher(xb)
                loss = loss + kd_w * kd_loss(ls, lt, T, d["std"])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            tot += loss.item() * len(yb)
            n += len(yb)
            correct += (ls.argmax(1) == yb).sum().item()
        sched.step()
        set_qmode(q, "fixed")
        lg = predict(q, dev, X)
        acc = float((lg.argmax(1) == yn).mean() * 100)
        msg = (f"epoch {ep} lr {opt.param_groups[0]['lr']:.6f} train_loss {tot / n:.4f} train_acc {100 * correct / n:.2f} "
               f"test_acc {acc:.2f} ({time.time() - t0:.0f}s)")
        log(msg)
        with tlog.open("a", encoding="utf-8") as f:
            f.write(msg + "\n")
        torch.save({"model": q.state_dict(), "optimizer": opt.state_dict(), "sched": sched.state_dict(), "epoch": ep}, ck)
    set_qmode(q, "fixed")
    check_weight_levels(q)
    lg = predict(q, dev, X)
    top1 = float((lg.argmax(1) == yn).mean() * 100)
    rd = prepare_run_dir(rid, {"run_id": rid, "method": m, "method_name": d["name"], "base_temp": None if m == "M0" else T,
                               "ce_weight": ce, "kd_weight": d["kd"], "logit_stand": d["std"], "quant": quant, "bits": b,
                               "seed": s, "ckpt": str(src / "student_240"), "epochs_completed": QAT_EPOCHS,
                               "qat_loss": {"ce_weight": ce_w, "kd_weight": kd_w, "T": T, "std": bool(d["std"] and use_kd)},
                               "qat": {"epochs": QAT_EPOCHS, "lr": QAT_LR, "momentum": 0.9, "wd": 5e-4, "sched": "cosine",
                                       "batch": 64, "act_range": "PTQ init, EMA 0.9 in training, fixed in eval"}},
                         tlog.read_text(encoding="utf-8"))
    save_logits(rd, lg, yn)
    log(f"QAT 완료: {rid} top-1 {top1:.2f}%")
    return 0


# ----------------------------------------------------------------------------
# 분석 (numpy, 지침서 5, 6절)
# ----------------------------------------------------------------------------
def get_split():
    p = RUNS / "split.npz"
    if not p.exists():
        perm = np.random.default_rng(0).permutation(10000)
        RUNS.mkdir(parents=True, exist_ok=True)
        np.savez(p, cal=perm[:5000], eval=perm[5000:])
    s = np.load(p)
    return s["cal"], s["eval"]


def log_softmax(z):
    z = z - z.max(1, keepdims=True)
    return z - np.log(np.exp(z).sum(1, keepdims=True))


def softmax(z):
    return np.exp(log_softmax(z))


def zstd(z):
    """저장소 normalize와 같음: (z - mean) / (1e-7 + std), std는 C-1로 나눔."""
    mu = z.mean(1, keepdims=True)
    sd = z.std(1, ddof=1, keepdims=True)
    return (z - mu) / (1e-7 + sd)


def nll(z, y):
    return float(-log_softmax(z)[np.arange(len(y)), y].mean())


def fit_scale(z, y):
    """argmin_T NLL(softmax(z/T)), log T in [-7, 5], bounded."""
    from scipy.optimize import minimize_scalar
    r = minimize_scalar(lambda lt: nll(z / math.exp(lt), y), bounds=(-7, 5), method="bounded",
                        options={"xatol": 1e-6})
    at_edge = r.x < -7 + 1e-3 or r.x > 5 - 1e-3
    return math.exp(r.x), at_edge


def ece_bins(c, correct, n_bins):
    idx = np.minimum((c * n_bins).astype(int), n_bins - 1)
    out = []
    for k in range(n_bins):
        mk = idx == k
        if mk.any():
            out.append((float(mk.mean()), float(c[mk].mean()), float(correct[mk].mean())))
        else:
            out.append((0.0, None, None))
    return out


def ece(c, correct, n_bins=15):
    return 100 * sum(f * abs(a - cc) for f, cc, a in ece_bins(c, correct, n_bins) if f > 0)


def auroc(c, correct):
    from sklearn.metrics import roc_auc_score
    if correct.min() == correct.max():
        return float("nan")
    return 100 * float(roc_auc_score(correct, c))


def aurc(c, correct):
    order = np.argsort(-c, kind="stable")
    err = 1.0 - correct[order]
    risk = np.cumsum(err) / np.arange(1, len(err) + 1)
    return float(risk.mean())


def pnorm_conf(z, p):
    zc = z - z.mean(1, keepdims=True)
    norm = (np.abs(zc) ** p).sum(1) ** (1.0 / p)
    return zc.max(1) / np.maximum(norm, 1e-30)


def readout_metrics(prob_eval, y_eval, z_eval_for_nll=None):
    c = prob_eval.max(1)
    pred = prob_eval.argmax(1)
    correct = (pred == y_eval).astype(np.float64)
    acc = 100 * correct.mean()
    res = {
        "ece": ece(c, correct, 15),
        "nll": float(-np.log(np.maximum(prob_eval[np.arange(len(y_eval)), y_eval], 1e-300)).mean()),
        "mean_conf": 100 * float(c.mean()),
        "gap": 100 * float(c.mean()) - acc,
        "auroc": auroc(c, correct),
        "aurc": aurc(c, correct),
        "bins10": ece_bins(c, correct, 10),
    }
    return res, c, correct


def analyze_run(rid, split, teacher_correct_eval, notes_extra=""):
    d = RUNS / rid
    cfg = json.loads((d / "config.yaml").read_text(encoding="utf-8"))
    dat = np.load(d / "logits_test.npz")
    z = dat["logits"].astype(np.float64)
    y = dat["labels"].astype(np.int64)
    cal, ev = split
    zc, yc, ze, ye = z[cal], y[cal], z[ev], y[ev]
    notes = []
    out = {k: cfg.get(k) for k in ["run_id", "method", "base_temp", "ce_weight", "kd_weight", "logit_stand",
                                   "quant", "bits", "seed", "epochs_completed"]}
    out["teacher"], out["student"] = "resnet32x4", ("resnet32x4" if rid == "teacher" else "resnet8x4")
    out["top1_last"] = 100 * float((z.argmax(1) == y).mean())
    out["acc_eval"] = 100 * float((ze.argmax(1) == ye).mean())
    out["logit_std"] = float(ze.std(1, ddof=1).mean())
    st = STATS.get(out["student"])
    if st:
        out["params"], out["macs"] = st["params"], st["macs"]
        b = cfg.get("bits") or "fp"
        out["size_kb"] = st["size_kb"]["fp" if b == "fp" else ("w8" if b.startswith("w8") else "w4")]
    R = {}
    # MSP
    r, c_msp, corr = readout_metrics(softmax(ze), ye)
    r["param"] = None
    R["msp"] = r
    # MSP + 온도 보정
    Tt, edge = fit_scale(zc, yc)
    if edge:
        notes.append(f"msp_ts: T* {Tt:.3g}가 탐색 범위 경계")
    r, _, _ = readout_metrics(softmax(ze / Tt), ye)
    r["param"] = {"T": Tt}
    R["msp_ts"] = r
    # 표준화 판독
    sc, se = zstd(zc), zstd(ze)
    tau, edge = fit_scale(sc, yc)
    if edge:
        notes.append(f"std: tau* {tau:.3g}가 탐색 범위 경계")
    r, _, _ = readout_metrics(softmax(se / tau), ye)
    r["param"] = {"tau": tau}
    R["std"] = r
    # MaxLogit-pNorm: p는 보정용 데이터에서 AURC 최소
    corr_cal = (zc.argmax(1) == yc).astype(np.float64)
    best = min(range(1, 11), key=lambda p: aurc(pnorm_conf(zc, p), corr_cal))
    ce_ = pnorm_conf(ze, best)
    R["mlpn"] = {"param": {"p": best}, "ece": None, "nll": None, "mean_conf": None, "gap": None,
                 "auroc": auroc(ce_, corr), "aurc": aurc(ce_, corr)}
    out["readouts"] = R
    # 일차식 분해 (양자화 실행만)
    if cfg.get("quant") in ("ptq", "qat", "qatce"):
        fp = RUNS / run_id(cfg["method"], cfg["base_temp"] or 0, cfg["ce_weight"], "fp32", "fp", cfg["seed"]) / "logits_test.npz"
        if fp.exists():
            zf = np.load(fp)["logits"].astype(np.float64)[ev]
            out["affine_fit"] = affine_fit(zf, ze)
        else:
            notes.append("affine_fit: FP32 로짓 없음")
    # 전송 (MSP, 서버=교사)
    if teacher_correct_eval is not None and rid != "teacher":
        c_cal = softmax(zc).max(1)
        curve = []
        for rr in R_GRID:
            t = float(np.quantile(c_cal, rr))
            off = c_msp < t
            curve.append({"r": rr, "threshold": t, "ratio": float(off.mean()),
                          "acc_system": 100 * float(np.where(off, teacher_correct_eval, corr).mean())})
        out["offload_curve"] = curve
    vals, inv, cnt = np.unique(c_msp, return_inverse=True, return_counts=True)
    out["tie_frac"] = float((cnt[inv] > 1).mean())
    out["frac_below_0.5"] = float((c_msp < 0.5).mean())
    out["notes"] = "; ".join(notes + ([notes_extra] if notes_extra else []))
    write_json(d / "results.json", clean(out))
    return out


def affine_fit(z, zq):
    zm, qm = z.mean(1, keepdims=True), zq.mean(1, keepdims=True)
    dz, dq = z - zm, zq - qm
    a = (dz * dq).sum(1) / np.maximum((dz ** 2).sum(1), 1e-30)
    b = qm[:, 0] - a * zm[:, 0]
    res = zq - a[:, None] * z - b[:, None]
    sres = (res ** 2).sum()
    return {"mean_a": float(a.mean()), "std_a": float(a.std()),
            "r2": float(1 - sres / max(((zq - qm) ** 2).sum(), 1e-30)),
            "eta": float(100 * (1 - sres / max(((zq - z) ** 2).sum(), 1e-30)))}


STATS = {}


def load_stats():
    """교사 config.yaml에 저장한 모델 통계. 학생은 첫 FP32 실행에서 계산해 둔 값."""
    p = EXP / "model_stats.json"
    if p.exists():
        STATS.update(json.loads(p.read_text(encoding="utf-8")))


def cmd_stats(args):
    torch_setup(0)
    from mdistiller.models import cifar_model_dict
    out = {}
    for arch in ["resnet8x4", "resnet32x4"]:
        out[arch] = model_stats(cifar_model_dict[arch][0](num_classes=100))
    write_json(EXP / "model_stats.json", out)
    for k, v in out.items():
        print(k, v)
    return 0


def cmd_analyze(args):
    load_stats()
    split = get_split()
    cal, ev = split
    tpath = RUNS / "teacher" / "logits_test.npz"
    tcorr = None
    if tpath.exists():
        t = np.load(tpath)
        tcorr = (t["logits"].argmax(1) == t["labels"]).astype(np.float64)[ev]
    rids = sorted(p.parent.name for p in RUNS.glob("*/logits_test.npz"))
    # FP32를 먼저 (분해에 필요)
    rids.sort(key=lambda r: (0 if r == "teacher" else 1 if "_fp32_" in r else 2, r))
    n = 0
    for rid in rids:
        rj = RUNS / rid / "results.json"
        if rj.exists() and not args.force and rj.stat().st_mtime >= (RUNS / rid / "logits_test.npz").stat().st_mtime:
            continue
        analyze_run(rid, split, tcorr)
        n += 1
        log(f"분석: {rid}")
    log(f"분석 완료: 새로 {n}개, 전체 {len(rids)}개")
    return 0


# ----------------------------------------------------------------------------
# 집계 (지침서 8절)
# ----------------------------------------------------------------------------
READOUTS = ["msp", "msp_ts", "std", "mlpn"]
RMETRICS = ["ece", "nll", "mean_conf", "gap", "auroc", "aurc"]


def flat_row(r):
    row = {k: r.get(k) for k in ["run_id", "method", "base_temp", "ce_weight", "quant", "bits", "seed",
                                 "top1_last", "acc_eval", "logit_std", "tie_frac", "frac_below_0.5"]}
    for ro in READOUTS:
        for k in RMETRICS:
            row[f"{ro}.{k}"] = (r["readouts"].get(ro) or {}).get(k)
        prm = (r["readouts"].get(ro) or {}).get("param")
        row[f"{ro}.param"] = None if prm is None else list(prm.values())[0]
    e1, e2 = row.get("msp_ts.ece"), row.get("std.ece")
    row["advantage"] = None if e1 is None or e2 is None else e1 - e2
    for k in ["mean_a", "std_a", "r2", "eta"]:
        row[f"affine.{k}"] = (r.get("affine_fit") or {}).get(k)
    curve = {round(p["r"], 2): p for p in (r.get("offload_curve") or [])}
    for rr in [0.1, 0.2, 0.3]:
        row[f"offload_acc@{rr}"] = (curve.get(rr) or {}).get("acc_system")
        row[f"offload_ratio@{rr}"] = (curve.get(rr) or {}).get("ratio")
    return row


def load_results():
    rows = []
    for p in sorted(RUNS.glob("*/results.json")):
        rows.append(json.loads(p.read_text(encoding="utf-8")))
    return rows


def cmd_summarize(args):
    rows = [flat_row(r) for r in load_results()]
    if not rows:
        log("results.json이 없습니다. analyze를 먼저 실행하세요.")
        return 0
    keys = list(rows[0].keys())
    with (RUNS / "runs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    groups = {}
    for r in rows:
        if r["run_id"] == "teacher":
            k = ("Teacher", None, None, "fp32", "fp")
        else:
            k = (r["method"], r["base_temp"], r["ce_weight"], r["quant"], r["bits"])
        groups.setdefault(k, []).append(r)
    num = [k for k in keys if k not in ("run_id", "method", "base_temp", "ce_weight", "quant", "bits", "seed")]
    out = []
    for k, rs in sorted(groups.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        o = dict(zip(["method", "base_temp", "ce_weight", "quant", "bits"], k))
        o["n_seeds"] = len(rs)
        o["seeds"] = " ".join(str(r["seed"]) for r in rs)
        for c in num:
            v = [r[c] for r in rs if isinstance(r[c], (int, float)) and r[c] is not None and np.isfinite(r[c])]
            o[c + ".mean"] = float(np.mean(v)) if v else None
            o[c + ".std"] = float(np.std(v, ddof=1)) if len(v) > 1 else None
        out.append(o)
    with (RUNS / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    log(f"집계 완료: {RUNS / 'summary.csv'} ({len(out)}개 그룹), {RUNS / 'runs.csv'} ({len(rows)}개 실행)")
    return 0


# ----------------------------------------------------------------------------
# 명령: report (가설 판정 요약, 지침서 1절 기준)
# ----------------------------------------------------------------------------
def _by_seed(rows, method, T, ce, quant, bits, key):
    out = {}
    for r in rows:
        if r["method"] == method and r["quant"] == quant and r["bits"] == bits and r["seed"] is not None \
                and int(r["base_temp"] or 0) == int(T) and abs(float(r["ce_weight"]) - ce) < 1e-9:
            v = r.get(key)
            if v is not None:
                out[r["seed"]] = v
    return out


def judge(a, b):
    """a - b의 seed별 차이로 판정. 반환: (평균 차, seed 표준편차, 판정 문자열)"""
    common = sorted(set(a) & set(b))
    if not common:
        return None, None, "자료 없음"
    d = np.array([a[s] - b[s] for s in common])
    m = float(d.mean())
    if len(d) < 3:
        return m, None, f"예비 (seed {len(d)}개)"
    sd = float(d.std(ddof=1))
    same = np.all(d > 0) or np.all(d < 0)
    return m, sd, ("지지" if same and abs(m) > sd else "차이가 뚜렷하지 않음")


def fmt(v, nd=2):
    return "-" if v is None else f"{v:.{nd}f}"


def cmd_report(args):
    rows = [flat_row(r) for r in load_results()]
    if not rows:
        print("결과가 없습니다.")
        return 0

    def ms(m, T, ce, q, b, key):
        v = list(_by_seed(rows, m, T, ce, q, b, key).values())
        if not v:
            return "-"
        return f"{np.mean(v):.2f}" + (f"±{np.std(v, ddof=1):.2f}" if len(v) > 1 else "") + f" (n={len(v)})"

    print("=== 32비트 (표 4) : top-1(10,000장) / ECE / 평균확신도 / G / AUROC / 로짓 표준편차")
    t = [r for r in rows if r["run_id"] == "teacher"]
    if t:
        t = t[0]
        print(f"  Teacher   {fmt(t['top1_last'])} / {fmt(t['msp.ece'])} / {fmt(t['msp.mean_conf'])} / {fmt(t['msp.gap'])} / "
              f"{fmt(t['msp.auroc'])} / {fmt(t['logit_std'], 3)}")
    for m in ["M0", "M1", "M1p", "M2"]:
        _, T, ce = default_variant(m)
        print(f"  {m:4s} {METHOD[m]['name']:12s} " + " / ".join(
            ms(m, T, ce, "fp32", "fp", k) for k in ["top1_last", "msp.ece", "msp.mean_conf", "msp.gap", "msp.auroc", "logit_std"]))
    print("\nH1 (G: M2 vs M1, M1p)")
    for o in ["M1", "M1p"]:
        _, To, co = default_variant(o)
        mm, sd, j = judge(_by_seed(rows, "M2", 2, 0.1, "fp32", "fp", "msp.gap"), _by_seed(rows, o, To, co, "fp32", "fp", "msp.gap"))
        print(f"  G(M2) - G({o}) = {fmt(mm)} (seed sd {fmt(sd)}) -> {j}")
    print("\n=== H2: α 조절 (M2, FP32): 로짓 표준편차 / 평균확신도 / top-1 / ECE")
    for ce in [0.1, 0.5, 1.0]:
        print(f"  α={ce}: " + " / ".join(ms("M2", 2, ce, "fp32", "fp", k) for k in ["logit_std", "msp.mean_conf", "top1_last", "msp.ece"]))
    for a, b in [(0.5, 0.1), (1.0, 0.5)]:
        for k in ["logit_std", "msp.mean_conf"]:
            mm, sd, j = judge(_by_seed(rows, "M2", 2, a, "fp32", "fp", k), _by_seed(rows, "M2", 2, b, "fp32", "fp", k))
            print(f"  {k}: α{a} - α{b} = {fmt(mm, 3)} -> {j}")
    print("\n=== 표 5: 온도 조절 (M2, FP32): top-1 / 평균확신도 / ECE")
    for T in [1, 2, 3, 4]:
        print(f"  τ={T}: " + " / ".join(ms("M2", T, 0.1, "fp32", "fp", k) for k in ["top1_last", "msp.mean_conf", "msp.ece"]))
    print("\n=== 표 6: 양자화 top-1 / ECE / AUROC / G변화(양자화 G - FP32 G)")
    for m in ["M0", "M1", "M1p", "M2"]:
        _, T, ce = default_variant(m)
        g0 = _by_seed(rows, m, T, ce, "fp32", "fp", "msp.gap")
        for q in ["ptq", "qat"]:
            for b in BITS:
                gq = _by_seed(rows, m, T, ce, q, b, "msp.gap")
                dg, sd, _ = judge(gq, g0)
                print(f"  {m:4s} {q} {b}: " + " / ".join(ms(m, T, ce, q, b, k) for k in ["top1_last", "msp.ece", "msp.auroc"])
                      + f" / ΔG {fmt(dg)}")
    print("\nH3 (|ΔG|가 비트가 낮을수록 큰가: w4a4 vs w8a8)")
    for m in ["M0", "M1", "M1p", "M2"]:
        _, T, ce = default_variant(m)
        g0 = _by_seed(rows, m, T, ce, "fp32", "fp", "msp.gap")
        for q in ["ptq", "qat"]:
            a = {s: abs(v - g0[s]) for s, v in _by_seed(rows, m, T, ce, q, "w4a4", "msp.gap").items() if s in g0}
            b = {s: abs(v - g0[s]) for s, v in _by_seed(rows, m, T, ce, q, "w8a8", "msp.gap").items() if s in g0}
            mm, sd, j = judge(a, b)
            print(f"  {m:4s} {q}: |ΔG|(w4a4) - |ΔG|(w8a8) = {fmt(mm)} -> {j}")
    print("\n=== QAT-CE (M2): top-1 / AUROC")
    for b in BITS:
        print(f"  {b}: " + " / ".join(ms("M2", 2, 0.1, "qatce", b, k) for k in ["top1_last", "msp.auroc"]))
    print("\n=== 표 7: 일차식 분해 (QAT): mean a / std a / R2 / eta")
    for m in ["M1", "M2"]:
        _, T, ce = default_variant(m)
        for b in BITS:
            print(f"  {m} {b}: " + " / ".join(ms(m, T, ce, "qat", b, "affine." + k) for k in ["mean_a", "std_a", "r2", "eta"]))
    print("\n=== 표 8: 판독별 ECE (MSP / MSP+TS / Std.) 와 AUROC(pNorm), 이득 = ECE(TS) - ECE(Std.)")
    adv = {}
    for m in ["M1", "M1p", "M2"]:
        _, T, ce = default_variant(m)
        for q, b in [("fp32", "fp"), ("qat", "w4a8"), ("qat", "w4a4")]:
            print(f"  {m:4s} {b:4s}: " + " / ".join(ms(m, T, ce, q, b, k) for k in ["msp.ece", "msp_ts.ece", "std.ece", "mlpn.auroc"])
                  + f" | 이득 {ms(m, T, ce, q, b, 'advantage')}")
            adv[(m, b)] = _by_seed(rows, m, T, ce, q, b, "advantage")
    print("\nH4 (Std. ECE가 TS와 다른가) / H5 (이득: M2 > M1, M1p)")
    for b in ["fp", "w4a8", "w4a4"]:
        a2 = adv.get(("M2", b), {})
        mm, sd, j = judge(a2, {s: 0.0 for s in a2})
        print(f"  H4 {b}: M2 이득 {fmt(mm)} -> {j}")
        for o in ["M1", "M1p"]:
            mm, sd, j = judge(a2, adv.get((o, b), {}))
            print(f"  H5 {b}: 이득(M2) - 이득({o}) = {fmt(mm)} -> {j}")
    print("\n=== 표 9: 전송 비율별 시스템 정확도 (MSP, 서버=교사), r = 0.1 / 0.2 / 0.3")
    for m in ["M0", "M1", "M1p", "M2"]:
        _, T, ce = default_variant(m)
        for q, b in [("fp32", "fp"), ("qat", "w4a8"), ("qat", "w4a4")]:
            print(f"  {m:4s} {b:4s}: " + " / ".join(ms(m, T, ce, q, b, f"offload_acc@{r}") for r in [0.1, 0.2, 0.3]))
    print("\n주의: '지지'는 seed 3개 모두 같은 방향이고 평균 차이가 seed 표준편차보다 큰 경우입니다. "
          "seed가 3개 미만이면 '예비'로 표시합니다.")
    return 0


# ----------------------------------------------------------------------------
# 대기열 (노트북이 백그라운드로 실행)
# ----------------------------------------------------------------------------
def train_jobs(variants_seeds):
    jobs = []
    for (m, T, ce), s in variants_seeds:
        if (m, s) in EXISTING and is_default(m, T, ce):
            continue
        jobs.append((f"train_{train_name(m, T, ce, s)}",
                     ["train", "--method", m, "--T", str(T), "--ce", str(ce), "--seed", str(s)]))
    return jobs


def qat_jobs(items):
    return [(f"qat{'ce' if ce else ''}_{m}_{b}_s{s}",
             ["qat", "--method", m, "--bits", b, "--seed", str(s)] + (["--ce-only"] if ce else []))
            for m, b, s, ce in items]


def stage_plan(stage):
    """지침서 11절 우선순위. A: 필수, B: A의 seed 43, 44, C: 나머지."""
    A_var = [default_variant("M1"), ("M2", 2, 0.5), ("M2", 2, 1.0)]
    if stage == "A":
        tr = train_jobs([(v, 42) for v in A_var])
        qa = qat_jobs([("M1", "w4a8", 42, False), ("M2", "w4a8", 42, False)])
    elif stage == "B":
        tr = train_jobs([(v, s) for s in [43, 44] for v in A_var])
        qa = qat_jobs([(m, "w4a8", s, False) for s in [43, 44] for m in ["M1", "M2"]])
    elif stage == "C":
        tr = train_jobs([(default_variant("M0"), s) for s in SEEDS]
                        + [(("M2", T, 0.1), s) for T in [1, 3, 4] for s in SEEDS])
        items = [(m, b, s, False) for s in SEEDS for b in BITS for m in ["M1", "M2", "M1p", "M0"]]
        items += [("M2", b, s, True) for s in SEEDS for b in BITS]
        qa = qat_jobs(items)
    elif stage == "all":
        plans = [stage_plan(x) for x in ["A", "B", "C"]]
        return [ph for p in plans for ph in p]
    else:
        raise SystemExit(f"알 수 없는 단계: {stage}")
    plan = [
        ("train", tr, True),
        ("eval", [("stats", ["stats"]), ("eval_fp32", ["eval-fp32"])], False),
        ("ptq", [("ptq", ["ptq"])], False),
        ("qat", qa, True),
        ("analyze", [("analyze", ["analyze"]), ("summarize", ["summarize"])], False),
    ]
    # 작업 이름 앞에 단계를 붙인다 (all에서 이름이 겹치지 않게)
    return [(f"{stage}_{ph}", [(f"{stage}_{n}", a) for n, a in jobs], par) for ph, jobs, par in plan]


def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


# --- GPU 고르기: 다른 사람 프로세스가 없는 GPU만 쓴다 -------------------------------
def gpu_table():
    """GPU별 상태: index, name, 사용 메모리(MiB), 사용률(%), 다른 사용자 프로세스 목록."""
    import getpass
    me = getpass.getuser()
    q = lambda a: subprocess.run(a, capture_output=True, text=True).stdout  # noqa: E731
    gpus = []
    for line in q(["nvidia-smi", "--query-gpu=index,uuid,name,memory.used,utilization.gpu",
                   "--format=csv,noheader,nounits"]).strip().splitlines():
        idx, uuid, name, mem, util = [x.strip() for x in line.split(",")]
        gpus.append({"index": int(idx), "uuid": uuid, "name": name, "mem": int(float(mem)),
                     "util": int(float(util)) if util.replace(".", "").isdigit() else -1, "others": [], "mine": 0})
    by_uuid = {g["uuid"]: g for g in gpus}
    for line in q(["nvidia-smi", "--query-compute-apps=gpu_uuid,pid", "--format=csv,noheader"]).strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) < 2 or parts[0] not in by_uuid:
            continue
        user = q(["ps", "-o", "user=", "-p", parts[1]]).strip() or "?"
        if user == me:
            by_uuid[parts[0]]["mine"] += 1
        else:
            by_uuid[parts[0]]["others"].append(user)
    return gpus


def pick_gpu(candidates, wait=True, stop=None, poll=60):
    """후보 중 다른 사용자 프로세스가 없는 GPU를 고른다 (메모리를 가장 적게 쓰는 것).
    wait=True면 빌 때까지 기다린다. wait=False면 비어 있는 것이 없을 때 None."""
    first = True
    while True:
        try:
            table = [g for g in gpu_table() if g["index"] in candidates]
        except Exception as e:  # noqa
            log(f"nvidia-smi 확인 실패: {e}")
            table = []
        free = [g for g in table if not g["others"]]
        if free:
            g = min(free, key=lambda x: (x["mine"], x["mem"]))
            return g["index"]
        if not wait:
            return None
        if first:
            log("빈 GPU가 없어 기다립니다: " + ", ".join(
                f"GPU {g['index']}({'/'.join(sorted(set(g['others'])))})" for g in table))
            first = False
        for _ in range(poll):
            if stop is not None and stop["flag"]:
                return None
            time.sleep(1)


def parse_gpus(s):
    return [int(x) for x in str(s).split(",") if x.strip() != ""]


def cmd_gpu(args):
    """GPU 상태를 보여 주고, --pick이면 고른 GPU 번호를 마지막 줄에 출력한다."""
    for g in gpu_table():
        who = ", ".join(f"{u}×{n}" for u, n in sorted({u: g["others"].count(u) for u in g["others"]}.items()))
        print(f"GPU {g['index']} {g['name']}: 메모리 {g['mem']} MiB, 사용률 {g['util']}%, "
              f"다른 사용자: {who or '없음'}, 내 프로세스: {g['mine']}")
    if args.pick:
        idx = pick_gpu(parse_gpus(args.gpus), wait=args.wait)
        print("PICK", -1 if idx is None else idx)
    return 0


def cmd_queue(args):
    LOGS.mkdir(parents=True, exist_ok=True)
    lock = LOGS / "queue.lock"
    if lock.exists():
        try:
            other = int(lock.read_text().split()[0])
        except Exception:  # noqa
            other = -1
        if other > 0 and pid_alive(other):
            log(f"다른 대기열이 실행 중입니다 (pid {other}). 먼저 멈추거나 끝날 때까지 기다리세요.")
            return 1
    lock.write_text(f"{os.getpid()} {args.stage}\n")
    status_path = LOGS / "queue_status.json"
    plan = stage_plan(args.stage)
    fixed_gpu = None if str(args.gpu) == "auto" else int(args.gpu)
    cands = parse_gpus(args.gpus)
    status = {"stage": args.stage, "pid": os.getpid(), "started": time.ctime(), "state": "running",
              "gpu": "auto " + args.gpus if fixed_gpu is None else str(fixed_gpu),
              "parallel": args.parallel, "jobs": []}
    for ph, jobs, _ in plan:
        for name, argv in jobs:
            status["jobs"].append({"phase": ph, "name": name, "state": "대기", "rc": None, "start": None, "end": None})
    write_json(status_path, status)
    stop = {"flag": False}

    def on_term(signum, frame):
        stop["flag"] = True

    signal.signal(signal.SIGTERM, on_term)
    procs = {}
    try:
        for ph, jobs, par in plan:
            pending = list(jobs)
            running = {}
            maxp = args.parallel if par else 1
            while (pending or running) and not stop["flag"]:
                while pending and len(running) < maxp and not stop["flag"]:
                    name, argv = pending[0]
                    needs_gpu = argv[0] in ("train", "eval-fp32", "ptq", "qat", "stats")
                    gpu = ""
                    if needs_gpu:
                        if fixed_gpu is not None:
                            gpu = str(fixed_gpu)
                        else:
                            _set_job(status, name, state="GPU 대기")
                            write_json(status_path, status)
                            idx = pick_gpu(cands, wait=True, stop=stop)
                            if idx is None:
                                break
                            gpu = str(idx)
                    pending.pop(0)
                    lf = open(LOGS / f"{name}.log", "a", encoding="utf-8")
                    lf.write(f"\n===== {time.ctime()} GPU {gpu or '-'} {' '.join(argv)}\n")
                    lf.flush()
                    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
                    if gpu:
                        env["CUDA_VISIBLE_DEVICES"] = gpu
                    p = subprocess.Popen([sys.executable, "-u", str(THIS)] + argv, cwd=BASE, stdout=lf,
                                         stderr=subprocess.STDOUT, env=env)
                    running[name] = (p, lf)
                    procs[name] = p
                    _set_job(status, name, state="실행 중", start=time.strftime("%H:%M:%S"), gpu=gpu or None)
                    write_json(status_path, status)
                    log(f"시작: {name} (GPU {gpu or '-'})")
                    if needs_gpu and fixed_gpu is None:
                        time.sleep(20)   # 방금 시작한 작업이 GPU에 올라간 뒤 다음 GPU를 고른다
                for name in list(running):
                    p, lf = running[name]
                    if p.poll() is not None:
                        lf.close()
                        del running[name]
                        rc = p.returncode
                        _set_job(status, name, state="완료" if rc == 0 else "실패", rc=rc, end=time.strftime("%H:%M:%S"))
                        write_json(status_path, status)
                        log(f"종료: {name} rc={rc}")
                        if rc != 0 and name.endswith("_ptq"):
                            log(f"PTQ 실패 또는 자가 점검 실패로 대기열을 멈춥니다. kci_exp/logs/{name}.log를 확인하세요.")
                            stop["flag"] = True
                time.sleep(3)
            if stop["flag"]:
                for name, (p, lf) in running.items():
                    p.terminate()
                    _set_job(status, name, state="중단")
                break
    finally:
        status["state"] = "중단" if stop["flag"] else "끝"
        status["ended"] = time.ctime()
        write_json(status_path, status)
        try:
            lock.unlink()
        except FileNotFoundError:
            pass
    log(f"대기열 {args.stage}: {status['state']}")
    return 0


def _set_job(status, name, **kw):
    for j in status["jobs"]:
        if j["name"] == name:
            j.update(kw)


# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="KCI paper experiments (8조)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("check")
    p = sp.add_parser("train")
    p.add_argument("--method", required=True, choices=list(METHOD))
    p.add_argument("--T", type=float, default=None)
    p.add_argument("--ce", type=float, default=None)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--epochs", type=int, default=None, help="시험 실행용 (지정하면 --name 필요)")
    p.add_argument("--name", default=None, help="시험 실행 폴더 이름 (kci_exp/smoke/<이름>)")
    p.add_argument("--workers", type=int, default=4)
    p = sp.add_parser("eval-fp32")
    p.add_argument("--force", action="store_true")
    p = sp.add_parser("ptq")
    p.add_argument("--force", action="store_true")
    p = sp.add_parser("qat")
    p.add_argument("--method", required=True, choices=list(METHOD))
    p.add_argument("--bits", required=True, choices=BITS)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--ce-only", action="store_true")
    p.add_argument("--workers", type=int, default=4)
    p = sp.add_parser("analyze")
    p.add_argument("--force", action="store_true")
    sp.add_parser("summarize")
    sp.add_parser("report")
    sp.add_parser("stats")
    p = sp.add_parser("queue")
    p.add_argument("--stage", required=True, choices=["A", "B", "C", "all"])
    p.add_argument("--parallel", type=int, default=1)
    p.add_argument("--gpu", default="auto", help="auto(다른 사용자가 없는 GPU 자동 선택) 또는 번호")
    p.add_argument("--gpus", default="0,1,2", help="auto일 때 후보 GPU 번호")
    p = sp.add_parser("gpu")
    p.add_argument("--pick", action="store_true")
    p.add_argument("--gpus", default="0,1,2")
    p.add_argument("--wait", action="store_true")
    args = ap.parse_args()
    if args.cmd == "train" and args.T is not None:
        args.T = int(args.T) if float(args.T).is_integer() else args.T
    fn = {"check": cmd_check, "train": cmd_train, "eval-fp32": cmd_eval_fp32, "ptq": cmd_ptq, "qat": cmd_qat,
          "analyze": cmd_analyze, "summarize": cmd_summarize, "report": cmd_report, "queue": cmd_queue,
          "stats": cmd_stats, "gpu": cmd_gpu}[args.cmd]
    sys.exit(fn(args) or 0)


if __name__ == "__main__":
    main()
