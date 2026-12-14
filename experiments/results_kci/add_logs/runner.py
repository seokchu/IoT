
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
