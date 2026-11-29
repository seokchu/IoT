# Build draft v1 into a COPY of the KICS template. The original file is only read.
# Text markup: [[...]] = highlighted (assumed result or TBD), {key} = citation.
import copy
import re
import zipfile
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "논문투고양식.docx"
OUT = ROOT / "paper" / "build" / "draft_v1.docx"
FIG1 = ROOT / "figures" / "fig_system.png"

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
}


def q(tag):
    p, t = tag.split(":")
    return "{%s}%s" % (NS[p], t)


def el(tag, attrs=None, *children, text=None):
    e = etree.Element(q(tag))
    for k, v in (attrs or {}).items():
        e.set(q(k) if ":" in k else k, str(v))
    for c in children:
        e.append(c)
    if text is not None:
        e.text = text
    return e


zin = zipfile.ZipFile(SRC)
doc = etree.fromstring(zin.read("word/document.xml"))
assert "m" in doc.nsmap, "math namespace missing in template root"
body = doc.find(q("w:body"))
T = list(body)  # template body elements by index
cell = T[0].find(q("w:tr")).find(q("w:tc"))
title_ps = cell.findall(q("w:p"))


# ---------------------------------------------------------------- run helpers
def base_rpr(p, pick=0):
    """rPr of the pick-th text run of a template paragraph (without highlight)."""
    runs = [r for r in p.findall(q("w:r")) if r.find(q("w:t")) is not None]
    return copy.deepcopy(runs[pick].find(q("w:rPr")))


RPR_ORDER = [
    "rStyle",
    "rFonts",
    "b",
    "bCs",
    "i",
    "iCs",
    "color",
    "spacing",
    "w",
    "kern",
    "sz",
    "szCs",
    "highlight",
    "shd",
    "vertAlign",
    "lang",
    "ligatures",
]


def rpr_with(rpr, hl=False, sup=False, italic=False):
    r = copy.deepcopy(rpr)
    add = []
    if hl:
        add.append(el("w:highlight", {"w:val": "yellow"}))
    if sup:
        add.append(el("w:vertAlign", {"w:val": "superscript"}))
    if italic:
        add += [el("w:i"), el("w:iCs")]
    r.extend(add)
    kids = sorted(
        r,
        key=lambda c: (
            RPR_ORDER.index(etree.QName(c).localname)
            if etree.QName(c).localname in RPR_ORDER
            else len(RPR_ORDER)
        ),
    )
    for c in list(r):
        r.remove(c)
    r.extend(kids)
    return r


def run(text, rpr, **kw):
    r = el("w:r", None, rpr_with(rpr, **kw))
    for i, part in enumerate(text.split("\t")):
        if i:
            r.append(el("w:tab"))
        if part:
            t = el("w:t", text=part)
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            r.append(t)
    return r


CITES = []  # keys in order of first appearance


def runs_from(text, rpr, italic=False):
    """Parse [[highlight]] and {cite} markup into runs."""
    out, hl = [], False
    for tok in re.split(r"(\[\[|\]\]|\{[a-z,]+\})", text):
        if tok == "[[":
            hl = True
        elif tok == "]]":
            hl = False
        elif tok.startswith("{"):
            nums = []
            for k in tok[1:-1].split(","):
                if k not in CITES:
                    CITES.append(k)
                nums.append(CITES.index(k) + 1)
            out.append(run("[%s]" % ",".join(map(str, sorted(nums))), rpr, sup=True))
        elif tok:
            out.append(run(tok, rpr, hl=hl, italic=italic))
    return out


def para_like(tpl, text=None, rpr=None, keep_ppr=True):
    p = el("w:p")
    ppr = tpl.find(q("w:pPr"))
    if keep_ppr and ppr is not None:
        p.append(copy.deepcopy(ppr))
    if text is not None:
        p.extend(runs_from(text, rpr))
    return p


def set_runs(p, runs):
    for c in list(p):
        if c.tag != q("w:pPr"):
            p.remove(c)
    p.extend(runs)


# ---------------------------------------------------------------- templates
BODY_P, BODY_R = T[23], base_rpr(T[23])  # body text
BLANK = T[24]  # empty spacer paragraph
SUB_P, SUB_R = T[22], base_rpr(T[22])  # 1.1 subsection
CAP_KO, CAP_EN = T[11], T[12]  # figure captions
TCAP_KO, TCAP_EN = T[37], T[38]  # table captions
EQ_P = T[32]
REF_P, REF_R = T[47], base_rpr(T[47])
CELL_TPL = T[39].find(q("w:tr")).find(q("w:tc"))


def body_p(text):
    return para_like(BODY_P, text, BODY_R)


def blank():
    p = copy.deepcopy(BLANK)
    set_runs(p, [])
    return p


def sub(text):
    return para_like(SUB_P, text, SUB_R)


# ---------------------------------------------------------------- equations
def mrun(text):
    rpr = el(
        "w:rPr",
        None,
        el("w:rFonts", {"w:ascii": "Cambria Math", "w:hAnsi": "Cambria Math"}),
        el("w:sz", {"w:val": "20"}),
        el("w:szCs", {"w:val": "20"}),
    )
    t = el("m:t", text=text)
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return el("m:r", None, rpr, t)


def omath(spec):
    """'x_{sub} y^{sup}' -> OMML. Linear only, so it fits the template line height."""
    m = el("m:oMath")
    pos = 0
    for mt in re.finditer(r"([A-Za-z]+|[^\sA-Za-z_^(){}+\-=,·|/<≥>\[\]])([_^])\{([^}]*)\}", spec):
        if mt.start() > pos:
            m.append(mrun(spec[pos : mt.start()]))
        kind, script = (
            ("m:sSub", "m:sub") if mt.group(2) == "_" else ("m:sSup", "m:sup")
        )
        m.append(
            el(
                kind,
                None,
                el("m:e", None, mrun(mt.group(1))),
                el(script, None, mrun(mt.group(3))),
            )
        )
        pos = mt.end()
    if pos < len(spec):
        m.append(mrun(spec[pos:]))
    return m


EQ_NO = [0]
COL_W = 4422  # column width in twips: (11906 - 2*1247 - 568) / 2


def equation(spec):
    EQ_NO[0] += 1
    p = copy.deepcopy(EQ_P)
    ppr = p.find(q("w:pPr"))
    for tag in ("w:jc", "w:ind", "w:tabs"):
        for e in ppr.findall(q(tag)):
            ppr.remove(e)
    tabs = el("w:tabs", None, el("w:tab", {"w:val": "right", "w:pos": COL_W - 20}))
    ppr.find(q("w:spacing")).addprevious(tabs)
    ppr.find(q("w:spacing")).addnext(el("w:jc", {"w:val": "left"}))
    set_runs(p, [omath(spec), run("\t(%d)" % EQ_NO[0], base_rpr(EQ_P))])
    return p


# ---------------------------------------------------------------- captions
def caption(tpl, label, text):
    """Keep the template's label run style (고딕) and title run style (명조)."""
    p = para_like(tpl)
    runs = [r for r in tpl.findall(q("w:r")) if r.find(q("w:t")) is not None]
    label_rpr = copy.deepcopy(runs[0].find(q("w:rPr")))
    text_rpr = copy.deepcopy(runs[-1].find(q("w:rPr")))
    set_runs(p, [run(label, label_rpr), run(text, text_rpr)])
    assert not text.rstrip().endswith("."), "caption must not end with a period"
    return p


FIG_NO, TAB_NO = [0], [0]


def figure(fig_par, ko, en):
    """Figure first, caption (Korean, English) below it."""
    FIG_NO[0] += 1
    n = FIG_NO[0]
    return [
        fig_par,
        caption(CAP_KO, "그림\t%d.\t" % n, ko),
        caption(CAP_EN, "Fig.\t%d.\t" % n, en),
        blank(),
    ]


def table(ko, en, rows, widths, hl_cells=()):
    """Caption (Korean, English) above the table; cell format copied from the template table."""
    TAB_NO[0] += 1
    n = TAB_NO[0]
    assert sum(widths) <= COL_W
    tbl = el("w:tbl")
    tblpr = copy.deepcopy(T[39].find(q("w:tblPr")))
    tbl.append(tblpr)
    tbl.append(el("w:tblGrid", None, *[el("w:gridCol", {"w:w": w}) for w in widths]))
    cell_rpr = copy.deepcopy(CELL_TPL.find(q("w:p")).find(q("w:pPr")).find(q("w:rPr")))
    for ri, row in enumerate(rows):
        tr = el("w:tr", None, el("w:trPr", None, el("w:cantSplit")))
        for ci, (val, w) in enumerate(zip(row, widths)):
            if val is None:
                continue
            span = 1
            while ci + span < len(row) and row[ci + span] is None:
                span += 1
            w = sum(widths[ci : ci + span])
            tc = el("w:tc")
            tcpr = copy.deepcopy(CELL_TPL.find(q("w:tcPr")))
            tcpr.find(q("w:tcW")).set(q("w:w"), str(w))
            if span > 1:
                tcpr.find(q("w:tcW")).addnext(el("w:gridSpan", {"w:val": span}))
            tc.append(tcpr)
            p = para_like(CELL_TPL.find(q("w:p")))
            if ri < len(rows) - 1:  # keep the table on one column
                ppr = p.find(q("w:pPr"))
                ppr.find(q("w:pStyle")).addnext(el("w:keepNext"))
            hl = (ri, ci) in hl_cells or val == "–"
            p.extend(runs_from("[[%s]]" % val if hl else val, cell_rpr))
            tc.append(p)
            tr.append(tc)
        tbl.append(tr)
    ko_p = caption(TCAP_KO, "표 %d. " % n, ko)
    en_p = caption(TCAP_EN, "Table %d. " % n, en)
    for p in (ko_p, en_p):
        p.find(q("w:pPr")).insert(1, el("w:keepNext"))
    return [ko_p, en_p, tbl, blank()]


# ---------------------------------------------------------------- figure boxes
def placeholder_fig(box_par, text, new_id):
    """Reuse the template's figure box and write English text inside it."""
    p = copy.deepcopy(box_par)
    for txbx in p.iter(q("w:txbxContent")):
        for c in list(txbx):
            txbx.remove(c)
        rpr = el(
            "w:rPr",
            None,
            el(
                "w:rFonts", {"w:ascii": "Times New Roman", "w:hAnsi": "Times New Roman"}
            ),
            el("w:sz", {"w:val": "18"}),
            el("w:szCs", {"w:val": "18"}),
        )
        for line in ["", "", "", text]:
            ppr = el("w:pPr", None, el("w:jc", {"w:val": "center"}))
            tp = el("w:p", None, ppr)
            if line:
                tp.append(run(line, rpr, hl=True))
            txbx.append(tp)
    for dp in p.iter(q("wp:docPr")):
        dp.set("id", str(new_id))
    # the same template box is copied twice: keep its drawing ids unique
    for e in p.iter():
        for k in list(e.attrib):
            name = k.split("}")[-1]
            if name in ("anchorId", "editId"):
                e.set(k, "%08X" % (0x1A000000 + new_id * 16 + len(name)))
            elif name == "spid":
                e.set(k, "_x0000_s%d" % (2000 + new_id))
        if e.tag == "{urn:schemas-microsoft-com:vml}shape":
            e.set("id", "FigureBox%d" % new_id)
    return p


def picture_fig(box_par, rid):
    """Inline picture with the same size and 0.75 pt black border as the template box."""
    ext = next(box_par.iter(q("wp:extent")))
    cx, cy = ext.get("cx"), ext.get("cy")
    pic = el(
        "pic:pic",
        None,
        el(
            "pic:nvPicPr",
            None,
            el("pic:cNvPr", {"id": "0", "name": "fig_system.png"}),
            el("pic:cNvPicPr"),
        ),
        el(
            "pic:blipFill",
            None,
            el("a:blip", {"r:embed": rid}),
            el("a:stretch", None, el("a:fillRect")),
        ),
        el(
            "pic:spPr",
            None,
            el(
                "a:xfrm",
                None,
                el("a:off", {"x": "0", "y": "0"}),
                el("a:ext", {"cx": cx, "cy": cy}),
            ),
            el("a:prstGeom", {"prst": "rect"}, el("a:avLst")),
            el(
                "a:ln",
                {"w": "9525"},
                el("a:solidFill", None, el("a:srgbClr", {"val": "000000"})),
            ),
        ),
    )
    inline = el(
        "wp:inline",
        {"distT": "0", "distB": "0", "distL": "0", "distR": "0"},
        el("wp:extent", {"cx": cx, "cy": cy}),
        el("wp:effectExtent", {"l": "0", "t": "0", "r": "10160", "b": "19685"}),
        el("wp:docPr", {"id": "101", "name": "Figure 1"}),
        el("a:graphic", None, el("a:graphicData", {"uri": NS["pic"]}, pic)),
    )
    p = para_like(box_par)
    p.append(el("w:r", None, el("w:drawing", None, inline)))
    p.find(q("w:pPr")).insert(1, el("w:keepNext"))
    return p


# ================================================================ CONTENT
TITLE_KO = (
    "Z-score 로짓 표준화 증류 모델의 양자화 후 신뢰도 보정과 협력 추론 전송 판단 분석"
)
TITLE_EN = (
    "(Calibration and Offloading Decisions of Quantized Students Distilled "
    "with Z-score Logit Standardization)"
)

ABS_KO = (
    "협력 추론은 말단 기기의 작은 모델이 확신하지 못하는 입력만 서버로 보내는 방식이다. Z-score 로짓 표준화 "
    "지식 증류는 학생 모델의 정확도를 높이기 위해 제안되었으나, 증류 손실이 학생 로짓의 크기를 제약하지 않는다. "
    "본 논문은 이 학생 모델을 8비트와 4비트로 양자화할 때 확신도의 보정과 서버 전송 판단이 어떻게 달라지는지 "
    "분석한다. 또한 학습 때와 같이 로짓을 표준화한 뒤 확신도를 읽는 방식을 비교한다. "
    "[[CIFAR-100 실험 결과, 32비트에서 정한 전송 임계값을 양자화 모델에 그대로 적용하면 전송 비율이 목표에서 "
    "벗어났고 4비트에서 그 정도가 더 컸다. 표준화 판독은 온도 보정보다 이 편차를 줄였으며, 그 이득은 Z-score "
    "증류 학생에서 가장 컸다.]]"
)

ABS_EN = (
    "In collaborative inference, a small on-device model sends only low-confidence inputs to a server. "
    "Z-score logit standardization was proposed to improve knowledge distillation, but its distillation loss "
    "does not constrain the scale of the student logits. This paper analyzes how confidence calibration and "
    "offloading decisions change when such a student is quantized to 8 and 4 bits. We also compare a readout "
    "that standardizes the logits before computing confidence, as in training. "
    "[[Experiments on CIFAR-100 show that reusing the full-precision threshold on a quantized model shifts the "
    "offloading ratio away from its target, more strongly at 4 bits. The standardized readout reduces this "
    "deviation more than temperature scaling, with the largest gain for the Z-score-distilled student.]]"
)

KEY_KO = "지식 증류, 로짓 표준화, 양자화, 신뢰도 보정, 협력 추론"
KEY_EN = "Knowledge Distillation, Logit Standardization, Quantization, Confidence Calibration, Collaborative Inference"


def build_body():
    B = []
    # Ⅰ
    B += [T[4]]
    B += [
        body_p(
            "사물인터넷(IoT) 말단 기기에서 신경망 추론을 직접 수행하면 응답 지연과 데이터 전송량을 줄일 수 있다. "
            "그러나 말단 기기는 메모리와 연산 자원이 제한되므로 모델 경량화가 필요하다{survey}. 지식 증류는 큰 교사 "
            "모델의 출력을 이용해 작은 학생 모델을 학습하는 방법이고{hinton}, 양자화는 가중치와 활성값을 적은 비트의 "
            "정수로 표현하는 방법이다{jacob}."
        )
    ]
    B += [
        body_p(
            "작은 모델의 정확도 한계는 협력 추론으로 보완할 수 있다. 협력 추론에서는 기기의 모델이 확신도가 낮은 입력만 "
            "엣지 서버의 큰 모델로 보낸다{choi}. 따라서 확신도는 분류 결과와 함께 전송 여부를 정하는 값이다. 그런데 "
            "현대 신경망의 확신도는 실제 정확도와 어긋나기 쉽고{guo}, 이 어긋남은 전송 판단에 영향을 준다{pacheco}. "
            "양자화 비트가 낮아지면 보정이 더 나빠진다는 보고도 있다{kuang}."
        )
    ]
    B += [
        body_p(
            "Z-score 로짓 표준화 지식 증류는 교사와 학생의 로짓을 표준화한 뒤 비교하여 증류 성능을 높인다{sun}. 이때 "
            "증류 손실은 학생 로짓의 크기에 영향을 받지 않으므로, 확신도를 좌우하는 로짓 크기를 직접 정하지 않는다. 양자화와 "
            "증류를 결합한 연구는 있으나{qkd}, 저자들이 조사한 범위에서는 Z-score 증류 학생의 확신도를 양자화 전후로 "
            "분석하여 전송 판단과 연결한 연구를 확인하지 못하였다."
        )
    ]
    B += [
        body_p(
            "본 논문은 다음을 분석한다. 첫째, 정답 손실의 가중치를 조절하여 크기 불변성이 확신도에 미치는 영향을 "
            "확인한다. 둘째, 학습 후 양자화와 양자화 인식 학습에서 확신도의 보정과 정답 구분력을 측정한다. 셋째, 32비트에서 "
            "정한 전송 임계값을 양자화 모델에 재사용할 때의 편차를 측정하고, 로짓 표준화 판독이 이를 줄이는지 비교한다. "
            "표준화 판독은 기존의 로짓 정규화 확신도{cattelan}와 같은 계산이며, 본 논문은 이를 Z-score 증류 학생에 "
            "적용하는 근거와 효과를 다룬다."
        )
    ]
    B += [blank()]
    # Ⅱ
    B += [T[7]]
    B += [sub("2.1 Z-score 로짓 표준화 지식 증류")]
    B += [
        body_p(
            "학생과 교사의 로짓을 각각 zˢ, zᵗ라 하고 σ를 softmax 함수라 한다. Z-score 증류의 손실은 식 (1)과 같이 "
            "정답에 대한 교차 엔트로피와, 표준화한 로짓 사이의 KL 발산의 합이다{sun}. α와 β는 두 항의 가중치이고 τ는 "
            "base temperature이다."
        )
    ]
    B += [equation("L=αL_{CE}+βτ^{2}KL(P^{t}‖P^{s})")]
    B += [body_p("Pᵗ=σ(Z(zᵗ)/τ), Pˢ=σ(Z(zˢ)/τ)이며, Z(·)는 식 (2)와 같이 샘플마다 로짓의 평균을 빼고 표준편차로 나눈다.")]
    B += [equation("Z(z)=(z−mean(z))/std(z)")]
    B += [blank(), sub("2.2 크기 불변성과 가설")]
    B += [body_p("양수 a와 실수 b에 대해 식 (3)이 성립한다.")]
    B += [equation("Z(az+b)=Z(z),  a>0")]
    B += [
        body_p(
            "따라서 식 (1)의 증류 항은 학생 로짓에 a를 곱하거나 b를 더해도 값이 같고, a에 대한 기울기가 0이다. 여기까지는 "
            "수식에서 따라 나온다. 본 논문의 가설은 로짓의 크기가 주로 정답 손실과 가중치 감쇠로 정해져 학생의 확신도가 "
            "달라지고, 크기를 제거한 판독이 양자화에 따른 변화에 덜 민감하다는 것이다."
        )
    ]
    B += [blank(), sub("2.3 양자화")]
    B += [
        body_p(
            "값 x를 간격 s, 영점 p의 정수로 양자화한 뒤 복원한 값은 식 (4)와 같다{jacob}."
        )
    ]
    B += [equation("x̂=s(clip(⌊x/s⌉+p, q_{min}, q_{max})−p)")]
    B += [
        body_p(
            "학습 후 양자화(PTQ)는 학습이 끝난 모델에 양자화를 적용한다. 양자화 인식 학습(QAT)은 양자화 오차를 "
            "흉내 내며 미세 학습한다. 비트 구성은 가중치(w)와 활성값(a)의 비트 수에 따라 w8a8, w4a8, w4a4로 표기한다. "
            "가중치는 채널별 대칭(p=0), 활성값은 텐서별 비대칭 양자화를 쓰며 첫 층, 마지막 층, 출력 로짓은 8비트로 둔다."
        )
    ]
    B += [blank(), sub("2.4 확신도 판독 방식")]
    B += [
        body_p(
            "기본 판독(MSP)은 softmax 출력의 최댓값을 확신도 c로 쓴다. 온도 보정(MSP+TS)은 로짓을 상수 T로 나눈 뒤 "
            "같은 값을 구한다{guo}. T는 보정용 데이터에서 음의 로그 가능도가 최소가 되는 값이다. 표준화 판독(Std.)은 "
            "식 (5)와 같다."
        )
    ]
    B += [equation("c=max_{k} σ_{k}(Z(z)/τ)")]
    B += [
        body_p(
            "클래스 수를 C, 로짓의 평균을 μ, τ'=τ/√(C−1)이라 하면 식 (5)의 입력은 식 (6)과 같이 중심화한 2-노름 정규화로 쓸 수 있다. "
            "따라서 새로운 판독 방법이 아니라 로짓 p-노름 정규화{cattelan}의 한 경우이다. 비교를 위해 p를 보정용 "
            "데이터에서 고르는 MaxLogit-pNorm(pNorm)도 함께 평가한다{cattelan}."
        )
    ]
    B += [equation("Z(z)/τ=(z−μ)/(τ'‖z−μ‖_{2})")]
    B += [blank(), sub("2.5 협력 추론과 평가 지표")]
    B += [
        body_p(
            "그림 1은 전체 구성이다. 확신도가 임계값 t보다 낮은 입력은 교사 모델을 둔 서버로 보낸다. 전체 N개 입력에 "
            "대한 전송 비율 r과 시스템 정확도 A는 식 (7), (8)과 같다. hˢ와 hᵗ는 학생과 교사의 예측이 맞으면 1, "
            "틀리면 0이다."
        )
    ]
    B += figure(picture_fig(T[10], "rIdFig1"), "시스템 구성", "System overview")
    B += [equation("r(t)=(1/N)Σ_{i}1[c_{i}<t]")]
    B += [equation("A(t)=(1/N)Σ_{i}(h^{s}1[c_{i}≥t]+h^{t}1[c_{i}<t])")]
    B += [
        body_p(
            "임계값은 두 방식으로 정한다. 재설정은 평가 대상 모델의 보정용 데이터에서 목표 전송 비율 r*가 되는 t를 다시 "
            "구한다. 재사용은 32비트 모델에서 구한 t와 판독 설정을 양자화 모델에 그대로 적용하며, 편차 r−r*를 기록한다. "
            "보정 정도는 식 (9)의 기대 보정 오차(ECE)로 잰다{guo}. Bₘ은 확신도 구간 m에 속한 표본 집합이고, aₘ과 cₘ은 그 구간의 정확도와 평균 확신도이다."
        )
    ]
    B += [equation("ECE=Σ_{m}(|B_{m}|/N)|a_{m}−c_{m}|")]
    B += [
        body_p(
            "ECE만으로는 맞은 예측과 틀린 예측이 잘 갈리는지 알 수 없으므로{zhu}, 확신도로 둘을 구분하는 정도인 AUROC를 "
            "함께 보고한다."
        )
    ]
    B += [blank()]
    # Ⅲ
    B += [T[41]]
    B += [sub("3.1 실험 설정")]
    B += [
        body_p(
            "CIFAR-100{kriz}에서 ResNet 계열{he}의 ResNet32x4를 교사로, ResNet8x4를 학생으로 사용한다. 비교 모델은 "
            "증류 없음(Scratch), 표준 증류(KD), 표준화만 끈 대조군(KD w/o std.), Z-score 증류(Z-KD)이다. 학습 설정은 "
            "표 1과 같다. 시험 데이터 10,000장 중 5,000장은 온도, p, 임계값을 정하는 데 쓰고 나머지 5,000장에서 보정과 "
            "전송 지표를 평가한다. 정확도는 10,000장 전체에서 잰다. 또한 Z-KD 모델을 정답 손실만으로 미세 학습하여 "
            "QAT 중 증류의 영향을 분리한다. 학생 모델의 파라미터 수는 [[TBD]]개, 크기는 32비트에서 [[TBD]] KB, w4a8에서 "
            "[[TBD]] KB이고, 곱셈-덧셈 연산량은 [[TBD]]회로 교사의 [[TBD]]분의 1이다. 교사의 정확도는 [[TBD]]%이다. "
            "지연 시간과 에너지는 측정하지 않는다."
        )
    ]
    B += table(
        "실험 설정",
        "Experimental settings",
        [
            ["Item", "Setting"],
            ["Teacher / Student", "ResNet32x4 / ResNet8x4"],
            ["Epochs, batch size", "240, 64"],
            ["Optimizer", "SGD (momentum 0.9, decay 5e-4)"],
            ["Learning rate", "0.05, x0.1 at 150/180/210"],
            ["KD (CE, KD, T)", "0.1, 0.9, 4"],
            ["Z-KD (CE, KD, T)", "0.1, 9, 2"],
            ["KD w/o std. (CE, KD, T)", "0.1, 9, 2"],
            ["QAT", "30 epochs, lr 0.005, cosine"],
            ["Seeds", "3"],
        ],
        [1750, 2666],
        hl_cells={(8, 1)},
    )
    B += [sub("3.2 32비트 모델의 확신도")]
    B += [
        body_p(
            "표 2는 모델별 정확도, ECE, AUROC이다. [[Z-score 증류 학생은 정확도가 표준 증류보다 높았다. 평균 확신도는 "
            "표준화를 끈 대조군보다 (높게/낮게) 나타났고 ECE의 차이는 (TBD)%p였다.]] 그림 2는 정답 손실 가중치에 따른 "
            "로짓 표준편차와 평균 확신도이다. [[가중치를 0.1, 0.5, 1.0으로 올리면 두 값이 함께 증가하였다. 이는 "
            "증류 항이 정하지 않는 로짓 크기를 정답 손실이 정한다는 가설과 일치한다.]]"
        )
    ]
    B += figure(
        placeholder_fig(
            T[16], "Result pending: logit std. and mean confidence vs. CE weight", 102
        ),
        "정답 손실 가중치에 따른 로짓 표준편차와 평균 확신도",
        "Logit standard deviation and mean confidence by cross-entropy weight",
    )
    B += table(
        "모델별 정확도(%), ECE(%), AUROC (3개 seed 평균, FP32는 한 값)",
        "Top-1 accuracy (%), ECE (%), and AUROC (mean of three seeds)",
        [["Method", "Bits", "PTQ: Acc / ECE / AUROC", "QAT: Acc / ECE / AUROC"]]
        + [
            [m if b == "FP32" else "", b, "–", None if b == "FP32" else "–"]
            for m in ["Scratch", "KD", "KD w/o std.", "Z-KD"]
            for b in ["FP32", "w8a8", "w4a8", "w4a4"]
        ],
        [900, 520, 1498, 1498],
    )
    B += [
        body_p(
            "표 3은 Z-score 증류의 base temperature를 바꾼 결과이다. [[base temperature는 정확도에 영향을 주었으나 "
            "평균 확신도의 변화는 작았다.]]"
        )
    ]
    B += table(
        "Base temperature에 따른 Z-score 증류 학생 결과 (FP32)",
        "Results of the Z-KD student by base temperature (FP32)",
        [["Base temp.", "Top-1 (%)", "Mean conf.", "ECE (%)"]]
        + [[str(t), "–", "–", "–"] for t in (1, 2, 3, 4)],
        [1104, 1104, 1104, 1104],
    )
    B += [sub("3.3 양자화에 따른 변화")]
    B += [
        body_p(
            "[[w8a8에서는 모델 간 차이가 작았다. 4비트 구성에서는 PTQ의 정확도 감소와 ECE 증가가 컸고, QAT는 그 감소를 "
            "줄였다. 샘플마다 양자화 전후 로짓을 일차식으로 맞추면 변화의 (TBD)%가 크기와 이동으로 설명되었다. 이 부분은 "
            "표준화 판독에서 제거된다. 정답 손실만으로 미세 학습한 QAT와의 차이는 (TBD)였다.]]"
        )
    ]
    B += [blank(), sub("3.4 전송 판단")]
    B += [
        body_p(
            "표 4와 그림 3은 32비트의 임계값을 재사용했을 때의 결과이며 목표 전송 비율 r*는 0.2이다. [[전송 비율은 "
            "목표에서 벗어났고, 편차는 w4a8과 w4a4에서 w8a8보다 컸다. 표준화 판독의 편차는 MSP+TS보다 작았다. 이 감소 폭은 "
            "Z-score 증류 학생에서 표준 증류와 대조군보다 컸다. 임계값을 재설정하면 전송 비율은 목표에 맞았으나 시스템 "
            "정확도는 32비트보다 낮았다. r*를 0.1과 0.3으로 바꾸어도 같은 경향이 나타났다.]]"
        )
    ]
    cells = [["Method", "Readout", "w8a8", "w4a8", "w4a4"]]
    for m in ["KD", "KD w/o std.", "Z-KD"]:
        for i, ro in enumerate(["MSP", "MSP+TS", "Std.", "pNorm"]):
            cells.append([m if i == 0 else "", ro, "–", "–", "–"])
    B += table(
        "임계값 재사용 시 전송 비율 편차 / 시스템 정확도(%) (QAT, r*=0.2)",
        "Offloading ratio deviation / system accuracy (%) with the reused threshold (QAT, r*=0.2)",
        cells,
        [900, 780, 912, 912, 912],
    )
    B += figure(
        placeholder_fig(
            T[16],
            "Result pending: offloading ratio deviation by readout and bit setting",
            103,
        ),
        "판독 방식과 비트 구성에 따른 전송 비율 편차",
        "Offloading ratio deviation by readout and bit setting",
    )
    # Ⅳ
    B += [T[44]]
    B += [
        body_p(
            "본 논문은 Z-score 로짓 표준화 지식 증류의 증류 손실이 학생 로짓의 크기를 제약하지 않는다는 성질에서 "
            "출발하여, 이 학생을 양자화했을 때의 확신도와 서버 전송 판단을 분석하였다. [[실험 결과, 학생의 확신도 "
            "크기는 정답 손실 가중치에 따라 달라졌다. 32비트에서 정한 임계값은 양자화 후 그대로 쓰기 어려웠고, 로짓을 "
            "표준화해 읽으면 전송 비율의 편차가 줄었다. 따라서 Z-score 증류 모델을 협력 추론에 쓸 때는 표준화 판독을 "
            "사용하고 양자화 후 전송 비율을 확인하는 것이 바람직하다.]]"
        )
    ]
    B += [
        body_p(
            "본 연구는 CIFAR-100과 한 쌍의 교사-학생 모델에 한정된다. 양자화는 32비트 연산으로 흉내 낸 것이어서 지연 "
            "시간과 에너지를 다루지 않으며, 실제 기기와 무선 채널은 고려하지 않았다. 향후 다른 데이터셋과 모델, 실제 "
            "하드웨어에서 확인할 필요가 있다."
        )
    ]
    return B


# ref entries: list of (text, italic) segments
REFS = {
    "survey": [
        (
            "F. M. A. Khan, M. Hallaq, H. Abou-Zeid, O. Erak, O. Waqar, S. A. Hassan, O. Alhussein, and E. Hossain, "
            "“Model compression for sustainable AI in xG wireless networks: Recent advances, challenges, and future "
            "directions,” ",
            0,
        ),
        ("IEEE Commun. Surveys & Tuts.", 1),
        (
            ", vol. 28, pp. 5747-5791, 2026. (https://doi.org/10.1109/COMST.2026.3682638)",
            0,
        ),
    ],
    "hinton": [
        (
            "G. Hinton, O. Vinyals, and J. Dean, “Distilling the knowledge in a neural network,” in Proc. NIPS Deep "
            "Learning Workshop, 2014. (https://doi.org/10.48550/arXiv.1503.02531)",
            0,
        )
    ],
    "jacob": [
        (
            "B. Jacob, S. Kligys, B. Chen, M. Zhu, M. Tang, A. Howard, H. Adam, and D. Kalenichenko, “Quantization "
            "and training of neural networks for efficient integer-arithmetic-only inference,” in Proc. IEEE/CVF Conf. "
            "Comput. Vision and Pattern Recognit. (CVPR), pp. 2704-2713, Salt Lake City, UT, USA, Jun. 2018. "
            "(https://doi.org/10.1109/CVPR.2018.00286)",
            0,
        )
    ],
    "choi": [
        (
            "H.-H. Choi, “Collaborative inference method using optimal confidence thresholds in intelligent "
            "surveillance systems,” ",
            0,
        ),
        ("J. Korean Inst. Commun. Inf. Sci.", 1),
        (
            ", vol. 50, no. 2, pp. 253-256, Feb. 2025. (https://doi.org/10.7840/kics.2025.50.2.253)",
            0,
        ),
    ],
    "guo": [
        (
            "C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, “On calibration of modern neural networks,” in Proc. 34th "
            "Int. Conf. Mach. Learn. (ICML), pp. 1321-1330, Sydney, Australia, Aug. 2017. "
            "(https://proceedings.mlr.press/v70/guo17a.html)",
            0,
        )
    ],
    "pacheco": [
        (
            "R. G. Pacheco, R. S. Couto, and O. Simeone, “Calibration-aided edge inference offloading via adaptive "
            "model partitioning of deep neural networks,” in Proc. IEEE Int. Conf. Commun. (ICC), pp. 1-6, "
            "Montreal, QC, Canada, Jun. 2021. (https://doi.org/10.1109/ICC42927.2021.9500760)",
            0,
        )
    ],
    "kuang": [
        (
            "J. Kuang and A. Wong, “On calibration of modern quantized efficient neural networks,” in ICCV Workshop "
            "on Low-Bit Quantized Neural Netw. (extended abstract), 2023. "
            "(https://doi.org/10.48550/arXiv.2309.13866)",
            0,
        )
    ],
    "sun": [
        (
            "S. Sun, W. Ren, J. Li, R. Wang, and X. Cao, “Logit standardization in knowledge distillation,” in Proc. "
            "IEEE/CVF Conf. Comput. Vision and Pattern Recognit. (CVPR), pp. 15731-15740, Seattle, WA, USA, Jun. 2024. "
            "(https://doi.org/10.1109/CVPR52733.2024.01489)",
            0,
        )
    ],
    "qkd": [
        (
            "J. Kim, Y. Bhalgat, J. Lee, C. Patel, and N. Kwak, “QKD: Quantization-aware knowledge distillation,” "
            "arXiv preprint arXiv:1911.12491, Nov. 2019. (https://doi.org/10.48550/arXiv.1911.12491)",
            0,
        )
    ],
    "cattelan": [
        (
            "L. F. P. Cattelan and D. Silva, “How to fix a broken confidence estimator: Evaluating post-hoc methods "
            "for selective classification with deep neural networks,” in Proc. 40th Conf. Uncertainty in Artif. "
            "Intell. (UAI), pp. 547-584, Barcelona, Spain, Jul. 2024. "
            "(https://proceedings.mlr.press/v244/cattelan24a.html)",
            0,
        )
    ],
    "zhu": [
        (
            "F. Zhu, Z. Cheng, X.-Y. Zhang, and C.-L. Liu, “Rethinking confidence calibration for failure prediction,” "
            "in Proc. Eur. Conf. Comput. Vision (ECCV), pp. 518-536, Tel Aviv, Israel, Oct. 2022. "
            "(https://doi.org/10.1007/978-3-031-19806-9_30)",
            0,
        )
    ],
    "kriz": [
        ("A. Krizhevsky, ", 0),
        ("Learning multiple layers of features from tiny images", 1),
        (
            ", Tech. Report, Univ. of Toronto, 2009. (https://www.cs.toronto.edu/~kriz/learning-features-2009-TR.pdf)",
            0,
        ),
    ],
    "he": [
        (
            "K. He, X. Zhang, S. Ren, and J. Sun, “Deep residual learning for image recognition,” in Proc. IEEE Conf. "
            "Comput. Vision and Pattern Recognit. (CVPR), pp. 770-778, Las Vegas, NV, USA, Jun. 2016. "
            "(https://doi.org/10.1109/CVPR.2016.90)",
            0,
        )
    ],
}


def references():
    assert set(CITES) == set(REFS), set(REFS) ^ set(
        CITES
    )  # only cited works are listed
    out = [T[46]]
    for n, key in enumerate(CITES, 1):
        p = para_like(REF_P)
        p.append(run("[%d]\t" % n, REF_R))
        p.extend(run(t, REF_R, italic=bool(i)) for t, i in REFS[key])
        out.append(p)
    return out


# ================================================================ ASSEMBLY
def retitle(p, text):
    rpr = base_rpr(p)
    set_runs(p, runs_from(text, rpr))


retitle(title_ps[0], TITLE_KO)
retitle(title_ps[1], TITLE_EN)
retitle(title_ps[3], ABS_KO)
retitle(title_ps[5], ABS_EN)
for p, label, value in (
    (title_ps[6], "키워드 : ", KEY_KO),
    (title_ps[7], "Key Words : ", KEY_EN),
):
    label_rpr, value_rpr = base_rpr(p, 0), base_rpr(p, -1)
    set_runs(p, [run(label, label_rpr), run(value, value_rpr)])

new_body = build_body() + references()
sect = body[-1]
assert sect.tag == q("w:sectPr")
head = T[:4]  # title table, running-title table, section break, page break
tail = copy.deepcopy(T[71])  # template's last empty paragraph
for child in list(body):
    body.remove(child)
body.extend(head + new_body + [tail, sect])

# running header "논문 / 논문제목"
hdr = etree.fromstring(zin.read("word/header1.xml"))
hits = [
    t
    for t in hdr.iter(q("w:t"))
    if "논문제목" in (t.text or "") or (t.text or "").startswith("논문")
]
full = "".join(t.text or "" for t in hdr.iter(q("w:t")))
assert "논문 / 논문제목" in full, full
target_p = next(
    p
    for p in hdr.iter(q("w:p"))
    if "논문제목" in "".join(t.text or "" for t in p.iter(q("w:t")))
)
texts = list(target_p.iter(q("w:t")))
joined = "".join(t.text or "" for t in texts).replace("논문제목", TITLE_KO)
texts[0].text = joined
texts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
for t in texts[1:]:
    t.text = ""

rels = zin.read("word/_rels/document.xml.rels").decode()
rels = rels.replace(
    "</Relationships>",
    '<Relationship Id="rIdFig1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
    'relationships/image" Target="media/fig_system.png"/></Relationships>',
)
ctypes = zin.read("[Content_Types].xml").decode()
if 'Extension="png"' not in ctypes:
    ctypes = ctypes.replace(
        "<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1
    )


def xml(e):
    return etree.tostring(e, xml_declaration=True, encoding="UTF-8", standalone=True)


W14 = "http://schemas.microsoft.com/office/word/2010/wordml"
for e in body.iter():
    for name in ("paraId", "textId"):
        e.attrib.pop("{%s}%s" % (W14, name), None)


changed = {
    "word/document.xml": xml(doc),
    "word/header1.xml": xml(hdr),
    "word/_rels/document.xml.rels": rels.encode(),
    "[Content_Types].xml": ctypes.encode(),
}
OUT.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        zout.writestr(info, changed.get(info.filename, zin.read(info.filename)))
    zout.write(FIG1, "word/media/fig_system.png")
print(
    "wrote",
    OUT,
    "| refs",
    len(CITES),
    "| figures",
    FIG_NO[0],
    "| tables",
    TAB_NO[0],
    "| equations",
    EQ_NO[0],
)
