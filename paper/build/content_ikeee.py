# Paper content for the 한국전기전자학회 (KIEEE) journal template, version 3 (2026-12-14).
# v3 scope = specs/EXPERIMENT_GUIDE_LITE.md: KD w/o std. vs Z-KD, weight-only PTQ and static INT8, no new training.
# Research question: when the teacher does not set the logit scale (Z-score KD), can the student's
# self-scaled confidence be trusted, and does that trust survive quantization?
# Every number, in tables and in prose, is read from the values module (default expected_values.py =
# EXPECTED, NOT MEASURED). Sentences that judge a hypothesis are fixed text: re-check them after measuring.
import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
E = importlib.import_module(os.environ.get("PAPER_VALUES", "expected_values"))

# Markup: {key} = citation, {eq:x} / {tab:x} / {fig:x} = cross-reference numbers.

TITLE_KO = [
    "Z-score 로짓 표준화 증류 학생이 스스로 정한",
    "확신도의 신뢰성과 양자화 후 변화 분석",
]
TITLE_EN = (
    "Reliability of Self-Scaled Confidence in Students Distilled with Z-score Logit "
    "Standardization and Its Change under Quantization"
)

def T(text, **kw):
    """Fill [[name]] slots in prose with numbers from the values module."""
    for k, v in kw.items():
        text = text.replace("[[%s]]" % k, v)
    assert "[[" not in text, text
    return text


def n1(x):
    return "%.1f" % x


_ZK, _CP = E.FP32["Z-KD"], E.FP32["KD w/o std."]
ABS_EN = T(
    "In collaborative inference, an Internet of Things (IoT) device runs a compressed student model and "
    "sends the inputs on which the student is not confident to a server that holds the teacher. Z-score logit "
    "standardization raises the accuracy of distilled students, but its distillation loss is invariant to the "
    "scale of the student logits, so the teacher no longer sets the scale that determines the confidence of "
    "the student. This paper shows that only the cross-entropy term sets the logit scale under this loss, and "
    "compares the Z-score student with a control student that differs only in the standardization, before and "
    "after weight-only post-training quantization to 8 to 3 bits and static 8-bit integer quantization. On "
    "CIFAR-100, the Z-score student reached [[acc]]% accuracy, [[dacc]]%p above the control, but its mean "
    "confidence was [[conf]]% and its logit standard deviation was [[std]], against [[cstd]] for the control. "
    "Quantization changed the gap between confidence and accuracy more as the bit width decreased. A readout "
    "that standardizes the logits before computing the confidence lowered the expected calibration error of "
    "the Z-score student to [[eStd]]% in 32 bits, against [[eTs]]% with temperature scaling, and the gain "
    "remained after quantization.",
    acc=n1(_ZK[0]),
    dacc=n1(_ZK[0] - _CP[0]),
    conf=n1(_ZK[2]),
    std="%.2f" % _ZK[4],
    cstd="%.2f" % _CP[4],
    eStd=n1(E.READOUT["Z-KD", "FP32"]["Std."]),
    eTs=n1(E.READOUT["Z-KD", "FP32"]["MSP+TS"]),
)
ABS_KO = T(
    "협력 추론에서는 사물인터넷 기기가 압축한 학생 모델로 추론하고, 학생이 확신하지 못하는 입력만 교사를 둔 서버로 "
    "보낸다. Z-score 로짓 표준화 지식 증류는 학생의 정확도를 높이지만, 증류 손실이 학생 로짓의 크기에 불변이므로 "
    "확신도를 좌우하는 로짓 크기를 교사가 정해 주지 않는다. 본 논문은 이 손실에서 학생 로짓의 크기가 정답 손실에 "
    "의해서만 정해짐을 보이고, 표준화만 다른 대조 학생과 비교하여 학생이 스스로 정한 확신도가 8비트에서 3비트까지의 "
    "가중치 학습 후 양자화와 8비트 정수 정적 양자화 전후에 정확도와 맞는지 측정한다. CIFAR-100 실험에서 Z-score 증류 "
    "학생은 정확도가 [[acc]]%로 대조 학생보다 [[dacc]]%p 높았으나, 평균 확신도는 [[conf]]%에 그쳤고 로짓 "
    "표준편차는 [[std]]로 대조 학생([[cstd]])보다 훨씬 작았다. 양자화는 비트가 낮을수록 확신도와 정확도의 차이를 "
    "크게 바꾸었다. 로짓을 표준화한 뒤 확신도를 읽는 판독은 32비트 Z-score 증류 학생의 기대 보정 오차를 온도 "
    "보정의 [[eTs]]%보다 낮은 [[eStd]]%로 줄였고, 이 이득은 양자화 후에도 유지되었다.",
    acc=n1(_ZK[0]),
    dacc=n1(_ZK[0] - _CP[0]),
    conf=n1(_ZK[2]),
    std="%.2f" % _ZK[4],
    cstd="%.2f" % _CP[4],
    eStd=n1(E.READOUT["Z-KD", "FP32"]["Std."]),
    eTs=n1(E.READOUT["Z-KD", "FP32"]["MSP+TS"]),
)
KEY_EN = (
    "Knowledge Distillation, Logit Standardization, Quantization, Confidence Calibration, "
    "Collaborative Inference"
)

# references not in content_v2.json (bibliography checked on the arXiv abstract page, 2026-12-14)
REFS_EXTRA = {
    "kdwhy": "C. Guo, S. Zhong, X. Liu, Q. Feng, and Y. Ma, “Why does knowledge distillation work? Rethink its "
    "attention and fidelity mechanism,” arXiv preprint arXiv:2405.00739, Apr. 2024. "
    "(https://doi.org/10.48550/arXiv.2405.00739)",
}

# label -> (LaTeX for size estimation, Hancom equation script)
EQ = {
    "softmax": (
        r"p_{k}(\mathbf{z},T)=\frac{\exp(z_{k}/T)}{\sum_{j=1}^{C}\exp(z_{j}/T)}",
        "p_{k} ( {bold z} ,T) = {exp (z_{k} /T)} over {sum _{j=1} ^{C} exp (z_{j} /T)}",
    ),
    "ce": (
        r"L_{\mathrm{CE}}=-\log p_{y}(\mathbf{z}^{s},1)",
        "L_{rm CE} = - log ~p_{y} ( {bold z} ^{s} ,1)",
    ),
    "kd": (
        r"L_{\mathrm{KD}}=T^{2}\,\mathrm{KL}\left(\mathbf{p}(\mathbf{z}^{t},T)\,\Vert\,\mathbf{p}(\mathbf{z}^{s},T)\right)",
        "L_{rm KD} = T^{2} ` rm KL LEFT ( {bold p} ( {bold z} ^{t} ,T) ` ‖ ` {bold p} ( {bold z} ^{s} ,T) RIGHT )",
    ),
    "kl": (
        r"\mathrm{KL}(\mathbf{P}\Vert\mathbf{Q})=\sum_{k=1}^{C}P_{k}\log\frac{P_{k}}{Q_{k}}",
        "rm KL ( {bold P} ‖ {bold Q} ) = sum _{k=1} ^{C} P_{k} log {P_{k}} over {Q_{k}}",
    ),
    "musigma": (
        r"\mu=\frac{1}{C}\sum_{k}z_{k},\;\;\sigma^{2}=\frac{1}{C-1}\sum_{k}(z_{k}-\mu)^{2}",
        "mu = {1} over {C} sum _{k} z_{k} ,~~ sigma ^{2} = {1} over {C-1} sum _{k} (z_{k} - mu ) ^{2}",
    ),
    "zop": (
        r"Z(\mathbf{z})=(\mathbf{z}-\mu\mathbf{1})/\sigma",
        "Z( {bold z} ) = ( {bold z} - mu {bold 1} ) / sigma",
    ),
    "zloss": (
        r"L=\alpha L_{\mathrm{CE}}+\beta\,\tau^{2}\,\mathrm{KL}(\mathbf{P}\Vert\mathbf{Q})",
        "L = alpha L_{rm CE} + beta ` tau ^{2} ` rm KL ( {bold P} ‖ {bold Q} )",
    ),
    "inv": (
        r"Z(a\mathbf{z}+b\mathbf{1})=Z(\mathbf{z}),\quad a>0",
        "Z(a {bold z} +b {bold 1} ) = Z( {bold z} ),~~~ a>0",
    ),
    "orth": (
        r"\nabla_{\mathbf{z}}g^{\top}\mathbf{z}=0,\quad\nabla_{\mathbf{z}}g^{\top}\mathbf{1}=0",
        "∇ _{bold z} g ^{rm T} {bold z} =0,~~~ ∇ _{bold z} g ^{rm T} {bold 1} =0",
    ),
    "grad": (
        r"\nabla_{\mathbf{z}}L^{\top}\mathbf{z}=\alpha\left(\sum_{k}p_{k}(\mathbf{z},1)\,z_{k}-z_{y}\right)",
        "∇ _{bold z} L ^{rm T} {bold z} = alpha LEFT ( sum _{k} p_{k} ( {bold z} ,1) z_{k} - z_{y} RIGHT )",
    ),
    "actscale": (
        r"s=\frac{x_{\max}-x_{\min}}{2^{b}-1},\quad p=\lfloor -x_{\min}/s\rceil",
        "s = {x_{rm max} - x_{rm min}} over {2^{b} -1} ,~~~ p = ⌊ -x_{rm min} /s ⌉",
    ),
    "actq": (
        r"\hat{x}=s\left(\mathrm{clip}(\lfloor x/s\rceil+p,\,0,\,2^{b}-1)-p\right)",
        "hat x = s LEFT ( rm clip ( ⌊ x/s ⌉ +p,~0,~2^{b} -1) -p RIGHT )",
    ),
    "wscale": (
        r"s_{c}=\max\,|\mathbf{w}_{c}|/q,\quad q=2^{b-1}-1",
        "s_{c} = rm max ` | {bold w} _{c} | /q,~~~ q=2^{b-1} -1",
    ),
    "wq": (
        r"\hat{\mathbf{w}}_{c}=s_{c}\,\mathrm{clip}\left(\lfloor\mathbf{w}_{c}/s_{c}\rceil,-q,q\right)",
        "hat {bold w} _{c} = s_{c} ` rm clip ( ⌊ {bold w} _{c} /s_{c} ⌉ ,~-q,~q)",
    ),
    "msp": (
        r"c_{\mathrm{MSP}}=\max_{k}p_{k}(\mathbf{z},1)",
        "c_{rm MSP} = max _{k} ` p_{k} ( {bold z} ,1)",
    ),
    "ts": (
        r"T^{*}=\arg\min_{T}\sum_{i}-\log p_{y_{i}}(\mathbf{z}_{i},T)",
        "T^{*} = rm argmin _{T} sum _{i} - log ~p_{y_{i}} ( {bold z} _{i} ,T)",
    ),
    "std": (
        r"c_{\mathrm{Std}}=\max_{k}p_{k}(Z(\mathbf{z}),\tau)",
        "c_{rm Std} = max _{k} ` p_{k} (Z( {bold z} ), tau )",
    ),
    "norm2": (
        r"\frac{Z(\mathbf{z})}{\tau}=\frac{\mathbf{z}-\mu\mathbf{1}}{\tau'\,\Vert\mathbf{z}-\mu\mathbf{1}\Vert_{2}}",
        "{Z( {bold z} )} over {tau} = { {bold z} - mu {bold 1} } over { tau ' ` ‖ {bold z} - mu {bold 1} ‖ _{2} }",
    ),
    "affine": (
        r"\mathbf{z}^{q}=a\mathbf{z}+b\mathbf{1}+\mathbf{e}\;\Rightarrow\;Z(\mathbf{z}^{q})=Z(\mathbf{z}+\mathbf{e}/a)",
        "{bold z} ^{q} = a {bold z} +b {bold 1} + {bold e} ~ ⇒ ~ Z( {bold z} ^{q} ) = Z( {bold z} + {bold e} /a)",
    ),
    "ratio": (
        r"r_{m}(t)=\frac{1}{N}\sum_{i}\mathbf{1}[c_{i}^{m}<t]",
        "r_{m} (t) = {1} over {N} sum _{i} {bold 1} [c_{i} ^{m} <t]",
    ),
    "sysacc": (
        r"A_{m}(t)=\frac{1}{N}\sum_{i}\left(h_{i}^{m}\mathbf{1}[c_{i}^{m}\geq t]+h_{i}^{T}\mathbf{1}[c_{i}^{m}<t]\right)",
        "A_{m} (t) = {1} over {N} sum _{i} LEFT ( h_{i} ^{m} {bold 1} [c_{i} ^{m} >= t] + h_{i} ^{T} {bold 1} [c_{i} ^{m} <t] RIGHT )",
    ),
    "quantile": (
        r"t_{m}^{*}=\mathrm{Quantile}_{r^{*}}\left(\{c_{i}^{m}\}\right)",
        "t_{m} ^{*} = rm Quantile _{r^{*}} ( lbrace c_{i} ^{m} rbrace )",
    ),
    "dev": (
        r"\delta=r_{q}(t_{\mathrm{FP32}}^{*})-r^{*}",
        "delta = r_{q} (t_{rm FP32} ^{*} ) - r^{*}",
    ),
    "gap": (
        r"G=\frac{1}{N}\sum_{i=1}^{N}c_{i}-\frac{1}{N}\sum_{i=1}^{N}h_{i}",
        "G = {1} over {N} sum _{i=1} ^{N} c_{i} - {1} over {N} sum _{i=1} ^{N} h_{i}",
    ),
    "adv": (
        r"\Delta_{\mathrm{ECE}}=\mathrm{ECE}_{\mathrm{TS}}-\mathrm{ECE}_{\mathrm{Std}}",
        "Δ _{rm ECE} = rm ECE _{rm TS} - rm ECE _{rm Std}",
    ),
    "ece": (
        r"\mathrm{ECE}=\sum_{m=1}^{15}\frac{|B_{m}|}{N}\left|a_{m}-c_{m}\right|",
        "rm ECE = sum _{m=1} ^{15} {|B_{m} |} over {N} | a_{m} - c_{m} |",
    ),
    "auroc": (
        r"\mathrm{AUROC}=\Pr\left(c_{i}>c_{j}\,|\,h_{i}=1,\,h_{j}=0\right)",
        "rm AUROC = rm Pr (c_{i} > c_{j} ~|~ h_{i} =1,~h_{j} =0)",
    ),
}
# ---------------------------------------------------------------- tables (numbers from the values module)
def f1(x):
    return "-" if x is None else "%.1f" % x


def s1(x):
    return ("%+.1f" % x).replace("-", "−")


TAB_RELATED_ROWS = [
    ["Study", "KD", "Logit norm.", "Quant.", "Conf.", "Offload"],
    ["Sun et al.{sun}", "O", "O", "-", "-", "-"],
    ["Kim et al.{qkd}", "O", "-", "O", "-", "-"],
    ["Kuang and Wong{kuang}", "-", "-", "O", "O", "-"],
    ["Cattelan and Silva{cattelan}", "-", "O", "-", "O", "-"],
    ["Xia et al.{xials}", "-", "O", "-", "O", "-"],
    ["Pacheco et al.{pacheco}", "-", "-", "-", "O", "O"],
    ["Choi{choi}", "-", "-", "-", "O", "O"],
    ["This paper", "O", "O", "O", "O", "O"],
]

TAB_SETTINGS_ROWS = [
    ["Item", "Setting"],
    ["Teacher / Student", "ResNet32x4 / ResNet8x4"],
    ["Epochs, batch size", "240, 64"],
    ["Optimizer", "SGD (momentum 0.9, decay 5e-4)"],
    ["Learning rate", "0.05, x0.1 at 150/180/210"],
    ["Z-KD (α, β, τ)", "0.1, 9, 2"],
    ["KD w/o std. (α, β, T)", "0.1, 9, 2"],
    ["Weight-only PTQ", "W8, W6, W4, W3 (per channel)"],
    ["Static INT8", "W8A8, PyTorch FX (x86)"],
    ["Calibration", "1,024 training images"],
    ["Seeds", "42, 43, 44"],
]

_MT, _MS, _MQ = E.MODEL["teacher"], E.MODEL["student"], E.MODEL["student_int8"]
TAB_SIZE_ROWS = [["Item", "Teacher FP32", "Student FP32", "Student INT8"]] + [
    [name] + [fmt % (d[key] / div) for d in (_MT, _MS, _MQ)]
    for name, key, div, fmt in (
        ("Parameters (M)", "params", 1e6, "%.2f"),
        ("MACs (M)", "macs", 1e6, "%.1f"),
        ("Size (MB)", "size_mb", 1, "%.2f"),
        ("CPU latency, 1 thread (ms)", "lat1", 1, "%.2f"),
        ("CPU latency, 4 threads (ms)", "lat4", 1, "%.2f"),
    )
]


def _fp32_row(name, v):
    acc, ece, conf, auroc, std = v
    return [name, f1(acc), f1(conf), s1(E.gap(name)), f1(ece), f1(auroc), "%.2f" % std]


TAB_FP32_ROWS = [
    ["Model", "Top-1", "Conf.", "G", "ECE", "AUROC", "Std."],
    _fp32_row("Teacher", E.TEACHER),
] + [_fp32_row(m, E.FP32[m]) for m in E.METHODS]

TAB_QUANT_ROWS = [["Setting"] + ["%s: Acc / ECE / AUROC" % m for m in E.METHODS]] + [
    [s]
    + [
        " / ".join(f1(x) for x in (E.acc(m, s), E.ece(m, s), E.auroc(m, s)))
        for m in E.METHODS
    ]
    for s in E.ALL
]

TAB_READOUT_ROWS = [["Model", "Setting", "MSP", "MSP+TS", "Std.", "Δ"]] + [
    [m if i == 0 else "", s]
    + [f1(E.READOUT[m, s][r]) for r in ("MSP", "MSP+TS", "Std.")]
    + [s1(E.advantage(m, s))]
    for m in E.METHODS
    for i, s in enumerate(E.ALL)
]

TAB_OFFLOAD_ROWS = [["Method"] + E.ALL] + [
    [m] + [f1(E.offload_at(m, s, 0.2)) for s in E.ALL] for m in E.METHODS
]

TAB_REUSE_ROWS = [["Model", "Readout"] + E.REUSE_SETTINGS] + [
    [m if i == 0 else "", r] + [s1(E.REUSE_DEV[m, r, s]) for s in E.REUSE_SETTINGS]
    for m in E.METHODS
    for i, r in enumerate(("MSP", "MSP+TS", "Std."))
]

H, S, P = "head", "sub", "p"


def E_(label):
    return ("eq", label)


def CT(label, en, ko, rows, widths):
    return ("ctable", label, en, ko, rows, widths)


def F(label, file, en, ko):
    return ("fig", label, file, en, ko)


# numbers used in the prose
CP, ZK = "KD w/o std.", "Z-KD"
_zk, _cp = E.FP32[ZK], E.FP32[CP]
_zbin = E.RELIABILITY[ZK][0]
_drop = {(m, s): E.acc(m, "FP32") - E.acc(m, s) for m in E.METHODS for s in E.SETTINGS}
_dgap = {(m, s): E.gap(m, s) - E.gap(m) for m in E.METHODS for s in E.SETTINGS}
_adv = {(m, s): E.advantage(m, s) for m in E.METHODS for s in E.ALL}
_rd = E.READOUT
V = dict(
    zacc=n1(_zk[0]),
    cacc=n1(_cp[0]),
    dacc=n1(_zk[0] - _cp[0]),
    zconf=n1(_zk[2]),
    cconf=n1(_cp[2]),
    zgap=s1(E.gap(ZK)),
    cgap=s1(E.gap(CP)),
    tgap=s1(E.gap("Teacher")),
    zece=n1(_zk[1]),
    cece=n1(_cp[1]),
    zauroc=n1(_zk[3]),
    cauroc=n1(_cp[3]),
    zstd="%.2f" % _zk[4],
    cstd="%.2f" % _cp[4],
    tstd="%.2f" % E.TEACHER[4],
    ratio="%.0f" % (_cp[4] / _zk[4]),
    zshare="%.0f" % (100 * _zbin[0]),
    zbacc="%.0f" % (100 * _zbin[2]),
    pr="%.1f" % (_MT["params"] / _MS["params"]),
    mr="%.1f" % (_MT["macs"] / _MS["macs"]),
    sz="%.0f" % (100 * _MQ["size_mb"] / _MS["size_mb"]),
    sp="%.1f" % (_MS["lat1"] / _MQ["lat1"]),
    tsp="%.1f" % (_MT["lat1"] / _MQ["lat1"]),
    w8max=n1(max(_drop[m, "W8"] for m in E.METHODS)),
    w6max=n1(max(_drop[m, "W6"] for m in E.METHODS)),
    zw4=n1(_drop[ZK, "W4"]),
    cw4=n1(_drop[CP, "W4"]),
    zw3=n1(_drop[ZK, "W3"]),
    cw3=n1(_drop[CP, "W3"]),
    zi8=n1(_drop[ZK, "INT8"]),
    ci8=n1(_drop[CP, "INT8"]),
    zgw4=s1(_dgap[ZK, "W4"]),
    cgw4=s1(_dgap[CP, "W4"]),
    zgw3=s1(_dgap[ZK, "W3"]),
    cgw3=s1(_dgap[CP, "W3"]),
    zgi8=s1(_dgap[ZK, "INT8"]),
    cgi8=s1(_dgap[CP, "INT8"]),
    zecew3=n1(E.ece(ZK, "W3")),
    zconfw3=n1(E.QUANT[ZK, "W3"][2]),
    zts=n1(_rd[ZK, "FP32"]["MSP+TS"]),
    zstdr=n1(_rd[ZK, "FP32"]["Std."]),
    cts=n1(_rd[CP, "FP32"]["MSP+TS"]),
    cstdr=n1(_rd[CP, "FP32"]["Std."]),
    ztsw4=n1(_rd[ZK, "W4"]["MSP+TS"]),
    zstdw4=n1(_rd[ZK, "W4"]["Std."]),
    ztsi8=n1(_rd[ZK, "INT8"]["MSP+TS"]),
    zstdi8=n1(_rd[ZK, "INT8"]["Std."]),
    zadvmin=s1(min(_adv[ZK, s] for s in E.ALL)),
    zadvmax=s1(max(_adv[ZK, s] for s in E.ALL)),
    cadvmin=s1(min(_adv[CP, s] for s in E.ALL)),
    cadvmax=s1(max(_adv[CP, s] for s in E.ALL)),
    tacc=n1(E.TEACHER[0]),
    zoff=n1(E.offload_at(ZK, "FP32", 0.2)),
    coff=n1(E.offload_at(CP, "FP32", 0.2)),
    zoffw4=n1(E.offload_at(ZK, "W4", 0.2)),
    coffw4=n1(E.offload_at(CP, "W4", 0.2)),
    zoffi8=n1(E.offload_at(ZK, "INT8", 0.2)),
    zrmsp=s1(E.REUSE_DEV[ZK, "MSP", "W4"]),
    zrts=s1(E.REUSE_DEV[ZK, "MSP+TS", "W4"]),
    zrstd=s1(E.REUSE_DEV[ZK, "Std.", "W4"]),
    crts=s1(E.REUSE_DEV[CP, "MSP+TS", "W4"]),
    crstd=s1(E.REUSE_DEV[CP, "Std.", "W4"]),
)


def PT(text):
    """Prose paragraph with [[name]] slots filled from V."""
    return (P, T(text, **{k: v for k, v in V.items() if "[[%s]]" % k in text}))
BODY = [
    (H, "Ⅰ. 서론"),
    (
        P,
        "사물인터넷(IoT) 말단 기기가 신경망 추론을 직접 수행하면 응답 지연과 데이터 전송량을 줄일 수 있다. 그러나 "
        "마이크로컨트롤러와 같은 말단 기기는 메모리와 연산 자원이 휴대 기기보다 훨씬 작다{mcunet}. 그래서 무선 통신 "
        "분야에서도 심층 신경망을 자원이 제한된 장치에 배치하기 위한 모델 압축이 중요한 과제로 다루어지고 있다{survey}. "
        "대표적인 압축 방법은 지식 증류와 양자화이다. 지식 증류는 큰 교사 모델의 출력으로 작은 학생 모델을 학습시키는 "
        "방법이고{hinton}, 양자화는 가중치와 활성값을 적은 비트의 정수로 표현하는 방법이다{jacob}. 두 방법은 서로 "
        "보완적이어서 함께 적용하면 압축 효과가 커지므로{survey}, 증류로 만든 학생 모델을 다시 양자화하여 기기에 "
        "배포하는 구성이 자연스럽다.",
    ),
    (
        P,
        "압축한 모델의 정확도 한계는 협력 추론으로 보완할 수 있다. 조기 종료 신경망과 기기-엣지-클라우드 분산 "
        "신경망에서는 앞단 모델이 확신하는 입력만 직접 처리하고 나머지 입력은 더 큰 모델로 넘긴다{branchy,ddnn}. "
        "국내에서도 신뢰도 임계값을 이용한 협력 추론과 자원 최적화 연구가 발표되었다{choi,choimec}. 이러한 구조에서 "
        "확신도는 분류 결과에 붙는 부가 정보가 아니라, 기기가 입력을 서버로 보낼지 정하는 기준값이다.",
    ),
    (
        P,
        "협력 추론 구조는 Z-score 로짓 표준화 지식 증류(Z-score KD)를 적용하기에 적합하다. 첫째, 서버에는 이미 큰 "
        "모델이 있으므로 이 모델을 교사로 삼아 기기용 학생을 증류할 수 있다. 둘째, 기기용 학생은 서버의 모델보다 훨씬 "
        "작고 구조도 다를 수 있다. 표준 지식 증류는 학생 로짓의 크기까지 교사와 같아지도록 학습시키는데, 작은 학생은 "
        "교사만큼 넓은 범위의 로짓을 만들기 어렵다{sun}. Z-score KD는 교사와 학생의 로짓을 샘플마다 표준화한 뒤 "
        "비교하므로, 학생은 로짓의 크기가 아니라 클래스 사이의 상대적인 관계를 배운다. 이 방법은 구조가 같은 교사-학생 "
        "쌍과 구조가 다른 쌍 모두에서 여러 증류 기법의 정확도를 높였다{sun}. 셋째, 기기가 직접 맞히는 입력이 많을수록 "
        "서버로 보내는 입력이 줄어들므로, 학생의 정확도를 높이는 방법은 협력 추론 전체의 효율로 이어진다.",
    ),
    (
        P,
        "그러나 Z-score KD에서는 교사가 학생 로짓의 크기를 정해 주지 않는다. 표준화한 로짓은 원래 로짓에 양수를 "
        "곱하거나 상수를 더해도 변하지 않으므로, 증류 손실은 학생 로짓의 크기에 아무런 목표를 주지 않는다. 원 논문도 "
        "표준화로 학습한 학생 로짓이 학생의 용량에 맞는 임의의 크기를 가진다고 설명한다{sun}. 한편 softmax 확신도는 "
        "로짓의 순서뿐 아니라 크기에 따라 달라진다. 따라서 Z-score KD 학생의 확신도는 학생이 학습 중에 스스로 정한 "
        "로짓 크기에서 나오며, 이 확신도가 실제 정확도와 맞는다는 보장이 없다. 현대 신경망의 확신도는 원래도 정확도와 "
        "어긋나기 쉽고{guo}, 이 어긋남은 전송 판단의 품질을 떨어뜨린다{pacheco}.",
    ),
    (
        P,
        "기기에 배포하는 학생은 다시 양자화된다. 양자화 비트를 낮추면 보정 오차가 커지고 일부 4비트 모델은 온도 "
        "보정으로도 회복되지 않으며{kuang}, 확신도가 낮은 예측일수록 양자화 후 결과가 바뀌기 쉽다{xiaq}. 학생이 스스로 "
        "정한 로짓 크기 위에서 값의 범위에 의존하는 양자화가 동작하면, 양자화 전후에 학생의 확신도가 어떻게 달라질지 "
        "예측하기 어렵다.",
    ),
    (
        P,
        "기존 연구는 확신도의 크기를 주로 학습이 끝난 뒤에 다루었다. 온도 보정{guo}과 로짓 정규화{cattelan,xials}는 "
        "학습된 모델의 출력을 사후에 고치며, 협력 추론에서도 보정은 사후 단계로 적용되었다{pacheco}. 증류와 확신도의 "
        "관계를 다룬 연구는 교사의 보정 상태{tcal}, 배치 단위의 로짓 정규화{luminet}, 증류 학습 전반{galil}을 "
        "분석하였으나, 샘플마다 로짓을 표준화하는 Z-score KD는 다루지 않았다. 반대로 Z-score KD를 분석한 연구{sun,kdwhy}는 "
        "정확도와 교사-학생 일치도를 평가하였고 학생 확신도의 보정은 평가하지 않았다. 그래서 학생이 스스로 정한 "
        "확신도를 신뢰할 수 있는지, 그 신뢰가 양자화 뒤에도 유지되는지는 저자들이 확인한 범위에서 다루어지지 않았다.",
    ),
    (
        P,
        "본 논문은 이 질문을 수식과 실험으로 분석한다. 먼저 증류 손실의 크기 불변성으로부터, Z-score KD에서 학생 로짓의 "
        "크기를 바꾸는 기울기가 정답 손실에서만 나온다는 것을 보인다. 이어서 손실 가중치와 온도가 같고 표준화 여부만 다른 "
        "두 학생, 즉 Z-score KD 학생과 대조 학생의 로짓 크기와 확신도를 비교한다. 다음으로 두 학생을 8비트에서 3비트까지의 "
        "가중치 학습 후 양자화(PTQ)와 8비트 정수 정적 양자화(INT8)로 압축하면서 확신도와 정확도의 차이, 보정 오차, 정답 "
        "구분력의 변화를 측정한다. 마지막으로 확신도를 읽는 방식에 따라 보정이 어떻게 달라지는지와, 확신도에 따른 전송 "
        "판단이 시스템 정확도와 전송 비율에 주는 영향을 평가한다.",
    ),
    (
        P,
        "본 논문의 주요 기여는 다음과 같다. 첫째, Z-score KD에서 학생 로짓의 크기를 정하는 것은 교사가 아니라 정답 "
        "손실과 가중치 감쇠임을 수식으로 보이고, 표준화 여부만 다른 대조 학생과 로짓 크기와 확신도를 비교한다. 둘째, 학생이 "
        "스스로 정한 확신도의 보정과 정답 구분력을 32비트, 네 가지 가중치 비트의 PTQ, 정수 연산 INT8에서 측정한다. 셋째, "
        "로짓의 크기와 이동을 제거하는 표준화 판독이 온도 보정보다 보정 오차를 줄이는지, 그 효과가 Z-score KD 학생에서 "
        "더 큰지를 대조 학생과 비교하고, 32비트에서 정한 전송 임계값을 양자화 모델에 그대로 쓸 때의 전송 비율 편차를 "
        "판독 방식별로 측정한다. 표준화 판독 자체는 기존의 로짓 정규화 확신도{cattelan}와 같은 계산이며, 본 논문은 새로운 "
        "추정기가 아니라 이 판독이 Z-score KD 학생에서 갖는 효과를 분석한다.",
    ),
    (
        P,
        "본 논문의 구성은 다음과 같다. Ⅱ장에서는 지식 증류, 양자화, 확신도 보정과 협력 추론에 관한 연구를 정리한다. "
        "Ⅲ장에서는 분석 구성, 크기 불변성 분석, 양자화 방식, 확신도 판독 방식, 전송 규칙, 가설을 설명한다. Ⅳ장에서는 "
        "CIFAR-100 실험 환경과 결과를 제시하고 고찰한다. 마지막으로 Ⅴ장에서 결론과 향후 연구 방향을 제시한다.",
    ),
    (H, "Ⅱ. 관련 연구"),
    (S, "1. 지식 증류와 로짓 표준화"),
    (
        P,
        "지식 증류는 교사의 확률 분포를 학생의 학습 목표로 사용하는 방법이다{hinton}. 이후 로짓 기반 방법은 정답 "
        "클래스와 나머지 클래스의 손실을 분리하거나{dkd} 로짓을 표준화하여{sun} 증류 성능을 높여 왔다. Z-score KD의 "
        "원 논문은 정확도로 성능을 평가하였고, 후속 분석은 이 방법이 학생의 일반화를 돕지만 교사와의 일치도는 높이지 "
        "못한다고 보고하였다{kdwhy}. 학생이 교사의 분포를 충실히 따르지 않는 경우가 많다는 분석도 있다{stanton}. "
        "확신도 측면에서는 교사의 보정 상태가 증류 성능에 영향을 주고{tcal}, 클래스별 배치 통계로 로짓을 정규화하여 "
        "증류하면 보정 오차가 줄었다는 보고가 있다{luminet}. 대규모 비교에서는 증류로 학습한 모델이 불확실성 추정에 "
        "유리하다고 보고되었다{galil}. 그러나 이 연구들은 샘플마다 로짓을 표준화하는 증류에서 학생 로짓의 크기가 "
        "무엇으로 정해지며 그 결과 확신도가 어떻게 되는지는 다루지 않았다.",
    ),
    (S, "2. 신경망 양자화"),
    (
        P,
        "양자화 연구는 정수 연산 추론{jacob}을 바탕으로 학습 후 양자화와 양자화 인식 학습으로 정리되어 있다{nagel}. "
        "8비트 양자화는 학습 후 적용하는 것만으로도 32비트에 가까운 정확도를 얻는 경우가 많고, 더 낮은 비트에서는 "
        "양자화 오차를 반영한 미세 학습이 도움이 된다{nagel}. 증류와 양자화 인식 학습을 결합한 방법도 제안되었다{qkd}. "
        "국내에서는 가중치 정규화 기반의 학습 후 양자화{swnq}와 혼합 정밀도 양자화{mpq} 연구가 발표되었다. 서베이 "
        "연구는 양자화의 효과가 가중치와 활성값의 분포에 따라 달라진다고 정리하였다{survey}. 그러나 이 연구들은 주로 "
        "정확도를 평가하였고, 증류 방식에 따라 학생이 다르게 정한 로짓의 크기와 확신도를 양자화가 어떻게 바꾸는지는 "
        "다루지 않았다.",
    ),
    (S, "3. 확신도 보정과 협력 추론"),
    (
        P,
        "확신도 보정에는 검증 데이터로 온도 하나를 맞추는 온도 보정이 널리 쓰인다{guo}. 학습 중 로짓의 크기를 고정하면 "
        "과신이 완화되고{logitnorm}, 추론 후 로짓을 중심화하고 p-노름으로 나누면 틀린 예측을 거르는 성능이 개선되는 "
        "경우가 있다{cattelan}. 레이블 평활화가 이 성능을 해치며 추론 단계의 로짓 정규화로 회복된다는 분석도 "
        "있다{xials}. 또한 보정 오차가 작아져도 맞은 예측과 틀린 예측의 구분은 나아지지 않을 수 있으므로{zhu}, 보정 "
        "오차와 구분력은 함께 평가해야 한다. 양자화 모델에서는 비트가 낮을수록 보정 오차가 커졌고{kuang,xiaq}, 협력 "
        "추론에서는 보정을 반영해 모델 분할 위치를 정하는 방법{pacheco}과 최적 신뢰도 임계값을 정하는 "
        "방법{choi,choimec}이 제안되었다. 이 연구들은 학습이 끝난 모델의 확신도를 주어진 것으로 보고 사후에 고치거나 "
        "활용하였으며, 학습 손실이 확신도의 크기를 어떻게 정하는지는 다루지 않았다.",
    ),
    (
        P,
        "{tab:related}은 관련 연구의 주요 분석 대상을 정리한 것이다. 각 요소는 개별적으로 연구되었으나, 샘플별 로짓 "
        "표준화 증류로 학생이 정한 확신도를 양자화 전후로 분석한 연구는 저자들이 조사한 범위에서 확인하지 못하였다.",
    ),
    CT(
        "related",
        "Main focus of related studies",
        "관련 연구의 주요 분석 대상",
        TAB_RELATED_ROWS,
        [1722, 450, 750, 600, 600, 700],
    ),
    (H, "Ⅲ. 분석 방법"),
    (S, "1. 전체 구성"),
    (
        P,
        "{fig:system}은 본 논문의 분석 구성을 나타낸다. 학습 단계인 {fig:system}(a)에서는 ResNet32x4 교사로 "
        "ResNet8x4 학생을 증류하고, 학습된 학생을 가중치 PTQ 또는 정수 연산 INT8로 양자화한다. 추론 단계인 "
        "{fig:system}(b)에서는 IoT 기기의 양자화 학생이 로짓을 출력하고, 판독 모듈이 이 로짓에서 확신도를 계산한다. "
        "기기는 확신도가 임계값 t 이상이면 자신의 예측을 그대로 쓰고, t보다 낮으면 입력을 교사가 있는 엣지 서버로 보낸다.",
    ),
    F("system", "fig_system.png", "System overview", "시스템 구성"),
    (
        P,
        "이 구성에서 본 논문이 분석하는 대상은 세 가지이다. 첫째, 증류 손실이 학생 로짓의 크기를 어떻게 정하는지와 그 "
        "결과 확신도가 어떻게 달라지는지 분석한다(2절, 3절). 둘째, 양자화 비트와 방식에 따라 정확도와 확신도가 어떻게 "
        "변하는지 분석한다(4절). 셋째, 확신도를 읽는 방식과 전송 판단에서 이 변화가 보정, 시스템 정확도, 전송 비율로 "
        "어떻게 나타나는지 분석한다(5절, 6절). 7절에서는 검증할 가설과 판정 기준을 정리한다.",
    ),
    (S, "2. 지식 증류와 Z-score 로짓 표준화"),
    (P, "클래스 수가 C이고 로짓이 z일 때, 온도 T의 softmax 확률은 식 {eq:softmax}과 같다."),
    E_("softmax"),
    (P, "정답 클래스가 y일 때 교차 엔트로피 손실은 식 {eq:ce}이다. 위 첨자 s와 t는 각각 학생과 교사를 뜻한다."),
    E_("ce"),
    (
        P,
        "표준 지식 증류는 같은 온도를 적용한 교사 분포와 학생 분포의 KL 발산을 식 {eq:kd}, {eq:kl}과 같이 "
        "최소화한다{hinton}. 이 손실은 두 분포가 같아질 때 최소가 되므로, 학생 로짓의 크기도 교사에 맞춰진다.",
    ),
    E_("kd"),
    E_("kl"),
    (P, "Z-score KD는 로짓의 평균과 표준편차를 식 {eq:musigma}와 같이 샘플마다 구한다{sun}."),
    E_("musigma"),
    (
        P,
        "표준화 연산 Z는 식 {eq:zop}이고, 전체 손실은 식 {eq:zloss}와 같다. 여기서 α와 β는 가중치, τ는 base "
        "temperature이며, P와 Q는 각각 교사와 학생의 표준화 로짓에 온도 τ를 적용한 확률이다. 본 논문의 대조 학생은 "
        "α, β, 온도를 Z-score KD와 같게 두고 표준화만 하지 않은 식 {eq:kd}의 증류로 학습한다.",
    ),
    E_("zop"),
    E_("zloss"),
    (S, "3. 크기 불변성과 로짓 기울기"),
    (P, "임의의 양수 a와 실수 b에 대해 식 {eq:inv}가 성립한다. 1은 모든 원소가 1인 벡터이다."),
    E_("inv"),
    (
        P,
        "식 {eq:zloss}의 증류 항을 g(z)라 하면 g(az+b1)=g(z)이다. 이 식의 양변을 a에 대해 a=1에서, b에 대해 b=0에서 "
        "미분하면 식 {eq:orth}를 얻는다. 즉 증류 항의 기울기는 로짓 벡터와 상수 벡터에 모두 직교한다.",
    ),
    E_("orth"),
    (
        P,
        "정답 손실의 기울기는 p(z,1)에서 정답 원-핫 벡터를 뺀 것이므로, 전체 손실 기울기의 로짓 방향 성분은 식 "
        "{eq:grad}와 같이 정답 손실에서만 나온다.",
    ),
    E_("grad"),
    (
        P,
        "정답 로짓이 확률 가중 평균보다 크면 식 {eq:grad}는 음수이므로 경사 하강은 로짓을 키우며, 그 세기는 α에 "
        "비례한다. 반대 방향으로는 가중치 감쇠가 로짓을 줄인다. 즉 Z-score KD에서 학생 로짓의 크기는 교사가 아니라 "
        "정답 손실과 가중치 감쇠의 균형으로 정해진다. 반면 대조 학생에서는 증류 항도 학생 로짓의 크기를 교사에 맞추도록 "
        "기울기를 준다. 본 논문의 설정에서 증류 항의 가중치 β는 정답 손실 가중치 α의 90배이므로, 두 학생의 로짓 크기는 "
        "크게 다를 것으로 예상된다. 다만 Z-score KD 학생의 확신도가 정확도보다 높은지 낮은지는 수식만으로 정해지지 "
        "않는다. 본 논문은 이를 7절의 가설로 세우고 Ⅳ장에서 실험으로 확인한다.",
    ),
    (S, "4. 양자화"),
    (
        P,
        "본 논문은 학습이 끝난 학생에 두 가지 학습 후 양자화를 적용한다. 첫째, 가중치 양자화(Wb)는 모든 합성곱 층과 "
        "완전 연결 층의 가중치를 출력 채널 c마다 식 {eq:wscale}, {eq:wq}와 같이 b비트 대칭 정수 격자로 반올림한 뒤 "
        "실수로 되돌린다. ⌊·⌉는 반올림을 뜻한다. 활성값은 32비트로 두며, b는 8, 6, 4, 3이다.",
    ),
    E_("wscale"),
    E_("wq"),
    (
        P,
        "둘째, 정적 정수 양자화(INT8)는 PyTorch FX 그래프 모드의 x86 기본 설정을 사용한다. 가중치는 채널별 대칭 "
        "8비트로, 활성값은 텐서별 비대칭 8비트로 바꾼다. 비트 수가 b일 때 활성값의 간격 s와 영점 p는 식 {eq:actscale}, "
        "양자화 후 복원한 값은 식 {eq:actq}이다{jacob}. 활성값 범위는 학습 영상 1,024장을 통과시켜 정한다. 합성곱, "
        "배치 정규화, ReLU는 하나의 연산으로 병합되며, 추론은 CPU에서 실제 정수 연산으로 수행된다.",
    ),
    E_("actscale"),
    E_("actq"),
    (S, "5. 확신도 판독 방식"),
    (
        P,
        "기본 판독(MSP)은 식 {eq:msp}와 같이 softmax 확률의 최댓값을 쓴다. 온도 보정(MSP+TS)은 식 {eq:ts}와 같이 "
        "보정용 데이터의 음의 로그 가능도가 최소가 되는 온도를 구하여 적용한다{guo}.",
    ),
    E_("msp"),
    E_("ts"),
    (
        P,
        "표준화 판독(Std.)은 학습 때와 같이 표준화한 로짓에서 식 {eq:std}로 확신도를 구한다. τ는 보정용 데이터에서 "
        "같은 기준으로 정한다. 온도와 τ는 평가하는 모델마다 그 모델의 보정용 데이터에서 다시 정한다.",
    ),
    E_("std"),
    (
        P,
        "식 {eq:zop}의 σ를 노름으로 쓰면 식 {eq:norm2}가 성립하며, τ'은 τ를 (C−1)의 제곱근으로 나눈 값이다. 즉 "
        "표준화 판독은 중심화한 로짓을 2-노름으로 나누는 정규화이며, 노름의 차수 p를 보정용 데이터에서 고르는 "
        "MaxLogit-pNorm{cattelan}에서 p=2인 경우와 가까운 형태이다.",
    ),
    E_("norm2"),
    (
        P,
        "양자화 후의 로짓을 크기 a, 이동 b, 나머지 오차 e로 나누면 식 {eq:inv}로부터 식 {eq:affine}을 얻는다. 따라서 "
        "표준화 판독은 a와 b의 영향을 받지 않고, a만큼 줄어든 나머지 오차에만 영향을 받는다. softmax는 모든 로짓에 같은 "
        "값을 더해도 변하지 않으므로 MSP도 b에는 영향을 받지 않지만 a에는 민감하다. 온도 보정은 모든 샘플에 같은 온도를 "
        "적용하므로 a가 샘플마다 다르면 이를 함께 제거하지 못하는 반면, 표준화 판독은 샘플마다 a를 제거한다.",
    ),
    E_("affine"),
    (S, "6. 협력 추론과 전송 규칙"),
    (
        P,
        "기기의 모델 m이 낸 확신도가 임계값 t보다 낮으면 기기는 입력을 서버로 보낸다. 입력이 N개일 때 전송 비율은 "
        "식 {eq:ratio}, 시스템 정확도는 식 {eq:sysacc}이다. h는 예측이 맞으면 1, 틀리면 0이고, 위 첨자 T는 서버의 "
        "교사를 뜻한다.",
    ),
    E_("ratio"),
    E_("sysacc"),
    (
        P,
        "운영자는 통신 예산에 맞추어 전송 비율 r*을 정하고, 임계값은 식 {eq:quantile}과 같이 평가 대상 모델의 보정용 "
        "데이터 확신도의 분위수로 정한다. 이를 임계값 재설정이라 한다. 재설정에서는 확신도의 순서만 전송 대상을 "
        "정하므로, 시스템 정확도는 보정 오차가 아니라 학생의 정확도와 정답 구분력을 반영한다.",
    ),
    E_("quantile"),
    (
        P,
        "기기에 모델을 다시 배포할 때마다 임계값을 다시 정하기 어렵다면, 32비트 모델에서 정한 판독 매개변수와 임계값을 "
        "양자화 모델에 그대로 쓸 수 있다. 이를 임계값 재사용이라 하고, 이때 양자화 모델 q의 실제 전송 비율이 목표에서 "
        "벗어난 정도를 식 {eq:dev}의 편차 δ로 나타낸다. δ가 양수이면 통신 예산보다 많은 입력을 서버로 보낸 것이다.",
    ),
    E_("dev"),
    (S, "7. 가설과 분석 절차"),
    (
        P,
        "확신도와 정확도의 차이는 식 {eq:gap}의 G로 나타낸다. c는 확신도이며, G가 양수이면 과신, 음수이면 과소 확신을 "
        "뜻한다. 온도 보정 대비 표준화 판독의 보정 이득은 식 {eq:adv}로 나타내며, 양수이면 표준화 판독의 ECE가 더 작다.",
    ),
    E_("gap"),
    E_("adv"),
    (P, "(H1) 32비트에서 Z-score KD 학생의 G와 ECE는 대조 학생과 다르다. 차이의 방향은 미리 가정하지 않는다."),
    (P, "(H2) α가 같을 때 Z-score KD 학생의 로짓 표준편차는 대조 학생보다 작다."),
    (P, "(H3) 양자화는 학생의 G를 바꾸며, 비트가 낮을수록 그 변화가 크다."),
    (P, "(H4) 식 {eq:adv}의 이득은 Z-score KD 학생에서 대조 학생보다 크며, 이 관계는 양자화 후에도 유지된다."),
    (
        P,
        "모든 결과는 3개의 난수 초기값(seed)으로 얻는다. 세 seed에서 차이의 방향이 모두 같고 평균 차이가 seed 간 "
        "표준편차보다 크면 가설이 지지된 것으로 판정한다. H4가 지지되지 않으면 표준화 판독의 효과는 Z-score KD와 무관한 "
        "일반적 성질로 해석한다. α를 바꾸어 식 {eq:grad}의 비례 관계를 직접 확인하는 실험은 본 논문의 범위에서 제외한다.",
    ),
    (
        P,
        "분석 절차는 다음과 같다. 먼저 두 학생의 32비트 정확도, 확신도, 로짓 크기를 측정한다(H1, H2). 다음으로 각 학생을 "
        "W8, W6, W4, W3, INT8로 양자화하여 같은 지표를 다시 측정한다(H3). 마지막으로 판독 방식별 보정을 비교하고(H4), "
        "임계값 재설정과 재사용에서 시스템 정확도와 전송 비율 편차를 평가한다.",
    ),
    (H, "Ⅳ. 실험 결과 및 고찰"),
    (S, "1. 데이터셋 및 실험 환경"),
    (
        P,
        "본 논문은 CIFAR-100 데이터셋으로 분석을 수행하였다{kriz}. CIFAR-100은 100개 클래스의 32×32 컬러 영상으로 "
        "구성되며, 학습 영상 50,000장과 시험 영상 10,000장을 포함한다. 교사로는 ResNet 계열{he}의 ResNet32x4를, "
        "학생으로는 ResNet8x4를 사용하였다.",
    ),
    (
        P,
        "비교 모델은 Z-score 증류 모델(Z-KD)과 표준화만 제거한 대조 모델(KD w/o std.)이다. 두 모델은 손실 가중치와 "
        "온도가 같고 표준화 여부만 다르므로, 두 모델의 차이는 표준화의 효과로 해석할 수 있다. 증류하지 않은 모델과 "
        "표준 증류 모델 대비 Z-KD의 정확도 향상은 원 논문에서 보고되었으므로{sun} 본 논문에서는 다시 비교하지 않는다. "
        "학습과 양자화 설정은 {tab:settings}와 같다.",
    ),
    CT("settings", "Experimental settings", "실험 설정", TAB_SETTINGS_ROWS, [1750, 2672]),
    (
        P,
        "시험 영상 10,000장 중 고정된 5,000장은 온도와 τ, 임계값을 정하는 보정용 데이터로 쓰고, 나머지 5,000장에서 "
        "확신도, 보정, 전송 지표를 평가하였다. 정확도는 10,000장 전체에서 측정하였다. 모든 모델은 3개의 seed로 "
        "학습하였고, 평가에는 마지막 epoch의 가중치를 사용하였다. 표와 그림의 값은 세 seed의 평균이며 그림의 오차 막대는 "
        "seed 간 표준편차이다.",
    ),
    PT(
        "{tab:size}는 교사와 학생 모델의 크기, 연산량, CPU 추론 지연 시간이다. 지연 시간은 배치 크기 1에서 50회 "
        "예열한 뒤 300회 측정한 중앙값이다. 학생은 교사보다 파라미터가 [[pr]]배, 곱셈-덧셈 연산(MAC)이 [[mr]]배 적다. "
        "INT8 학생의 저장 크기는 32비트 학생의 [[sz]]%이고, 단일 스레드 지연 시간은 32비트 학생보다 [[sp]]배, 교사보다 "
        "[[tsp]]배 짧았다. 이 지연 시간은 서버 CPU에서 측정한 상대 비교값이며 실제 IoT 기기의 측정값이 아니다.",
    ),
    CT(
        "size",
        "Size, computation, and CPU latency of the teacher and student",
        "교사와 학생 모델의 크기, 연산량, CPU 지연 시간",
        TAB_SIZE_ROWS,
        [1500, 974, 974, 974],
    ),
    (S, "2. 성능 평가 지표"),
    (
        P,
        "분류 성능은 Top-1 정확도로 평가하였다. 확신도와 정확도의 차이는 식 {eq:gap}의 G로, 보정 정도는 식 {eq:ece}의 "
        "기대 보정 오차(ECE)로 측정하였다{guo}. 확신도를 15개 구간으로 나누고, Bₘ은 구간 m의 표본 집합, aₘ과 cₘ은 그 "
        "구간의 정확도와 평균 확신도이다.",
    ),
    E_("ece"),
    (
        P,
        "ECE만으로는 맞은 예측과 틀린 예측이 얼마나 잘 구분되는지 알 수 없으므로{zhu}, 식 {eq:auroc}의 AUROC를 함께 "
        "보고한다. 협력 추론의 성능은 식 {eq:sysacc}의 시스템 정확도와 식 {eq:dev}의 전송 비율 편차로 평가하였다.",
    ),
    E_("auroc"),
    (S, "3. 32비트 학생의 확신도"),
    PT(
        "{tab:fp32}는 32비트 모델의 결과이고, {fig:reliability}는 두 학생의 신뢰도 곡선과 모델별 G, 로짓 "
        "표준편차이다. Z-KD의 정확도는 [[zacc]]%로 대조 모델([[cacc]]%)보다 [[dacc]]%p 높았다. 그러나 평균 확신도는 "
        "[[zconf]]%에 불과하여 G가 [[zgap]]%p였고 ECE는 [[zece]]%에 이르렀다. {fig:reliability}(b)와 같이 표본의 "
        "[[zshare]]%가 확신도 0.1 미만 구간에 몰렸지만 그 구간의 정확도는 약 [[zbacc]]%였다. 반면 대조 모델의 G는 "
        "[[cgap]]%p로 교사([[tgap]]%p)와 같은 과신 방향이었다.",
    ),
    CT(
        "fp32",
        "Accuracy, mean confidence, G, ECE, AUROC, and logit std. of FP32 models",
        "32비트 모델의 정확도(%), 평균 확신도(%), G(%p), ECE(%), AUROC(%), 로짓 표준편차",
        TAB_FP32_ROWS,
        [1000, 560, 560, 640, 560, 640, 560],
    ),
    F(
        "reliability",
        "fig_reliability.png",
        "Reliability diagrams of FP32 students (MSP), the gap G, and the logit std. of each model",
        "32비트 학생의 신뢰도 곡선(MSP)과 모델별 G, 로짓 표준편차",
    ),
    PT(
        "Z-KD의 로짓 표준편차는 [[zstd]]로 대조 모델([[cstd]])의 약 [[ratio]]분의 1이었고, 교사([[tstd]])와도 크게 "
        "달랐다. 따라서 H1과 H2는 지지되며, H1의 방향은 과소 확신이다. 이 결과는 증류 항이 로짓 크기 방향으로 기울기를 "
        "주지 않아 작은 가중치의 정답 손실만 로짓을 키운다는 식 {eq:grad}의 분석과 일치한다. 반면 Z-KD의 AUROC는 "
        "[[zauroc]]%로 대조 모델([[cauroc]]%)보다 낮지 않았다. 즉 Z-KD는 맞은 예측과 틀린 예측의 순서는 잘 가르지만, "
        "학생이 스스로 정한 로짓 크기에서 나온 확신도의 값은 정확도와 맞지 않는다.",
    ),
    (S, "4. 양자화에 따른 정확도와 확신도"),
    PT(
        "{tab:quant}는 양자화 결과이다. W8과 W6에서는 두 모델 모두 정확도 감소가 각각 [[w8max]]%p, [[w6max]]%p "
        "이내였다. W4에서는 Z-KD가 [[zw4]]%p, 대조 모델이 [[cw4]]%p 낮아졌고, W3에서는 각각 [[zw3]]%p와 [[cw3]]%p로 "
        "크게 낮아졌다. 활성값까지 정수로 바꾼 INT8에서는 Z-KD가 [[zi8]]%p, 대조 모델이 [[ci8]]%p 낮아졌다. Z-KD는 모든 "
        "구성에서 대조 모델보다 정확도가 높았다.",
    ),
    CT(
        "quant",
        "Accuracy, ECE, and AUROC (%) of quantized models (mean of three seeds)",
        "양자화 모델의 정확도(%), ECE(%), AUROC(%) (3개 seed 평균)",
        TAB_QUANT_ROWS,
        [822, 1800, 1800],
    ),
    PT(
        "{fig:bits}는 32비트 대비 G의 변화이다. 두 모델 모두 비트가 낮을수록 G가 양의 방향으로 커졌다. 양자화로 "
        "정확도는 떨어지지만 확신도는 그만큼 낮아지지 않기 때문이다. W4에서 G의 변화는 Z-KD [[zgw4]]%p, 대조 모델 "
        "[[cgw4]]%p였고, W3에서는 각각 [[zgw3]]%p와 [[cgw3]]%p였다. INT8에서는 [[zgi8]]%p와 [[cgi8]]%p였다. "
        "따라서 H3은 지지된다.",
    ),
    F("bits", "fig_bits.png", "Change of G from FP32 by quantization setting", "양자화 구성에 따른 G의 변화(32비트 대비)"),
    PT(
        "Z-KD는 G가 음수이므로 양의 방향의 변화는 과소 확신이 줄어드는 것으로 나타났고, ECE도 [[zece]]%(FP32)에서 "
        "[[zecew3]]%(W3)로 감소하였다. 그러나 이는 보정이 좋아진 것이 아니라, 확신도가 [[zconfw3]]% 안팎에 머문 채 "
        "정확도가 떨어져 둘의 간격이 줄었기 때문이다. 따라서 ECE 하나만으로 양자화 전후의 신뢰도를 비교하면 잘못 판단할 "
        "수 있으며, G의 부호와 정확도를 함께 보아야 한다.",
    ),
    (S, "5. 판독 방식에 따른 보정"),
    PT(
        "{tab:readout}은 판독 매개변수를 각 모델의 보정용 데이터에서 다시 정한 뒤의 ECE이다. 32비트 Z-KD의 ECE는 "
        "MSP에서 [[zece]]%였으나 온도 보정으로 [[zts]]%, 표준화 판독으로 [[zstdr]]%까지 낮아졌다. W4에서는 각각 "
        "[[ztsw4]]%와 [[zstdw4]]%, INT8에서는 [[ztsi8]]%와 [[zstdi8]]%였다. 반면 대조 모델은 32비트에서 온도 보정이 "
        "[[cts]]%, 표준화 판독이 [[cstdr]]%로 온도 보정의 ECE가 더 작았다.",
    ),
    CT(
        "readout",
        "ECE (%) by readout after re-fitting and the gain Δ_ECE (%p)",
        "판독 매개변수를 다시 정한 뒤의 판독 방식별 ECE(%)와 이득 Δ_ECE(%p)",
        TAB_READOUT_ROWS,
        [1000, 620, 700, 760, 640, 702],
    ),
    PT(
        "{fig:readout}는 온도 보정 대비 표준화 판독의 ECE 이득이다. Z-KD의 이득은 모든 구성에서 [[zadvmin]]~"
        "[[zadvmax]]%p였고, 대조 모델에서는 [[cadvmin]]~[[cadvmax]]%p였다. 즉 표준화 판독의 이점은 학습에 표준화를 쓴 "
        "Z-KD에서 나타났고 양자화 후에도 유지되었으므로 H4는 지지된다. 하나의 온도를 모든 샘플에 쓰는 온도 보정은 "
        "샘플마다 다른 로짓 크기를 맞추지 못하지만, 표준화 판독은 식 {eq:affine}과 같이 샘플마다 크기와 이동을 제거하기 "
        "때문으로 해석된다.",
    ),
    F(
        "readout",
        "fig_readout.png",
        "ECE gain of the standardized readout over temperature scaling",
        "온도 보정 대비 표준화 판독의 ECE 이득",
    ),
    (S, "6. 전송 판단"),
    PT(
        "{fig:offload}는 모델마다 임계값을 재설정했을 때 전송 비율에 따른 시스템 정확도이며, 확신도는 MSP로 읽었다. "
        "서버의 교사 단독 정확도는 [[tacc]]%이다. 확신도가 낮은 입력부터 서버로 보내면 두 모델 모두 시스템 정확도가 "
        "빠르게 올랐다. {tab:offload}와 같이 r*=20%에서 Z-KD의 시스템 정확도는 32비트에서 [[zoff]]%, W4에서 "
        "[[zoffw4]]%, INT8에서 [[zoffi8]]%로, 대조 모델(32비트 [[coff]]%, W4 [[coffw4]]%)보다 높았다. 이 방식에서는 "
        "확신도의 순서만 전송 대상을 정하므로, 보정 오차가 큰 Z-KD도 정답 구분력이 높으면 전송 판단에 유용하다.",
    ),
    F(
        "offload",
        "fig_offload.png",
        "System accuracy by offloading ratio (thresholds re-fitted per model, MSP)",
        "전송 비율에 따른 시스템 정확도(모델별 임계값 재설정, MSP)",
    ),
    CT(
        "offload",
        "System accuracy (%) with thresholds re-fitted per model (MSP, r*=20%)",
        "모델별로 임계값을 재설정한 경우의 시스템 정확도(%) (MSP, r*=20%)",
        TAB_OFFLOAD_ROWS,
        [1122, 550, 550, 550, 550, 550, 550],
    ),
    PT(
        "{tab:reuse}는 32비트에서 정한 판독 매개변수와 임계값을 양자화 모델에 재사용했을 때의 전송 비율 편차이다. "
        "W4에서 Z-KD의 편차는 MSP [[zrmsp]]%p, 온도 보정 [[zrts]]%p, 표준화 판독 [[zrstd]]%p였다. 대조 모델에서는 "
        "온도 보정 [[crts]]%p, 표준화 판독 [[crstd]]%p로 판독 방식에 따른 차이가 작았다. 즉 Z-KD를 양자화하여 다시 "
        "배포할 때 임계값을 재설정할 수 없다면, 표준화 판독이 통신 예산을 지키는 데 유리하다.",
    ),
    CT(
        "reuse",
        "Offloading ratio deviation δ (%p) with the reused FP32 threshold (r*=20%)",
        "32비트 임계값을 재사용한 경우의 전송 비율 편차 δ(%p) (r*=20%)",
        TAB_REUSE_ROWS,
        [1000, 900, 840, 840, 842],
    ),
    (S, "7. 종합 고찰"),
    (
        P,
        "실험 결과를 종합하면, Z-score 증류 학생은 32비트와 양자화 구성 모두에서 대조 학생보다 정확도가 높았지만, "
        "학생이 스스로 정한 로짓 크기에서 나온 softmax 확신도는 정확도보다 크게 낮았다. 양자화는 두 학생의 G를 양의 "
        "방향으로 바꾸었고 그 변화는 비트가 낮을수록 컸다. 학습 때와 같이 로짓을 표준화하여 확신도를 읽으면 Z-score 증류 "
        "학생의 보정 오차는 양자화 후에도 낮게 유지되었다.",
    ),
    (
        P,
        "이로부터 다음과 같은 배포 지침을 얻을 수 있다. 첫째, Z-score 증류 학생의 softmax 값을 그대로 정답 확률로 "
        "해석하면 안 된다. 둘째, 확신도를 확률로 해석하거나 32비트에서 정한 임계값을 재사용해야 하는 경우에는 학습 때와 "
        "같이 표준화한 로짓에서 확신도를 읽는 것이 온도 보정보다 유리하다. 셋째, 압축 후 신뢰도를 점검할 때는 ECE만 보지 "
        "말고 G의 부호, 정확도, AUROC를 함께 확인해야 한다. 반대로 운영자가 모델마다 임계값을 재설정한다면 전송 대상은 "
        "확신도의 순서로만 정해지므로, 보정 상태와 관계없이 Z-score 증류 학생의 높은 정확도를 활용할 수 있다.",
    ),
    (
        P,
        "다만 본 논문은 교사-학생 한 쌍과 CIFAR-100 한 데이터셋으로 분석하였으므로, 다른 구조와 데이터셋에서 같은 "
        "크기의 효과가 나타나는지는 추가 검증이 필요하다. 가설의 판정은 3개의 seed에 기반하므로 통계적 유의성 검정을 "
        "대신하지 않는다. 정답 손실 가중치 α와 base temperature를 바꾸는 실험, 활성값을 4비트 이하로 줄이는 양자화와 "
        "양자화 인식 학습은 수행하지 않았으며, 가중치 감쇠가 로짓 크기에 주는 영향은 수식으로만 다루었다. 보정용 데이터는 "
        "시험 데이터에서 분리하였다. 지연 시간은 서버 CPU에서 측정하였고, 서버 모델은 항상 사용할 수 있다고 "
        "가정하였으며, 무선 채널의 손실과 지연, 실제 기기의 에너지 소비는 측정하지 않았다.",
    ),
    (H, "Ⅴ. 결   론"),
    (
        P,
        "본 논문은 Z-score 로짓 표준화 지식 증류의 손실이 학생 로짓의 크기와 이동을 제약하지 않는다는 성질에서 출발하여, "
        "교사가 로짓 크기를 정해 주지 않을 때 학생이 스스로 정한 확신도를 신뢰할 수 있는지, 그 신뢰가 양자화 뒤에도 "
        "유지되는지를 분석하였다. 먼저 로짓 크기 방향의 기울기가 정답 손실에서만 나온다는 것을 수식으로 보였고, 이어서 "
        "표준화 여부만 다른 두 학생을 가중치 PTQ와 정수 연산 INT8로 양자화하며 확신도, 보정, 전송 판단을 평가하였다.",
    ),
    PT(
        "CIFAR-100 실험에서 Z-score 증류 학생은 [[zacc]]%의 정확도로 대조 학생보다 [[dacc]]%p 높았지만, 평균 "
        "확신도가 [[zconf]]%인 심한 과소 확신을 보였고 로짓 표준편차는 대조 학생의 약 [[ratio]]분의 1이었다. 이 결과는 "
        "로짓 크기가 정답 손실에 의해 정해진다는 분석과 일치한다.",
    ),
    PT(
        "양자화는 비트가 낮을수록 확신도와 정확도의 차이를 크게 바꾸었다. 학습 때와 같이 로짓을 표준화하여 확신도를 "
        "읽으면 Z-score 증류 학생의 ECE는 32비트에서 [[zstdr]]%로 온도 보정([[zts]]%)보다 낮았고, 이 이득은 양자화 "
        "후에도 유지되었다. 또한 32비트 임계값을 재사용할 때 표준화 판독은 전송 비율 편차를 줄였다. 따라서 Z-score 증류 "
        "학생을 압축하여 협력 추론에 사용할 때는 표준화한 로짓에서 확신도를 읽고, 압축 후 확신도와 정확도의 차이를 다시 "
        "확인하는 것이 바람직하다.",
    ),
    (
        P,
        "향후 연구에서는 (1) 다른 데이터셋과 교사-학생 구조에서 같은 효과가 나타나는지 검증하고, (2) 정답 손실 가중치를 "
        "바꾸어 로짓 크기의 결정 요인을 실험으로 분리하며, (3) 활성값 저비트 양자화와 양자화 인식 학습으로 분석을 "
        "넓히고, (4) 실제 IoT 기기에서 추론 지연, 에너지 소비, 무선 채널을 포함한 협력 추론 환경을 평가할 계획이다.",
    ),
]

AUTHORS = [  # Korean name, English name
    ("장 현 석", "Hyeonseok Jang"),
    ("이 서 영", "Seoyoung Lee"),
    ("강 지 수", "Jisu Kang"),
]
AFFIL = (
    "* Undergraduate Student, Dept. of Computer Engineering, Hanbat National University"
)
# The e-mail is kept out of the public repository: set IKEEE_CORRESP_EMAIL when building the submission copy.
_MAIL = os.environ.get("IKEEE_CORRESP_EMAIL", "")
CORRESP = "Hyeonseok Jang(E-mail：%s)" % _MAIL if _MAIL else "Hyeonseok Jang"
BIOS = [
    (
        "Hyeonseok Jang",
        "2022~Present：BS student, Dept. of Computer Engineering, Hanbat National University.",
    ),
    (
        "Seoyoung Lee",
        "2024~Present：BS student, Dept. of Computer Engineering, Hanbat National University.",
    ),
    (
        "Jisu Kang",
        "2024~Present：BS student, Dept. of Computer Engineering, Hanbat National University.",
    ),
]
