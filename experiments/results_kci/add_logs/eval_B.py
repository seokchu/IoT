# 자동 생성: 추가실험_KCI.ipynb의 1~4, 6(준비), 8, 9번 셀 (B 평가)
import matplotlib
matplotlib.use("Agg")
import time
import sys, os, io, re, json, time, copy, signal, warnings, subprocess, platform
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from IPython.display import display

warnings.filterwarnings("ignore", message="torch.ao.quantization is deprecated")
warnings.filterwarnings("ignore", message="Please use quant_min and quant_max")

BASE_DIR = Path.cwd().resolve()                 # /home/user/Documents/이서영
REPO_DIR = BASE_DIR / "logit-standardization-KD"
RESULT_DIR = BASE_DIR / "results"               # 기존 결과 (읽기 전용)
EXT_DIR = BASE_DIR / "results_kci"              # 최소판 결과 + 추가 실험 결과
RUN_DIR = EXT_DIR / "runs"
TRAIN_DIR = EXT_DIR / "train"                   # B, C 학습 체크포인트 (LOG.PREFIX)
LOG_DIR = EXT_DIR / "add_logs"
for d in (RUN_DIR, TRAIN_DIR, LOG_DIR):
    d.mkdir(parents=True, exist_ok=True)
assert REPO_DIR.is_dir(), f"구현체 폴더가 없습니다: {REPO_DIR}"
assert (RUN_DIR / "teacher" / "results.json").exists(), "최소판 결과(results_kci/runs)가 먼저 있어야 합니다"
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

GPU = 0            # ← 다른 사람이 쓰지 않는 GPU 번호로 바꾼다 (아래 표에서 user가 아닌 사람의 프로세스가 없는 번호)
NUM_WORKERS = 4
SEEDS = [42, 43, 44]


def gpu_report():
    q = lambda a: subprocess.run(a, capture_output=True, text=True).stdout
    print(q(["nvidia-smi", "--query-gpu=index,name,memory.used,utilization.gpu", "--format=csv,noheader"]))
    idx = {l.split(",")[1].strip(): l.split(",")[0].strip()
           for l in q(["nvidia-smi", "--query-gpu=index,uuid", "--format=csv,noheader"]).strip().splitlines()}
    for l in q(["nvidia-smi", "--query-compute-apps=gpu_uuid,pid,used_memory", "--format=csv,noheader"]).strip().splitlines():
        u, pid, mem = [x.strip() for x in l.split(",")]
        print(f"  GPU {idx.get(u, '?')}: pid {pid:>8} {mem:>9} | {q(['ps', '-o', 'user=,etime=', '-p', pid]).strip()}")


gpu_report()
DEVICE = torch.device(f"cuda:{GPU}" if torch.cuda.is_available() else "cpu")
print("\n사용할 GPU:", GPU, torch.cuda.get_device_name(GPU) if torch.cuda.is_available() else "(CUDA 없음, CPU)")
print("PyTorch:", torch.__version__)

import torchvision.transforms as T
from torchvision.datasets import CIFAR100
from torch.utils.data import DataLoader, Subset

DATA_DIR = REPO_DIR / "data"
MEAN, STD = (0.5071, 0.4867, 0.4408), (0.2675, 0.2565, 0.2761)
test_tf = T.Compose([T.ToTensor(), T.Normalize(MEAN, STD)])
test_set = CIFAR100(DATA_DIR, train=False, download=False, transform=test_tf)
train_set = CIFAR100(DATA_DIR, train=True, download=False, transform=test_tf)

N_CALIB = 1024
calib_idx = torch.randperm(len(train_set), generator=torch.Generator().manual_seed(0))[:N_CALIB].tolist()


def load_all(ds):
    loader = DataLoader(ds, batch_size=1000, shuffle=False, num_workers=NUM_WORKERS)
    xs, ys = zip(*loader)
    return torch.cat(xs), torch.cat(ys)


X_test, y_test = load_all(test_set)
X_calib, _ = load_all(Subset(train_set, calib_idx))
y_np = y_test.numpy().astype(np.int64)
perm_np = torch.randperm(len(y_np), generator=torch.Generator().manual_seed(0)).numpy()   # 최소판 13번 셀과 같은 분할
cal_i, ev_i = perm_np[: len(perm_np) // 2], perm_np[len(perm_np) // 2:]
print("테스트셋:", tuple(X_test.shape), "| Calibration:", tuple(X_calib.shape), "| 보정용/평가용:", len(cal_i), len(ev_i))

from mdistiller.models import cifar_model_dict
from torch.ao.quantization import get_default_qconfig_mapping
from torch.ao.quantization.quantize_fx import prepare_fx, convert_fx

torch.backends.quantized.engine = "x86"


class LogitOnly(nn.Module):
    """공식 모델의 (logit, feature) 출력 중 logit만 반환"""
    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x):
        return self.net(x)[0]


def load_net(arch, path):
    net = cifar_model_dict[arch][0](num_classes=100)
    net.load_state_dict(torch.load(path, map_location="cpu", weights_only=False)["model"])
    return LogitOnly(net).eval()


def teacher_ckpt(arch):
    return Path(cifar_model_dict[arch][1]).resolve()


@torch.no_grad()
def predict(model, device, X=None, batch_size=500):
    X = X_test if X is None else X
    model = model.to(device).eval()
    return torch.cat([model(X[i:i + batch_size].to(device)).float().cpu() for i in range(0, len(X), batch_size)])


BITS = [8, 6, 4, 3]


def fake_quant_weights(model, bits):
    m = copy.deepcopy(model)
    qmax = 2 ** (bits - 1) - 1
    with torch.no_grad():
        for mod in m.modules():
            if isinstance(mod, (nn.Conv2d, nn.Linear)):
                w = mod.weight
                dims = tuple(range(1, w.dim()))
                scale = w.abs().amax(dim=dims, keepdim=True).clamp(min=1e-12) / qmax
                w.copy_((w / scale).round().clamp(-qmax, qmax) * scale)
    return m


def int8_static(model_fp32, keep_fp32=None):
    """FX 정적 INT8 (x86). keep_fp32에 모듈 이름을 주면 그 층만 FP32로 둔다 (08-1번)."""
    m = copy.deepcopy(model_fp32).cpu().eval()
    qmap = get_default_qconfig_mapping("x86")
    if keep_fp32:
        qmap = qmap.set_module_name(keep_fp32, None)
    prepared = prepare_fx(m, qmap, (X_calib[:1],))
    with torch.no_grad():
        for i in range(0, len(X_calib), 64):
            prepared(X_calib[i:i + 64])
    return convert_fx(prepared)


def int8_out_scale(qmodel):
    """INT8 모델의 마지막 양자화 Linear 층의 출력 양자화 간격(scale)"""
    lins = [m for _, m in qmodel.named_modules()
            if "quantized" in type(m).__module__ and type(m).__name__ in ("Linear", "LinearReLU") and hasattr(m, "scale")]
    return float(lins[-1].scale) if lins else None


def model_size_mb(model):
    buf = io.BytesIO()
    torch.save(model.state_dict(), buf)
    return len(buf.getvalue()) / 1e6


@torch.inference_mode()
def cpu_latency_ms(model, threads, warmup=50, iters=300):
    prev = torch.get_num_threads()
    torch.set_num_threads(threads)
    model = model.cpu().eval()
    x = torch.randn(1, 3, 32, 32)
    for _ in range(warmup):
        model(x)
    times = []
    for _ in range(iters):
        t0 = time.perf_counter()
        model(x)
        times.append(time.perf_counter() - t0)
    torch.set_num_threads(prev)
    return float(np.median(times)) * 1000


def count_params_macs(model):
    macs = 0
    def hook(mod, inp, out):
        nonlocal macs
        if isinstance(mod, nn.Conv2d):
            macs += out.numel() // out.shape[0] * (mod.in_channels // mod.groups) * mod.kernel_size[0] * mod.kernel_size[1]
        elif isinstance(mod, nn.Linear):
            macs += mod.in_features * mod.out_features
    model = copy.deepcopy(model).cpu().eval()
    hooks = [m.register_forward_hook(hook) for m in model.modules() if isinstance(m, (nn.Conv2d, nn.Linear))]
    with torch.no_grad():
        model(torch.randn(1, 3, 32, 32))
    for h in hooks:
        h.remove()
    return sum(p.numel() for p in model.parameters()), macs


def worklog_last_acc(run_dir, epoch=240):
    t = (Path(run_dir) / "worklog.txt").read_text(encoding="utf-8")
    m = re.search(rf"epoch: {epoch}\s*\n(?:.*\n)*?test_acc: ([\d.]+)", t)
    return float(m.group(1)) if m else None


def run_complete(run_dir):
    w = Path(run_dir) / "worklog.txt"
    return (Path(run_dir) / "student_latest").is_file() and w.is_file() and "best_acc" in w.read_text(encoding="utf-8")


print("준비 완료")

from sklearn.metrics import roc_auc_score

TEMPS = np.logspace(-3, 1, 801)      # 최소판과 같은 T, τ 탐색 격자 (0.001~10)
R_STARS = [0.1, 0.2, 0.3]
PAIR1, PAIR2 = "resnet32x4-resnet8x4", "vgg13-mv2"


def _logsm(z):
    z = z - z.max(1, keepdims=True)
    return z - np.log(np.exp(z).sum(1, keepdims=True))


def _std(z):
    return (z - z.mean(1, keepdims=True)) / (z.std(1, ddof=1, keepdims=True) + 1e-7)


def _fit(z, y):
    nll = [-_logsm(z / t)[np.arange(len(y)), y].mean() for t in TEMPS]
    k = int(np.argmin(nll))
    return float(TEMPS[k]), k in (0, len(TEMPS) - 1)


def _ece(conf, correct, n_bins=15):
    edges = np.linspace(0, 1, n_bins + 1)
    e = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            e += m.mean() * abs(conf[m].mean() - correct[m].mean())
    return 100 * e


def _prob(z, readout, prm):
    if readout == "msp":
        return np.exp(_logsm(z))
    if readout == "msp_ts":
        return np.exp(_logsm(z / prm))
    return np.exp(_logsm(_std(z) / prm))


def _auroc(correct, score):
    return 100 * float(roc_auc_score(correct, score)) if 0 < correct.mean() < 1 else None


def _metrics(p, y):
    conf, pred = p.max(1), p.argmax(1)
    correct = (pred == y).astype(float)
    acc = 100 * correct.mean()
    return {"ece": _ece(conf, correct), "nll": float(-np.log(np.maximum(p[np.arange(len(y)), y], 1e-300)).mean()),
            "mean_conf": 100 * float(conf.mean()), "gap": 100 * float(conf.mean()) - acc, "auroc": _auroc(correct, conf)}


def readouts_of(z):
    zc, ze, yc, ye = z[cal_i], z[ev_i], y_np[cal_i], y_np[ev_i]
    T_, eT = _fit(zc, yc)
    tau, et = _fit(_std(zc), yc)
    notes = ([f"T={T_:g} 탐색 범위 끝"] if eT else []) + ([f"tau={tau:g} 탐색 범위 끝"] if et else [])
    R = {"msp": {"param": None, **_metrics(_prob(ze, "msp", None), ye)},
         "msp_ts": {"param": {"T": T_}, **_metrics(_prob(ze, "msp_ts", T_), ye)},
         "std": {"param": {"tau": tau}, **_metrics(_prob(ze, "std", tau), ye)},
         "std_tau2": {"ece": _metrics(_prob(ze, "std", 2.0), ye)["ece"]}}
    return R, {"msp": None, "msp_ts": T_, "std": tau}, notes


def offload_of(z, prm, fp_prm, fp_thr, t_correct):
    """임계값 재설정(자기 보정용 절반)과 재사용(같은 방법·seed FP32 모델의 T, τ, t)"""
    zc, ze = z[cal_i], z[ev_i]
    s_correct = (ze.argmax(1) == y_np[ev_i]).astype(float)
    out, thr = {}, {}
    for ro in ["msp", "msp_ts", "std"]:
        out[ro], thr[ro] = {}, {}
        c_cal = _prob(zc, ro, prm[ro]).max(1)
        c_ev = _prob(ze, ro, prm[ro]).max(1)
        c_ev_fp = _prob(ze, ro, fp_prm[ro]).max(1)
        for r in R_STARS:
            t = float(np.quantile(c_cal, r))
            thr[ro][r] = t
            off = c_ev < t
            off2 = c_ev_fp < (fp_thr[ro][r] if fp_thr is not None else t)
            out[ro][str(r)] = {
                "recal_ratio": 100 * off.mean(), "recal_acc": 100 * np.where(off, t_correct, s_correct).mean(),
                "reuse_ratio": 100 * off2.mean(), "reuse_dev": 100 * off2.mean() - 100 * r,
                "reuse_acc": 100 * np.where(off2, t_correct, s_correct).mean()}
    return out, thr


def scale_of(z, R):
    """A1: 샘플별 로짓 크기 s_i의 변동과 정답 구분력"""
    ze = z[ev_i]
    s = ze.std(1, ddof=1)
    correct = (ze.argmax(1) == y_np[ev_i]).astype(float)
    return {"cv": float(s.std(ddof=1) / s.mean()), "auroc": _auroc(correct, s), "mean_s": float(s.mean()),
            "ts_resid_ece": R["msp_ts"]["ece"]}


def affine_of(zf, zq):
    """A2: 평가용 샘플마다 z_q ≈ a z + b 최소제곱 (v2 지침서 6.3절)"""
    z, q = zf[ev_i], zq[ev_i]
    zm, qm = z.mean(1, keepdims=True), q.mean(1, keepdims=True)
    a = ((z - zm) * (q - qm)).sum(1) / np.maximum(((z - zm) ** 2).sum(1), 1e-30)
    b = qm[:, 0] - a * zm[:, 0]
    sres = ((q - a[:, None] * z - b[:, None]) ** 2).sum()
    return {"mean_a": float(a.mean()), "std_a": float(a.std()),
            "r2": float(1 - sres / max(((q - qm) ** 2).sum(), 1e-30)),
            "eta": float(100 * (1 - sres / max(((q - z) ** 2).sum(), 1e-30)))}


def _clean(x):
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, np.integer):
        return int(x)
    return x


def save_run(rid, z, info):
    d = RUN_DIR / rid
    d.mkdir(parents=True, exist_ok=True)
    if z is not None:
        np.savez(d / "logits_test.npz", logits=np.asarray(z, dtype=np.float32), labels=y_np)
    (d / "results.json").write_text(json.dumps(_clean(info), ensure_ascii=False, indent=1), encoding="utf-8")


def load_run(rid):
    d = RUN_DIR / rid
    return (json.loads((d / "results.json").read_text(encoding="utf-8")),
            np.load(d / "logits_test.npz")["logits"].astype(np.float64))


def top5_of(z):
    return 100 * float((np.argsort(-z, 1)[:, :5] == y_np[:, None]).any(1).mean())


def teacher_correct(rid):
    _, zt = load_run(rid)
    return (zt.argmax(1) == y_np)[ev_i].astype(float)


# ----- 집계와 판정 -----
def flat(info):
    r = {"run_id": info["run_id"], "pair": info.get("pair", PAIR1), "method": info.get("method"),
         "ce_weight": info.get("ce_weight"), "base_temp": info.get("base_temp"), "quant": info.get("quant"),
         "bits": info.get("bits"), "seed": info.get("seed"), "top1": info.get("top1"), "top5": info.get("top5"),
         "logit_std": info.get("logit_std"), "out_step_ratio": info.get("out_step_ratio")}
    R = info.get("readouts", {})
    for ro in ["msp", "msp_ts", "std"]:
        for k in ["ece", "nll", "mean_conf", "gap", "auroc"]:
            r[f"{ro}.{k}"] = (R.get(ro) or {}).get(k)
    r["std_tau2.ece"] = (R.get("std_tau2") or {}).get("ece")
    r["T"] = ((R.get("msp_ts") or {}).get("param") or {}).get("T")
    r["tau"] = ((R.get("std") or {}).get("param") or {}).get("tau")
    r["adv"] = None if r["msp_ts.ece"] is None or r["std.ece"] is None else r["msp_ts.ece"] - r["std.ece"]
    for ro in ["msp", "msp_ts", "std"]:
        for rr in R_STARS:
            o = ((info.get("offload") or {}).get(ro) or {}).get(str(rr)) or {}
            for k in ["recal_acc", "reuse_dev", "reuse_acc"]:
                r[f"{ro}.{k}@{rr}"] = o.get(k)
    for k in ["cv", "auroc", "mean_s"]:
        r[f"scale.{k}"] = (info.get("scale") or {}).get(k)
    for k in ["mean_a", "std_a", "r2", "eta"]:
        r[f"affine.{k}"] = (info.get("affine_fit") or {}).get(k)
    return r


def rebuild_summary():
    rows = [flat(json.loads(p.read_text(encoding="utf-8"))) for p in sorted(RUN_DIR.glob("*/results.json"))]
    df = pd.DataFrame(rows)
    df.to_csv(RUN_DIR / "runs.csv", index=False)
    keys = ["pair", "method", "ce_weight", "quant", "bits"]
    num = [c for c in df.columns if c not in keys + ["run_id", "seed", "base_temp"]]
    g = df.fillna({"ce_weight": -1}).groupby(keys, dropna=False)
    s = g[num].agg(["mean", "std"])
    s.columns = [f"{a}.{b}" for a, b in s.columns]
    s.insert(0, "n_seeds", g["seed"].count())
    s.reset_index().to_csv(RUN_DIR / "summary.csv", index=False)
    print(f"summary.csv 다시 만듦: {len(df)}개 실행 -> {RUN_DIR / 'summary.csv'}")
    return df


def by_seed(df, col, **kw):
    sub = df
    for k, v in kw.items():
        sub = sub[np.isclose(sub[k].astype(float), v)] if isinstance(v, float) else sub[sub[k] == v]
    return {int(s): v for s, v in zip(sub.seed, sub[col]) if v is not None and np.isfinite(v)}


def judge(a, b=None):
    """a - b (b가 없으면 a 자체)의 seed별 값으로 판정"""
    b = b if b is not None else {k: 0.0 for k in a}
    s = sorted(set(a) & set(b))
    d = np.array([a[k] - b[k] for k in s])
    if len(d) == 0:
        return "자료 없음"
    if len(d) < 3:
        return f"{d.mean():+.3f} (seed {len(d)}개, 예비)"
    ok = (np.all(d > 0) or np.all(d < 0)) and abs(d.mean()) > d.std(ddof=1)
    return f"{d.mean():+.3f} ± {d.std(ddof=1):.3f} -> {'지지' if ok else '차이가 뚜렷하지 않음'}"


PRECS = [("fp32", "fp"), ("ptq", "w8"), ("ptq", "w6"), ("ptq", "w4"), ("ptq", "w3"), ("int8", "w8a8")]
print("분석 함수 준비 완료")

KD_YAML = "configs/cifar100/kd/resnet32x4_resnet8x4.yaml"
MV2_YAML = "configs/cifar100/kd/vgg13_MobileNetV2.yaml"
STAGES = {
    "B": [dict(name=f"zscore_KD_ce{a}_s{s}", cfg=KD_YAML, stand=True, T=2, kd=9, ce=a, seed=s)
          for a in (0.5, 1.0) for s in SEEDS],
    "C": [dict(name=f"vgg13mv2_{'zscore' if st else 'baseline'}_s{s}", cfg=MV2_YAML, stand=st, T=3, kd=9, ce=0.1, seed=s)
          for s in SEEDS for st in (True, False)],
}
TRAIN_PROJECT = "cifar100_add"
assert (REPO_DIR / MV2_YAML).exists(), "vgg13_MobileNetV2.yaml이 없습니다"
assert teacher_ckpt("vgg13").exists(), f"VGG13 교사 체크포인트가 없습니다: {teacher_ckpt('vgg13')}"

RUNNER = r"""
import json, os, subprocess, sys, time
from pathlib import Path
spec = json.load(open(sys.argv[1], encoding="utf-8"))
status_path = Path(spec["status"])
st = {"pid": os.getpid(), "gpu": spec["gpu"], "started": time.ctime(), "state": "running",
      "jobs": {j["name"]: "대기" for j in spec["jobs"]}}
def save():
    status_path.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
def done(d):
    w = d / "worklog.txt"
    return (d / "student_latest").is_file() and w.is_file() and "best_acc" in w.read_text(encoding="utf-8")
save()
for j in spec["jobs"]:
    d = Path(spec["prefix"]) / spec["project"] / j["name"]
    if done(d):
        st["jobs"][j["name"]] = "완료"; save(); continue
    resume = (d / "latest").is_file()
    s = j["seed"]
    launcher = ("import random, numpy as np, torch, runpy, sys; "
                f"random.seed({s}); np.random.seed({s}); torch.manual_seed({s}); torch.cuda.manual_seed_all({s}); "
                "sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')")
    cmd = [sys.executable, "-u", "-c", launcher, "tools/train.py", "--cfg", j["cfg"]]
    if resume:
        cmd.append("--resume")
    if j["stand"]:
        cmd += ["--logit-stand", "--base-temp", str(j["T"]), "--kd-weight", str(j["kd"])]
    cmd += ["KD.TEMPERATURE", str(j["T"]), "KD.LOSS.KD_WEIGHT", str(j["kd"]), "KD.LOSS.CE_WEIGHT", str(float(j["ce"])),
            "EXPERIMENT.LOGIT_STAND", str(j["stand"]), "EXPERIMENT.NAME", j["name"], "EXPERIMENT.PROJECT", spec["project"],
            "SOLVER.EPOCHS", "240", "DATASET.NUM_WORKERS", str(spec["workers"]), "LOG.PREFIX", spec["prefix"],
            "LOG.WANDB", "False", "LOG.SAVE_CHECKPOINT_FREQ", "240"]
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": str(spec["gpu"]), "PYTHONPATH": spec["repo"],
           "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "TQDM_DISABLE": "1"}
    d.mkdir(parents=True, exist_ok=True)
    st["jobs"][j["name"]] = "실행 중 (resume)" if resume else "실행 중"; save()
    with open(d / "console.txt", "a", encoding="utf-8") as f:
        f.write(f"\n===== {time.ctime()} resume={resume} GPU {spec['gpu']}\n"); f.flush()
        rc = subprocess.call(cmd, cwd=spec["repo"], env=env, stdout=f, stderr=subprocess.STDOUT)
    st["jobs"][j["name"]] = "완료" if (rc == 0 and done(d)) else f"실패 (rc={rc})"; save()
st["state"] = "끝"; st["ended"] = time.ctime(); save()
"""
(LOG_DIR / "runner.py").write_text(RUNNER, encoding="utf-8")


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def start_stage(stage):
    st_path = LOG_DIR / f"status_{stage}.json"
    if st_path.exists():
        st = json.loads(st_path.read_text(encoding="utf-8"))
        if st.get("state") == "running" and _pid_alive(st["pid"]):
            print(f"{stage}가 이미 실행 중입니다 (pid {st['pid']}).")
            return
    spec = {"jobs": STAGES[stage], "gpu": GPU, "repo": str(REPO_DIR), "prefix": str(TRAIN_DIR),
            "project": TRAIN_PROJECT, "workers": NUM_WORKERS, "status": str(st_path)}
    sp = LOG_DIR / f"spec_{stage}.json"
    sp.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    out = open(LOG_DIR / f"runner_{stage}.log", "a", encoding="utf-8")
    p = subprocess.Popen([sys.executable, "-u", str(LOG_DIR / "runner.py"), str(sp)], cwd=BASE_DIR,
                         stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    print(f"{stage} 시작: pid {p.pid}, GPU {GPU}, 학습 {len(STAGES[stage])}회 (끝난 것은 건너뜀)")


def stop_stage(stage):
    st_path = LOG_DIR / f"status_{stage}.json"
    if not st_path.exists():
        print("실행한 적이 없습니다.")
        return
    st = json.loads(st_path.read_text(encoding="utf-8"))
    try:
        os.killpg(os.getpgid(st["pid"]), signal.SIGTERM)
        print(f"{stage} 멈춤 신호를 보냈습니다. 다시 start_stage하면 이어서 합니다.")
    except ProcessLookupError:
        print("이미 끝난 프로세스입니다.")


def train_dir(name):
    return TRAIN_DIR / TRAIN_PROJECT / name


def stage_status():
    for stage, jobs in STAGES.items():
        st_path = LOG_DIR / f"status_{stage}.json"
        st = json.loads(st_path.read_text(encoding="utf-8")) if st_path.exists() else None
        alive = st is not None and _pid_alive(st["pid"]) and st["state"] == "running"
        print(f"=== {stage}: " + ("시작 안 함" if st is None else f"{st['state']}{' (프로세스 살아 있음)' if alive else ''}, "
                                                              f"시작 {st['started']}, GPU {st['gpu']}"))
        for j in jobs:
            d = train_dir(j["name"])
            state = st["jobs"].get(j["name"], "-") if st else "-"
            ep, acc, cfgmsg = "-", "-", ""
            if (d / "worklog.txt").exists():
                t = (d / "worklog.txt").read_text(encoding="utf-8")
                e = re.findall(r"epoch: (\d+)", t)
                a = re.findall(r"test_acc: ([\d.]+)", t)
                ep, acc = (e[-1] if e else "-"), (a[-1] if a else "-")
            if (d / "console.txt").exists():
                c = (d / "console.txt").read_text(encoding="utf-8", errors="replace")
                g = lambda k: (re.findall(k + r":\s*(\S+)", c) or ["?"])[-1]
                cfgmsg = f"| CE {g('CE_WEIGHT')} KD {g('KD_WEIGHT')} T {g('TEMPERATURE')} std {g('LOGIT_STAND')}"
                if "Traceback" in c:
                    cfgmsg += " | 오류 있음: console.txt 확인"
                if abs(float(g("CE_WEIGHT")) - j["ce"]) > 1e-9 if g("CE_WEIGHT") != "?" else False:
                    cfgmsg += f"  <- 정답 손실 가중치가 {j['ce']}가 아님! 멈추고 확인"
            print(f"  {j['name']:24s} {state:14s} epoch {ep:>3}/240 test_acc {acc:>6} {cfgmsg}")


print("학습 준비 완료. 아래 셀에서 start_stage('B') / start_stage('C')")

def eval_teacher(arch, rid):
    if (RUN_DIR / rid / "results.json").exists():
        return
    t = load_net(arch, teacher_ckpt(arch))
    z = predict(t, DEVICE).numpy().astype(np.float64)
    R, _, notes = readouts_of(z)
    p, mac = count_params_macs(t)
    info = {"run_id": rid, "pair": PAIR2 if arch == "vgg13" else PAIR1, "method": "Teacher", "quant": "fp32", "bits": "fp",
            "seed": None, "checkpoint": "ckpt_epoch_240", "top1": 100 * float((z.argmax(1) == y_np).mean()),
            "top5": top5_of(z), "logit_std": float(z[ev_i].std(1, ddof=1).mean()), "readouts": R, "scale": scale_of(z, R),
            "efficiency": {"params": p, "macs": mac, "size_mb": model_size_mb(t),
                           "latency_1t_ms": cpu_latency_ms(t, 1), "latency_4t_ms": cpu_latency_ms(t, 4)},
            "notes": "; ".join(notes)}
    save_run(rid, z, info)
    print(f"교사 {arch}: top-1 {info['top1']:.2f}%" + ("  <- 70% 미만, 체크포인트를 의심하고 멈춘다" if info["top1"] < 70 else ""))


def eval_student(rid_base, pair, method, ce, T_, arch, run_dir, seed, t_rid, fc_name, extra=None):
    """rid_base 예: 'M2_t2_ce0.5' 또는 'M2_vgg13mv2_t3_ce0.1'. FP32와 모든 양자화 실행을 저장한다."""
    t_correct = teacher_correct(t_rid)
    model = load_net(arch, run_dir / "student_latest")
    zf = predict(model, DEVICE).numpy().astype(np.float64)
    top1 = 100 * float((zf.argmax(1) == y_np).mean())
    logged = worklog_last_acc(run_dir)
    flag = "OK" if logged is not None and abs(top1 - logged) <= 0.05 else "확인 필요"
    print(f"{rid_base}_s{seed}: FP32 top-1 {top1:.2f}% (로그 epoch 240 {logged}%) {flag}")
    params, macs = count_params_macs(model)
    _, fp_prm, _ = readouts_of(zf)
    _, fp_thr = offload_of(zf, fp_prm, fp_prm, None, t_correct)
    mean_s = float(zf[ev_i].std(1, ddof=1).mean())
    variants = [("fp32", "fp", zf, model)]
    for b in BITS:
        qm = fake_quant_weights(model, b)
        variants.append(("ptq", f"w{b}", predict(qm, DEVICE).numpy().astype(np.float64), None))
    int8_note = None
    try:
        q8 = int8_static(model)
        variants.append(("int8", "w8a8", predict(q8, torch.device("cpu")).numpy().astype(np.float64), q8))
    except Exception as e:
        int8_note = f"INT8 FX 변환 실패: {type(e).__name__}: {str(e)[:200]}"
        print("  " + int8_note)
    for quant, bits, z, mobj in variants:
        R, prm, notes = readouts_of(z)
        off, _ = offload_of(z, prm, fp_prm, fp_thr, t_correct)
        rid = f"{rid_base}_{quant}_{bits}_s{seed}"
        eff = {"params": params, "macs": macs, "size_mb": model_size_mb(mobj) if mobj is not None else None,
               "latency_1t_ms": None, "latency_4t_ms": None}
        if seed == 42 and mobj is not None:
            eff["latency_1t_ms"], eff["latency_4t_ms"] = cpu_latency_ms(mobj, 1), cpu_latency_ms(mobj, 4)
        if quant == "ptq":
            notes.append("가중치만 양자화, 활성값 FP32")
        if quant == "int8":
            notes.append("FX 정적 INT8, CPU")
        info = {"run_id": rid, "pair": pair, "method": method, "base_temp": T_, "ce_weight": ce, "kd_weight": 9,
                "logit_stand": method == "M2", "quant": quant, "bits": bits, "seed": seed, "checkpoint": "student_latest",
                "top1": 100 * float((z.argmax(1) == y_np).mean()), "top5": top5_of(z),
                "logit_std": float(z[ev_i].std(1, ddof=1).mean()), "readouts": R, "offload": off,
                "scale": scale_of(z, R), "efficiency": eff, "notes": "; ".join(notes), **(extra or {})}
        if quant != "fp32":
            info["affine_fit"] = affine_of(zf, z)
        if quant == "int8":
            sc = int8_out_scale(mobj)
            info["out_scale"], info["out_step_ratio"] = sc, (None if sc is None else sc / mean_s)
        save_run(rid, z, info)
    if int8_note:
        save_run(f"{rid_base}_int8_w8a8_s{seed}", None,
                 {"run_id": f"{rid_base}_int8_w8a8_s{seed}", "pair": pair, "method": method, "ce_weight": ce,
                  "base_temp": T_, "quant": "int8", "bits": "w8a8", "seed": seed, "notes": int8_note})
    return top1


def all_done(stage):
    miss = [j["name"] for j in STAGES[stage] if not run_complete(train_dir(j["name"]))]
    if miss:
        print(f"{stage}: 아직 끝나지 않은 학습 {len(miss)}개 -> {miss}\n완결성 규칙에 따라 6회가 모두 끝난 뒤 평가합니다.")
    return not miss


print("평가 함수 준비 완료")

print("B 학습 완료 대기 중...", flush=True)
while not all(run_complete(train_dir(j["name"])) for j in STAGES["B"]):
    time.sleep(30)
print("B 학습 6회 완료 확인:", time.strftime("%H:%M:%S"), flush=True)

if all_done("B"):
    for a in (0.5, 1.0):
        for s in SEEDS:
            eval_student(f"M2_t2_ce{a}", PAIR1, "M2", a, 2, "resnet8x4", train_dir(f"zscore_KD_ce{a}_s{s}"), s,
                         "teacher", "net.fc")
    df = rebuild_summary()
    p1 = df[(df.pair == PAIR1) & (df.method == "M2")]
    print("\n=== α별 Z-KD (FP32, seed 평균) ===")
    for a in (0.1, 0.5, 1.0):
        f = lambda c: np.mean(list(by_seed(p1, c, ce_weight=a, quant="fp32", bits="fp").values()))
        print(f"  α={a}: 로짓 표준편차 {f('logit_std'):.3f} | 평균 확신도 {f('msp.mean_conf'):.2f}% | top-1 {f('top1'):.2f}% | "
              f"ECE MSP {f('msp.ece'):.2f} TS {f('msp_ts.ece'):.2f} Std {f('std.ece'):.2f}")
    print("\nH5: α를 키우면 로짓 표준편차와 평균 확신도가 함께 커진다")
    for c in ["logit_std", "msp.mean_conf"]:
        for hi, lo in [(0.5, 0.1), (1.0, 0.5)]:
            print(f"  {c}: α{hi} - α{lo} = {judge(by_seed(p1, c, ce_weight=hi, quant='fp32', bits='fp'), by_seed(p1, c, ce_weight=lo, quant='fp32', bits='fp'))}")
    print("\nH6: α=0.1 + Std. 판독 vs α=1.0 + 온도 보정 (기준: 세 seed 모두 ECE 차 ≤ 0.5%p, 정확도 차 > 0)")
    e01 = by_seed(p1, "std.ece", ce_weight=0.1, quant="fp32", bits="fp")
    e10 = by_seed(p1, "msp_ts.ece", ce_weight=1.0, quant="fp32", bits="fp")
    a01 = by_seed(p1, "top1", ce_weight=0.1, quant="fp32", bits="fp")
    a10 = by_seed(p1, "top1", ce_weight=1.0, quant="fp32", bits="fp")
    ss = sorted(set(e01) & set(e10) & set(a01) & set(a10))
    d_ece = [e01[s] - e10[s] for s in ss]
    d_acc = [a01[s] - a10[s] for s in ss]
    print(f"  seed {ss}: ECE 차(Std α0.1 - TS α1.0) {np.round(d_ece, 2)} | 정확도 차(α0.1 - α1.0) {np.round(d_acc, 2)}")
    ok = len(ss) == 3 and all(d <= 0.5 for d in d_ece) and all(d > 0 for d in d_acc)
    print("  ->", "지지" if ok else "지지되지 않음")
print("B 평가 끝:", time.strftime("%H:%M:%S"), flush=True)
