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



# ================================================================ V2 CONTENT
# Draft v2: result numbers come from expected_values.py. They are guesses, NOT measurements.
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expected_values as E

E.check()
OUT = ROOT / "paper" / "build" / "draft_v2.docx"
FIGDIR = ROOT / "figures"
W14 = "http://schemas.microsoft.com/office/word/2010/wordml"


# ---------------------------------------------------------------- equations (LaTeX -> OMML by pandoc)
EQS = []  # (placeholder paragraph, latex)


def equation(latex):
    EQ_NO[0] += 1
    p = copy.deepcopy(EQ_P)
    ppr = p.find(q("w:pPr"))
    for tag in ("w:jc", "w:ind", "w:tabs", "w:spacing"):
        for e in ppr.findall(q(tag)):
            ppr.remove(e)
    shd = ppr.find(q("w:shd"))
    shd.addnext(
        el("w:tabs", None, el("w:tab", {"w:val": "right", "w:pos": COL_W - 20}))
    )
    # tall math (fractions, sums) would be clipped by the exact 15 pt line of body text
    rpr = ppr.find(q("w:rPr"))
    rpr.addprevious(
        el(
            "w:spacing",
            {"w:before": "60", "w:after": "60", "w:line": "240", "w:lineRule": "auto"},
        )
    )
    rpr.addprevious(el("w:jc", {"w:val": "left"}))
    set_runs(p, [run("\t(%d)" % EQ_NO[0], base_rpr(EQ_P))])
    EQS.append((p, latex))
    return p


def fill_equations():
    with tempfile.TemporaryDirectory() as tmp:
        md, dx = Path(tmp) / "eq.md", Path(tmp) / "eq.docx"
        md.write_text("\n\n".join("$$%s$$" % tex for _, tex in EQS), encoding="utf-8")
        subprocess.run(["pandoc", str(md), "-o", str(dx)], check=True)
        xml_ = etree.fromstring(zipfile.ZipFile(dx).read("word/document.xml"))
    maths = list(xml_.iter(q("m:oMath")))
    assert len(maths) == len(EQS), (len(maths), len(EQS))
    for (p, _), m in zip(EQS, maths):
        p.find(q("w:pPr")).addnext(copy.deepcopy(m))


# ---------------------------------------------------------------- figures and tables
PICS = []  # (rid, file name)


def picture(name):
    """Inline picture: width and 0.75 pt border of the template figure box, height by aspect ratio."""
    path = FIGDIR / name
    w_px, h_px = struct.unpack(">II", path.read_bytes()[16:24])
    ext = next(T[10].iter(q("wp:extent")))
    cx = int(ext.get("cx"))
    cy = int(cx * h_px / w_px)
    n = len(PICS) + 1
    rid = "rIdFig%d" % n
    PICS.append((rid, name))
    pic = el(
        "pic:pic",
        None,
        el(
            "pic:nvPicPr",
            None,
            el("pic:cNvPr", {"id": "0", "name": name}),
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
        el("wp:docPr", {"id": str(100 + n), "name": "Figure %d" % n}),
        el("a:graphic", None, el("a:graphicData", {"uri": NS["pic"]}, pic)),
    )
    p = para_like(T[10])
    p.append(el("w:r", None, el("w:drawing", None, inline)))
    p.find(q("w:pPr")).insert(1, el("w:keepNext"))
    return p


def etable(ko, en, rows, widths, hl_from=None, hl_cells=(), expected=True):
    """Template-style table. Cells of columns >= hl_from (body rows) are highlighted as expected values."""
    cells = set(hl_cells)
    if hl_from is not None:
        cells |= {
            (r, c)
            for r in range(1, len(rows))
            for c in range(hl_from, len(rows[0]))
            if rows[r][c] is not None
        }
    if expected:
        ko, en = ko + " (예상값)", en + " (expected values)"
    return table(ko, en, rows, widths, hl_cells=cells)


def efigure(name, ko, en, expected=True):
    if expected:
        ko, en = ko + " (예상값)", en + " (expected values)"
    block = figure(picture(name), ko, en)
    block[1].find(q("w:pPr")).insert(1, el("w:keepNext"))  # keep both caption lines with the figure
    return block


def f1(x):
    return "%.1f" % x


def bp(*texts):
    return [body_p(t) for t in texts]


# ================================================================ text
TITLE_KO = (
    "Z-score 로짓 표준화 증류 모델의 양자화 후 신뢰도 보정과 협력 추론 전송 판단 분석"
)
TITLE_EN = (
    "(Calibration and Offloading Decisions of Quantized Students Distilled "
    "with Z-score Logit Standardization)"
)
NOTICE = "※ 임시 초안: 결과 수치, 표, 그래프는 모두 예상값이며 실험 측정값이 아니다"

zk, kd, ct, sc = (E.FP32[m] for m in ("Z-KD", "KD", "KD w/o std.", "Scratch"))
ro = E.READOUT["Z-KD"]
reuse = E.OFFLOAD_REUSE
d_ts, d_std = reuse["Z-KD", "MSP+TS"][1][0], reuse["Z-KD", "Std."][1][0]
d_msp = reuse["Z-KD", "MSP"][1][0]

ABS_KO = (
    "Z-score 로짓 표준화 지식 증류는 학생 모델의 정확도를 높이지만, 증류 손실이 학생 로짓의 크기를 제약하지 않는다. "
    "본 논문은 이 성질이 확신도에 미치는 영향을 분석하고, 학생 모델을 8비트와 4비트로 양자화할 때의 보정과 협력 "
    "추론의 전송 판단을 평가하며, 로짓을 표준화하여 확신도를 읽는 방식을 비교한다. [[CIFAR-100에서 이 학생은 정확도가 "
    "%s%%로 표준 증류보다 %s%%p 높았으나 평균 확신도는 %s%%에 그쳤다. 32비트의 전송 임계값을 4비트 가중치 모델에 "
    "재사용하면 전송 비율이 온도 보정 판독에서 %s%%p, 표준화 판독에서 %s%%p 벗어났다.]]"
) % (f1(zk[0]), f1(zk[0] - kd[0]), f1(zk[2]), f1(d_ts), f1(d_std))

ABS_EN = (
    "Z-score logit standardization improves the accuracy of distilled students, but its distillation loss does not "
    "constrain the scale of the student logits. This paper analyzes the effect of this property on confidence, "
    "evaluates calibration and offloading decisions of the student quantized to 8 and 4 bits, and compares a "
    "readout that standardizes the logits before computing confidence. [[On CIFAR-100, the student reaches %s%% "
    "accuracy, %s points above standard distillation, but its mean confidence is only %s%%. Reusing the "
    "full-precision offloading threshold with 4-bit weights shifts the offloading ratio by %s points with "
    "temperature scaling and %s points with the standardized readout.]]"
) % (f1(zk[0]), f1(zk[0] - kd[0]), f1(zk[2]), f1(d_ts), f1(d_std))

KEY_KO = "지식 증류, 로짓 표준화, 양자화, 신뢰도 보정, 협력 추론"
KEY_EN = "Knowledge Distillation, Logit Standardization, Quantization, Confidence Calibration, Collaborative Inference"


def build_body():
    B = []
    # ------------------------------------------------------------ I
    B += [T[4]]
    B += bp(
        "사물인터넷(IoT) 말단 기기에서 신경망 추론을 직접 수행하면 응답 지연과 데이터 전송량을 줄일 수 있다. 그러나 "
        "마이크로컨트롤러와 같은 말단 기기는 메모리와 연산 자원이 휴대 기기보다 훨씬 작다{mcunet}. 무선 통신 분야에서도 "
        "심층 신경망을 자원이 제한된 장치에 배치하기 위한 모델 압축이 중요한 과제로 다루어지고 있다{survey}.",
        "대표적인 경량화 방법은 지식 증류와 양자화이다. 지식 증류는 큰 교사 모델의 출력을 이용해 작은 학생 모델을 "
        "학습하는 방법이고{hinton}, 양자화는 가중치와 활성값을 적은 비트의 정수로 표현하는 방법이다{jacob}. 8비트 "
        "양자화는 학습 후 적용하는 것만으로도 32비트에 가까운 정확도를 얻는 경우가 많고, 더 낮은 비트에서는 양자화 "
        "오차를 반영한 미세 학습이 도움이 된다{nagel}.",
        "경량 모델의 정확도 한계는 협력 추론으로 보완할 수 있다. 조기 종료 신경망과 기기-엣지-클라우드 분산 신경망은 "
        "확신할 수 있는 입력은 앞단에서 처리하고 나머지만 더 큰 연산 자원으로 넘긴다{branchy,ddnn}. 국내에서도 신뢰도 "
        "임계값을 이용한 협력 추론과 자원 최적화 연구가 발표되었다{choi,choimec}. 이러한 구조에서 확신도는 분류 결과의 "
        "부가 정보가 아니라 전송 여부를 정하는 값이다.",
        "그런데 현대 신경망의 확신도는 실제 정확도와 어긋나기 쉽고{guo}, 이 어긋남은 전송 판단에 영향을 준다{pacheco}. "
        "양자화 비트가 낮아지면 보정이 나빠지고{kuang}, 확신도가 낮은 예측일수록 양자화 후 바뀌기 쉽다는 보고도 "
        "있다{xiaq}.",
        "Z-score 로짓 표준화 지식 증류(Z-score KD)는 교사와 학생의 로짓을 샘플마다 표준화한 뒤 비교하여 증류 성능을 "
        "높인다{sun}. 그러나 표준화한 값은 로짓에 양수를 곱하거나 상수를 더해도 변하지 않는다. 따라서 증류 손실은 "
        "확신도를 좌우하는 로짓의 크기를 직접 정하지 않는다. 저자들이 조사한 범위에서는 이렇게 학습한 학생의 확신도를 "
        "양자화 전후로 분석하고 협력 추론의 전송 판단과 연결한 연구를 확인하지 못하였다.",
        "본 논문의 질문은 세 가지이다. 첫째, Z-score 증류 학생의 확신도는 표준 증류 학생과 어떻게 다르며 그 원인은 "
        "무엇인가. 둘째, 8비트와 4비트 양자화는 이 확신도를 어떻게 바꾸는가. 셋째, 32비트에서 정한 전송 임계값을 "
        "양자화 모델에 계속 쓸 수 있는가.",
        "기여는 다음과 같다. 첫째, 증류 손실의 크기 불변성 때문에 로짓 크기 방향의 기울기가 정답 손실에서만 나온다는 "
        "것을 보이고, 정답 손실 가중치를 조절하는 실험으로 확인한다. 둘째, Z-score 증류 학생의 보정과 정답 구분력을 "
        "학습 후 양자화와 양자화 인식 학습에서 측정한다. 셋째, 로짓 표준화 판독이 전송 임계값의 재사용에 미치는 영향을 "
        "비교하고, 이 효과가 Z-score 증류 학생에서 특히 큰지를 대조 모델과 함께 확인한다. 표준화 판독 자체는 기존의 "
        "로짓 정규화 확신도{cattelan}와 같은 계산이며, 새로운 추정기를 제안하지 않는다.",
        "논문의 구성은 다음과 같다. Ⅱ장은 관련 연구와 분석 방법을, Ⅲ장은 실험 결과를, Ⅳ장은 결론을 제시한다.",
    )
    # ------------------------------------------------------------ II
    B += [blank(), T[7], sub("2.1 관련 연구")]
    B += bp(
        "지식 증류는 교사의 확률 분포를 학생의 학습 목표로 사용한다{hinton}. 로짓 기반 방법은 정답 클래스와 나머지 "
        "클래스의 손실을 분리하거나{dkd} 로짓을 표준화하여{sun} 성능을 높여 왔다. 한편 학생이 교사의 분포를 충실히 "
        "따르지 않는 경우가 많다는 분석이 있다{stanton}. 확신도 측면에서는 교사의 보정 상태가 증류 성능에 영향을 "
        "주고{tcal}, 로짓을 보정하여 증류하면 보정 오차가 줄었다는 보고가 있다{luminet}. 대규모 비교에서는 증류 계열의 "
        "학습이 불확실성 추정에 유리하다고 보고되었다{galil}.",
        "양자화는 정수 연산 추론{jacob}과 학습 후 양자화, 양자화 인식 학습으로 정리되어 있다{nagel}. 증류와 양자화 "
        "인식 학습을 결합한 방법도 제안되었다{qkd}. 국내에서는 가중치 정규화 기반의 학습 후 양자화{swnq}와 혼합 정밀도 "
        "양자화{mpq} 연구가 있다.",
        "확신도 보정에는 온도 보정이 널리 쓰인다{guo}. 학습 중 로짓의 크기를 고정하면 과신이 완화되고{logitnorm}, "
        "추론 후 로짓을 p-노름으로 정규화하면 틀린 예측을 거르는 성능이 개선되는 경우가 있다{cattelan}. 레이블 평활화가 "
        "이 성능을 해치며 로짓 정규화로 회복된다는 분석도 있다{xials}. 보정 오차가 작아져도 맞은 예측과 틀린 예측의 "
        "구분은 나아지지 않을 수 있다{zhu}.",
        "표 1은 관련 연구의 주요 분석 대상을 정리한 것이다. 각 요소는 연구되었으나, Z-score 증류, 양자화, 확신도, "
        "전송 판단을 함께 다룬 연구는 저자들이 조사한 범위에서 확인하지 못하였다.",
    )
    B += etable(
        "관련 연구의 주요 분석 대상",
        "Main focus of related studies",
        [
            ["Study", "KD", "Quant.", "Conf.", "Offload"],
            ["Sun et al.{sun}", "O", "-", "-", "-"],
            ["Kim et al.{qkd}", "O", "O", "-", "-"],
            ["Kuang and Wong{kuang}", "-", "O", "O", "-"],
            ["Cattelan and Silva{cattelan}", "-", "-", "O", "-"],
            ["Pacheco et al.{pacheco}", "-", "-", "O", "O"],
            ["Choi{choi}", "-", "-", "O", "O"],
            ["This paper", "O", "O", "O", "O"],
        ],
        [1722, 600, 700, 800, 600],
        expected=False,
    )
    B += [sub("2.2 지식 증류")]
    B += bp("클래스 수가 C이고 로짓이 z일 때, 온도 T의 softmax 확률은 식 (1)과 같다.")
    B += [
        equation(
            r"p_{k}(\mathbf{z},T)=\frac{\exp(z_{k}/T)}{\sum_{j=1}^{C}\exp(z_{j}/T)}"
        )
    ]
    B += bp("정답 클래스가 y일 때 교차 엔트로피 손실은 식 (2)이다.")
    B += [equation(r"L_{\operatorname{CE}}=-\log p_{y}(\mathbf{z}^{s},1)")]
    B += bp(
        "표준 지식 증류는 같은 온도를 적용한 교사 분포와 학생 분포의 KL 발산을 최소화한다{hinton}."
    )
    B += [
        equation(
            r"L_{\operatorname{KD}}=T^{2}\,\operatorname{KL}\left(\mathbf{p}(\mathbf{z}^{t},T)\,\Vert\,\mathbf{p}(\mathbf{z}^{s},T)\right)"
        )
    ]
    B += [
        equation(
            r"\operatorname{KL}(\mathbf{P}\Vert\mathbf{Q})=\sum_{k=1}^{C}P_{k}\log\frac{P_{k}}{Q_{k}}"
        )
    ]
    B += [blank(), sub("2.3 Z-score 로짓 표준화")]
    B += bp("Z-score KD는 로짓의 평균과 표준편차를 식 (5)와 같이 샘플마다 구한다{sun}.")
    B += [
        equation(
            r"\mu=\frac{1}{C}\sum_{k}z_{k},\;\;\sigma^{2}=\frac{1}{C-1}\sum_{k}(z_{k}-\mu)^{2}"
        )
    ]
    B += bp(
        "표준화 연산 Z는 식 (6)이고, 전체 손실은 식 (7)과 같다. 여기서 α와 β는 가중치, τ는 base temperature이며, "
        "P와 Q는 각각 교사와 학생의 표준화 로짓에 온도 τ를 적용한 확률이다."
    )
    B += [equation(r"Z(\mathbf{z})=(\mathbf{z}-\mu\mathbf{1})/\sigma")]
    B += [
        equation(
            r"L=\alpha L_{\operatorname{CE}}+\beta\,\tau^{2}\,\operatorname{KL}(\mathbf{P}\Vert\mathbf{Q})"
        )
    ]
    B += [blank(), sub("2.4 크기 불변성과 로짓 기울기")]
    B += bp("임의의 양수 a와 실수 b에 대해 식 (8)이 성립한다.")
    B += [equation(r"Z(a\mathbf{z}+b\mathbf{1})=Z(\mathbf{z}),\quad a>0")]
    B += bp(
        "따라서 식 (7)의 증류 항을 g(z)라 하면 g(az+b1)=g(z)이다. 이 식의 양변을 a=1에서 a로, b=0에서 b로 "
        "미분하면 식 (9)를 얻는다. 즉 증류 항의 기울기는 로짓 벡터와 상수 벡터에 모두 직교한다."
    )
    B += [
        equation(
            r"\nabla_{\mathbf{z}}g^{\top}\mathbf{z}=0,\quad\nabla_{\mathbf{z}}g^{\top}\mathbf{1}=0"
        )
    ]
    B += bp(
        "정답 손실의 기울기는 p(z,1)에서 정답 원-핫 벡터를 뺀 것이므로, 전체 손실 기울기의 로짓 방향 성분은 "
        "식 (10)과 같이 정답 손실에서만 나온다."
    )
    B += [
        equation(
            r"\nabla_{\mathbf{z}}L^{\top}\mathbf{z}=\alpha\left(\sum_{k}p_{k}(\mathbf{z},1)\,z_{k}-z_{y}\right)"
        )
    ]
    B += bp(
        "정답 로짓이 확률 가중 평균보다 크면 식 (10)은 음수이므로 경사 하강은 로짓을 키우며, 그 세기는 α에 비례한다. "
        "반대 방향으로는 가중치 감쇠가 작용한다. 여기까지는 수식에서 따라 나온다. 본 논문의 가설은 다음과 같다. α가 "
        "작으면 로짓이 작게 남아 확신도가 정확도와 크게 어긋나며, 크기를 제거하고 읽는 확신도는 양자화에 따른 변화에 "
        "덜 민감하다. 이 가설은 정답 손실 가중치를 바꾸는 실험으로 확인한다."
    )
    B += [blank(), sub("2.5 양자화")]
    B += bp(
        "활성값은 텐서별 비대칭 양자화를 사용한다. 비트 수가 b일 때 간격 s와 영점 p는 식 (11), 양자화 후 복원한 "
        "값은 식 (12)이다{jacob}."
    )
    B += [
        equation(
            r"s=\frac{x_{\max}-x_{\min}}{2^{b}-1},\quad p=\left\lfloor-x_{\min}/s\right\rceil"
        )
    ]
    B += [
        equation(
            r"\hat{x}=s\left(\operatorname{clip}(\left\lfloor x/s\right\rceil+p,\,0,\,2^{b}-1)-p\right)"
        )
    ]
    B += bp("가중치는 채널 c마다 대칭 양자화한다. q는 2의 (b−1)제곱에서 1을 뺀 값이다.")
    B += [equation(r"s_{c}=\max\,|\mathbf{w}_{c}|/q,\quad q=2^{b-1}-1")]
    B += [
        equation(
            r"\hat{\mathbf{w}}_{c}=s_{c}\,\operatorname{clip}\left(\left\lfloor\mathbf{w}_{c}/s_{c}\right\rceil,-q,q\right)"
        )
    ]
    B += bp(
        "학습 후 양자화(PTQ)는 학습이 끝난 모델에 식 (11)-(14)를 적용한다. 양자화 인식 학습(QAT)은 순전파에서 이를 "
        "흉내 내고, 역전파에서는 반올림을 건너뛰는 식 (15)의 근사를 사용한다. 1[·]은 지시 함수이다."
    )
    B += [
        equation(
            r"\frac{\partial\hat{x}}{\partial x}\approx\mathbb{1}\left[x_{\min}\leq x\leq x_{\max}\right]"
        )
    ]
    B += bp(
        "비트 구성은 가중치(w)와 활성값(a)의 비트 수에 따라 w8a8, w4a8, w4a4로 표기한다. 첫 층, 마지막 층, 출력 "
        "로짓은 8비트로 두고 배치 정규화 계수는 32비트로 둔다."
    )
    B += [blank(), sub("2.6 확신도 판독 방식")]
    B += bp(
        "기본 판독(MSP)은 식 (16)과 같이 softmax 확률의 최댓값을 쓴다. 온도 보정(MSP+TS)은 식 (17)과 같이 "
        "보정용 데이터의 음의 로그 가능도가 최소가 되는 온도를 구하여 적용한다{guo}."
    )
    B += [equation(r"c_{\operatorname{MSP}}=\max_{k}p_{k}(\mathbf{z},1)")]
    B += [equation(r"T^{*}=\arg\min_{T}\sum_{i}-\log p_{y_{i}}(\mathbf{z}_{i},T)")]
    B += bp(
        "표준화 판독(Std.)은 학습 때와 같이 표준화한 로짓에서 확신도를 구한다. τ는 보정용 데이터에서 같은 기준으로 "
        "정한다."
    )
    B += [equation(r"c_{\operatorname{Std}}=\max_{k}p_{k}(Z(\mathbf{z}),\tau)")]
    B += bp(
        "식 (6)의 σ를 노름으로 쓰면 식 (19)가 성립하며, τ'은 τ를 (C−1)의 제곱근으로 나눈 값이다. 즉 표준화 판독은 "
        "중심화한 2-노름 정규화이며, p를 선택하는 MaxLogit-pNorm(pNorm, 식 (20))의 가까운 형태이다{cattelan}."
    )
    B += [
        equation(
            r"\frac{Z(\mathbf{z})}{\tau}=\frac{\mathbf{z}-\mu\mathbf{1}}{\tau'\,\Vert\mathbf{z}-\mu\mathbf{1}\Vert_{2}}"
        )
    ]
    B += [
        equation(
            r"c_{\operatorname{pN}}=\max_{k}\frac{z_{k}-\mu}{\Vert\mathbf{z}-\mu\mathbf{1}\Vert_{p}}"
        )
    ]
    B += bp(
        "양자화 후의 로짓을 크기 a, 이동 b, 나머지 오차 e로 나누면 식 (8)로부터 식 (21)을 얻는다. 표준화 판독은 "
        "a와 b의 영향을 받지 않고, a만큼 줄어든 나머지 오차에만 영향을 받는다."
    )
    B += [
        equation(
            r"\mathbf{z}^{q}=a\mathbf{z}+b\mathbf{1}+\mathbf{e}\;\Rightarrow\;Z(\mathbf{z}^{q})=Z(\mathbf{z}+\mathbf{e}/a)"
        )
    ]
    B += [blank(), sub("2.7 협력 추론과 전송 규칙")]
    B += bp(
        "그림 1은 전체 구성이다. 기기의 모델 m이 낸 확신도가 임계값 t보다 낮으면 입력을 교사 모델이 있는 서버로 "
        "보낸다. 입력이 N개일 때 전송 비율은 식 (22), 시스템 정확도는 식 (23)이다. h는 예측이 맞으면 1, 틀리면 0이고 "
        "위 첨자 T는 서버의 교사를 뜻한다."
    )
    B += efigure("fig_system.png", "시스템 구성", "System overview", expected=False)
    B += [equation(r"r_{m}(t)=\frac{1}{N}\sum_{i}\mathbb{1}[c_{i}^{m}<t]")]
    B += [
        equation(
            r"A_{m}(t)=\frac{1}{N}\sum_{i}\left(h_{i}^{m}\mathbb{1}[c_{i}^{m}\geq t]+h_{i}^{T}\mathbb{1}[c_{i}^{m}<t]\right)"
        )
    ]
    B += bp(
        "목표 전송 비율 r*에 대한 임계값은 식 (24)와 같이 보정용 데이터 확신도의 분위수로 정한다. 임계값 재설정은 "
        "평가 대상 모델에서 식 (24)를 다시 계산하는 것이다. 재사용은 32비트 모델에서 구한 임계값과 판독 설정을 "
        "양자화 모델 q에 그대로 적용하는 것이며, 이때의 편차는 식 (25)이다. 이는 선택적 분류의 포함률(coverage, 받아들이는 "
            "입력의 비율){cattelan}이 목표에서 벗어난 정도와 같은 크기이다."
    )
    B += [equation(r"t_{m}^{*}=\operatorname{Quantile}_{r^{*}}\left(\{c_{i}^{m}\}\right)")]
    B += [equation(r"\Delta r=r_{q}\left(t_{\operatorname{FP}}^{*}\right)-r^{*}")]
    B += [blank(), sub("2.8 평가 지표")]
    B += bp(
        "보정 정도는 식 (26)의 기대 보정 오차(ECE)로 잰다{guo}. 확신도를 15개 구간으로 나누고, Bₘ은 구간 m의 표본 "
        "집합, aₘ과 cₘ은 그 구간의 정확도와 평균 확신도이다."
    )
    B += [equation(r"\operatorname{ECE}=\sum_{m=1}^{15}\frac{|B_{m}|}{N}\left|a_{m}-c_{m}\right|")]
    B += bp(
        "ECE만으로는 맞은 예측과 틀린 예측의 구분 정도를 알 수 없으므로{zhu}, 식 (27)의 AUROC를 함께 보고한다."
    )
    B += [equation(r"\operatorname{AUROC}=\Pr\left(c_{i}>c_{j}\,|\,h_{i}=1,\,h_{j}=0\right)")]
    B += bp(
        "양자화가 로짓을 어떻게 바꾸는지는 샘플마다 식 (28)의 일차식을 맞추어 분석한다. 식 (29)의 η는 전체 변화 "
        "중 크기와 이동으로 설명되는 비율이다."
    )
    B += [
        equation(
            r"(a_{i},b_{i})=\arg\min_{a,b}\left\Vert\mathbf{z}_{i}^{q}-a\mathbf{z}_{i}-b\mathbf{1}\right\Vert^{2}"
        )
    ]
    B += [
        equation(
            r"\eta=1-\frac{\sum_{i}\Vert\mathbf{z}_{i}^{q}-a_{i}\mathbf{z}_{i}-b_{i}\mathbf{1}\Vert^{2}}{\sum_{i}\Vert\mathbf{z}_{i}^{q}-\mathbf{z}_{i}\Vert^{2}}"
        )
    ]
    # ------------------------------------------------------------ III
    B += [blank(), T[41], sub("3.1 실험 설정")]
    B += bp(
        "CIFAR-100{kriz}에서 ResNet 계열{he}의 ResNet32x4를 교사로, ResNet8x4를 학생으로 사용한다. 비교 모델은 증류 "
        "없음(Scratch), 표준 증류(KD), 표준화만 끈 대조군(KD w/o std.), Z-score 증류(Z-KD)이다. 대조군은 Z-KD와 손실 "
        "가중치와 온도가 같고 표준화만 하지 않으므로, 두 모델의 차이는 표준화의 효과이다. 학습 설정은 표 2와 같다.",
        "시험 데이터 10,000장 중 5,000장은 온도, p, 임계값을 정하는 데 쓰고 나머지 5,000장에서 보정과 전송 지표를 "
        "평가한다. 정확도는 10,000장 전체에서 잰다. 모든 모델은 3개의 난수 초기값(seed)으로 학습한다. 또한 Z-KD의 "
        "정답 손실 가중치 α를 0.1, 0.5, 1.0으로, base temperature를 1, 2, 3, 4로 바꾸어 평가하고, Z-KD 모델을 정답 "
        "손실만으로 미세 학습한 QAT를 추가해 QAT 중 증류의 영향을 분리한다.",
        "표 3은 모델의 크기와 연산량으로, 모델 정의에서 계산한 값이다. 학생은 교사보다 파라미터가 6.0배, 곱셈-덧셈 "
        "연산(MAC)이 6.1배 적다. 학생을 4비트 가중치로 표현하면 크기는 32비트의 13% 수준이 된다. 지연 시간과 에너지는 "
        "측정하지 않는다.",
    )
    B += etable(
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
        [1750, 2672],
        hl_cells={(8, 1)},
        expected=False,
    )
    t, s = E.MODEL["teacher"], E.MODEL["student"]
    B += etable(
        "교사와 학생 모델의 크기와 연산량",
        "Size and computation of the teacher and student",
        [
            ["Item", "ResNet32x4", "ResNet8x4"],
            [
                "Parameters (M)",
                "%.2f" % (t["params"] / 1e6),
                "%.2f" % (s["params"] / 1e6),
            ],
            ["MACs (M)", "%.1f" % (t["macs"] / 1e6), "%.1f" % (s["macs"] / 1e6)],
            [
                "Size, FP32 (KB)",
                "{:,.0f}".format(t["fp32"]),
                "{:,.0f}".format(s["fp32"]),
            ],
            [
                "Size, 8-bit weight (KB)",
                "{:,.0f}".format(t["w8"]),
                "{:,.0f}".format(s["w8"]),
            ],
            [
                "Size, 4-bit weight (KB)",
                "{:,.0f}".format(t["w4"]),
                "{:,.0f}".format(s["w4"]),
            ],
        ],
        [1722, 1350, 1350],
        expected=False,
    )

    # ---- 3.2
    B += [sub("3.2 32비트 모델의 정확도와 확신도")]
    te = E.TEACHER
    B += bp(
        "표 4는 32비트 모델의 결과이다. [[Z-KD의 정확도는 %s%%로 Scratch, KD, 대조군보다 각각 %s%%p, %s%%p, %s%%p 높았다. "
        "그러나 평균 확신도는 %s%%에 불과하여 ECE가 %s%%에 이르렀다. 로짓 표준편차는 %.2f로 대조군(%.2f)의 약 "
        "20분의 1이었다. 표준화만 끈 대조군은 평균 확신도가 %s%%, ECE가 %s%%이므로, 이 차이는 증류 가중치가 아니라 "
        "표준화에서 비롯한다. 반면 AUROC는 %s%%로 네 모델 중 가장 높았다. 즉 Z-KD는 맞은 예측과 틀린 예측의 순서는 잘 "
        "가르지만 확신도의 값은 정확도와 전혀 맞지 않는다.]]"
        % (
            f1(zk[0]),
            f1(zk[0] - sc[0]),
            f1(zk[0] - kd[0]),
            f1(zk[0] - ct[0]),
            f1(zk[2]),
            f1(zk[1]),
            zk[4],
            ct[4],
            f1(ct[2]),
            f1(ct[1]),
            f1(zk[3]),
        )
    )
    rows = [
        ["Model", "Top-1", "ECE", "Conf.", "AUROC", "Std."],
        ["Teacher", f1(te[0]), f1(te[1]), f1(te[2]), f1(te[3]), "%.2f" % te[4]],
    ]
    rows += [
        [m, f1(v[0]), f1(v[1]), f1(v[2]), f1(v[3]), "%.2f" % v[4]]
        for m, v in E.FP32.items()
    ]
    B += etable(
        "32비트 모델의 정확도(%), ECE(%), 평균 확신도(%), AUROC(%), 로짓 표준편차",
        "Accuracy, ECE, mean confidence, AUROC (%), and logit std. of FP32 models",
        rows,
        [1100, 640, 600, 640, 760, 682],
        hl_from=1,
    )
    rows = [["Model", "MSP", "MSP+TS", "Std.", "pNorm"]]
    for m, d in E.READOUT.items():
        rows.append(
            [m]
            + [
                ("%s / %s" % ("-" if e is None else f1(e), f1(a)))
                for e, a in d.values()
            ]
        )
    B += bp(
        "표 5는 판독 방식별 결과이다. [[Z-KD의 ECE는 온도 보정으로 %s%%, 표준화 판독으로 %s%%까지 낮아졌다. 따라서 "
        "Z-KD의 큰 ECE는 대부분 확신도의 크기 문제이며 판독 단계에서 해결된다. 표준 KD는 표준화 판독의 ECE(%s%%)가 "
        "온도 보정(%s%%)보다 커서, 표준화 판독의 이점은 학습에 표준화를 쓴 모델에서 나타났다. AUROC는 판독 방식에 따른 "
        "차이가 0.3%%p 이내였다.]]"
        % (
            f1(ro["MSP+TS"][0]),
            f1(ro["Std."][0]),
            f1(E.READOUT["KD"]["Std."][0]),
            f1(E.READOUT["KD"]["MSP+TS"][0]),
        )
    )
    B += etable(
        "판독 방식별 ECE(%) / AUROC(%) (FP32)",
        "ECE / AUROC (%) by readout (FP32)",
        rows,
        [1200, 800, 880, 800, 742],
        hl_from=1,
    )
    # ---- 3.3
    B += [sub("3.3 정답 손실 가중치와 온도의 영향")]
    c = E.CE_SWEEP
    B += bp(
        "그림 2는 Z-KD의 정답 손실 가중치 α에 따른 변화이다. [[α를 0.1에서 0.5, 1.0으로 올리면 로짓 표준편차는 %.2f에서 "
        "%.2f, %.2f로, 평균 확신도는 %s%%에서 %s%%, %s%%로 증가하였다. ECE는 %s%%에서 %s%%로 줄었으나, 정확도는 %s%%에서 "
        "%s%%로 낮아졌다. 이는 식 (10)과 같이 로짓의 크기를 키우는 힘이 α에 비례한다는 분석과 일치한다. 다만 α를 "
        "키워 보정을 개선하면 Z-score 증류의 정확도 이득이 일부 줄어든다.]]"
        % (
            c[0.1][0],
            c[0.5][0],
            c[1.0][0],
            f1(c[0.1][1]),
            f1(c[0.5][1]),
            f1(c[1.0][1]),
            f1(c[0.1][3]),
            f1(c[1.0][3]),
            f1(c[0.1][2]),
            f1(c[1.0][2]),
        )
    )
    B += efigure(
        "fig_mechanism.png",
        "정답 손실 가중치에 따른 로짓 표준편차, 평균 확신도, 정확도",
        "Logit std., mean confidence, and accuracy by cross-entropy weight",
    )
    ts = E.TEMP_SWEEP
    B += bp(
        "표 6은 base temperature τ에 따른 결과이다. [[정확도는 τ=2에서 가장 높았고 τ에 따라 최대 %s%%p 차이가 났다. "
        "반면 평균 확신도의 차이는 %s%%p에 그쳤다. 표준화한 로짓에 적용하는 온도는 학생 로짓의 크기를 정하지 않기 "
        "때문이다.]]" % (f1(ts[2][0] - ts[1][0]), f1(ts[4][1] - ts[1][1]))
    )
    B += etable(
        "Base temperature에 따른 Z-KD 결과 (FP32)",
        "Results of Z-KD by base temperature (FP32)",
        [["Base temp.", "Top-1 (%)", "Conf. (%)", "ECE (%)"]]
        + [[str(k), f1(v[0]), f1(v[1]), f1(v[2])] for k, v in ts.items()],
        [1104, 1104, 1104, 1104],
        hl_from=1,
    )
    # ---- 3.4
    B += [sub("3.4 양자화에 따른 정확도와 보정")]
    Q = E.QUANT
    B += bp(
        "표 7과 그림 3은 양자화 결과이다. [[w8a8에서는 모든 모델의 정확도 감소가 0.4%%p 이내였다. w4a8의 PTQ는 Z-KD의 "
        "정확도를 %s%%p 낮추었으나 QAT는 감소를 %s%%p로 줄였다. w4a4에서는 PTQ의 감소가 %s%%p로 커져 학습 없이 "
        "활성값까지 4비트로 줄이기는 어렵다. Z-KD는 모든 구성에서 정확도가 가장 높게 유지되었다.]]"
        % (
            f1(zk[0] - Q["Z-KD", "PTQ", "w4a8"][0]),
            f1(zk[0] - Q["Z-KD", "QAT", "w4a8"][0]),
            f1(zk[0] - Q["Z-KD", "PTQ", "w4a4"][0]),
        ),
        "[[보정 측면에서 KD, 대조군, Scratch는 비트가 낮아질수록 대체로 ECE가 증가하였다. 반대로 Z-KD의 ECE는 %s%%(FP32)에서 "
        "%s%%(w4a4 PTQ)로 감소하였다. 이는 보정이 좋아진 것이 아니라, 확신도는 낮은 값에 머문 채 정확도가 떨어져 "
        "둘의 간격이 줄었기 때문이다. 따라서 ECE 하나만으로 양자화 전후의 신뢰도를 비교하면 잘못 판단할 수 있다. "
        "AUROC는 모든 모델에서 비트가 낮을수록 감소하였다.]]"
        % (f1(zk[1]), f1(Q["Z-KD", "PTQ", "w4a4"][1])),
        "[[QAT에서 증류 손실 없이 정답 손실만 사용하면 Z-KD의 정확도는 w4a8에서 %s%%, w4a4에서 %s%%로, 증류를 유지한 "
        "경우(%s%%, %s%%)보다 낮았다.]]"
        % (
            f1(E.QAT_CE["w4a8"][0]),
            f1(E.QAT_CE["w4a4"][0]),
            f1(Q["Z-KD", "QAT", "w4a8"][0]),
            f1(Q["Z-KD", "QAT", "w4a4"][0]),
        ),
    )
    rows = [["Method", "Bits", "PTQ: Acc / ECE / AUROC", "QAT: Acc / ECE / AUROC"]]
    for m in E.METHODS:
        for i, b in enumerate(E.BITS):
            rows.append(
                [m if i == 0 else "", b]
                + [" / ".join(f1(x) for x in Q[m, mode, b]) for mode in ("PTQ", "QAT")]
            )
    B += etable(
        "양자화 모델의 정확도(%), ECE(%), AUROC(%) (3개 seed 평균)",
        "Accuracy, ECE, and AUROC (%) of quantized models (mean of three seeds)",
        rows,
        [900, 520, 1501, 1501],
        hl_from=2,
    )
    B += efigure(
        "fig_bits.png",
        "비트 구성에 따른 정확도와 AUROC",
        "Accuracy and AUROC by bit setting",
    )
    # ---- 3.5
    B += [sub("3.5 양자화에 따른 로짓 변화의 분해")]
    af = E.AFFINE
    B += bp(
        "표 8은 QAT 모델의 로짓 변화를 식 (28), (29)로 분해한 결과이다. [[비트가 낮아질수록 a의 평균이 1에서 멀어지고 "
        "샘플 간 편차가 커졌다. Z-KD는 w4a8에서 a의 평균이 %.2f, 표준편차가 %.2f였고, 로짓 변화의 %d%%가 크기와 이동으로 "
        "설명되었다. 표준 KD의 해당 값(%d%%)보다 크다. 식 (21)에 따라 이 부분은 표준화 판독에서 제거되므로, 표준화 "
        "판독의 효과는 Z-KD에서 더 클 것으로 해석된다.]]"
        % (
            af["Z-KD", "w4a8"][0],
            af["Z-KD", "w4a8"][1],
            af["Z-KD", "w4a8"][3],
            af["KD", "w4a8"][3],
        )
    )
    rows = [["Method", "Bits", "Mean a", "Std. a", "R^2", "η (%)"]]
    for (m, b), v in af.items():
        rows.append(
            [
                m if b == "w8a8" else "",
                b,
                "%.2f" % v[0],
                "%.2f" % v[1],
                "%.3f" % v[2],
                str(v[3]),
            ]
        )
    B += etable(
        "샘플별 일차식으로 분해한 로짓 변화 (QAT)",
        "Per-sample affine decomposition of logit change (QAT)",
        rows,
        [800, 700, 730, 700, 750, 742],
        hl_from=2,
    )
    # ---- 3.6
    B += [sub("3.6 전송 판단")]
    kd_gain = reuse["KD", "MSP+TS"][1][0] - reuse["KD", "Std."][1][0]
    ct_gain = reuse["KD w/o std.", "MSP+TS"][1][0] - reuse["KD w/o std.", "Std."][1][0]
    B += bp(
        "표 9와 그림 4는 32비트의 임계값을 재사용한 결과이며 목표 전송 비율 r*는 20%%이다. [[Z-KD를 w4a8로 양자화하면 "
        "MSP의 전송 비율은 %s%%p 늘어 목표의 20%%가 아니라 %s%%가 전송되었다. 온도 보정을 해도 편차는 %s%%p였다. "
        "표준화 판독의 편차는 %s%%p였고 pNorm과 함께 가장 작았다.]]"
        % (f1(d_msp), f1(20 + d_msp), f1(d_ts), f1(d_std)),
        "[[표준화 판독이 온도 보정 대비 줄인 편차는 w4a8에서 KD %s%%p, 대조군 %s%%p, Z-KD %s%%p였다. 효과가 Z-score "
        "증류 학생에 집중되므로, 표준화 판독이 모든 모델에 똑같이 유리한 것은 아니다. 로짓이 매우 작은 Z-KD에서는 "
        "같은 크기의 양자화 오차도 원래 확신도의 값을 크게 흔드는 것으로 해석된다.]]"
        % (f1(kd_gain), f1(ct_gain), f1(d_ts - d_std)),
    )
    rows = [["Method", "Readout", "w8a8", "w4a8", "w4a4"]]
    for m in ["KD", "KD w/o std.", "Z-KD"]:
        for i, name in enumerate(["MSP", "MSP+TS", "Std.", "pNorm"]):
            rows.append(
                [m if i == 0 else "", name]
                + ["+%s / %s" % (f1(d), f1(a)) for d, a in reuse[m, name]]
            )
    B += etable(
        "임계값 재사용 시 전송 비율 편차(%p) / 시스템 정확도(%) (QAT, r*=20%)",
        "Offloading ratio deviation (%p) / system accuracy (%) with the reused threshold (QAT, r*=20%)",
        rows,
        [900, 780, 914, 914, 914],
        hl_from=2,
    )
    B += efigure(
        "fig_offload.png",
        "판독 방식과 비트 구성에 따른 전송 비율 편차",
        "Offloading ratio deviation by readout and bit setting",
    )
    rf = E.OFFLOAD_REFIT
    B += bp(
        "표 9에서 편차가 큰 설정은 시스템 정확도가 높게 보일 수 있다. 서버로 더 많이 보냈기 때문이며, 통신 예산을 "
        "넘긴 결과이다. 공정한 비교를 위해 표 10은 모델마다 임계값을 다시 정해 전송 비율을 20%%로 맞춘 결과이다. "
        "[[Z-KD의 시스템 정확도는 FP32에서 %s%%, w4a8에서 %s%%, w4a4에서 %s%%로 모든 구성에서 가장 높았다. 즉 임계값을 "
        "다시 정할 수 있다면 Z-KD의 순위 정보는 압축 후에도 유용하다.]]"
        % (f1(rf["Z-KD"][0]), f1(rf["Z-KD"][2]), f1(rf["Z-KD"][3]))
    )
    B += etable(
        "임계값을 다시 정한 경우의 시스템 정확도(%) (Std., r*=20%)",
        "System accuracy (%) with re-fitted thresholds (Std., r*=20%)",
        [["Method", "FP32"] + E.BITS]
        + [[m] + [f1(x) for x in v] for m, v in rf.items()],
        [1222, 800, 800, 800, 800],
        hl_from=1,
    )
    sw = E.R_SWEEP
    B += bp(
        "[[목표 전송 비율을 10%%, 20%%, 30%%로 바꾸어도 경향은 같았다. Z-KD w4a8에서 온도 보정의 편차는 각각 %s, %s, "
        "%s%%p였고 표준화 판독은 %s, %s, %s%%p였다.]]"
        % tuple(f1(x) for x in sw["MSP+TS"] + sw["Std."]),
        "그림 5는 Z-KD의 신뢰도 곡선이다. [[MSP에서는 표본의 95% 이상이 확신도 0.1 미만 구간에 몰리지만 그 구간의 "
        "정확도는 약 75%이다. 좁은 구간에 값이 몰려 있으므로 임계값이 조금만 달라져도 전송 비율이 크게 변한다. "
        "표준화 판독은 확신도를 전체 구간에 펼치고 대각선에 가깝게 만들며, w4a8에서도 이 모양이 유지된다.]]",
    )
    B += efigure(
        "fig_reliability.png",
        "Z-KD의 판독 방식별 신뢰도 곡선",
        "Reliability diagrams of Z-KD by readout",
    )
    # ---- 3.7
    B += [sub("3.7 논의")]
    B += bp(
        "[[첫째, Z-score 증류 모델의 softmax 값을 그대로 확신도로 써서는 안 된다. 절대 임계값(예: 확신도 0.8 미만이면 "
        "전송)을 사용하면 거의 모든 입력이 전송된다. 둘째, 압축 후 임계값을 다시 정할 수 없는 환경에서는 표준화 "
        "판독을 쓰는 것이 전송 비율을 지키는 데 유리하다. 셋째, 압축 후 보정을 점검할 때는 ECE와 함께 AUROC와 실제 "
        "전송 비율을 확인해야 한다.]]",
        "임계값을 모델마다 다시 정하고 전송 비율을 고정하면, 전송 대상은 확신도의 순서로만 정해진다. 이 경우에는 ECE가 "
        "커도 전송 결과가 달라지지 않는다. 본 논문의 처방이 의미를 갖는 것은 32비트에서 정한 값을 그대로 배포하거나, "
        "기기마다 보정 데이터를 확보하기 어려운 경우이다.",
        "타당성의 한계도 있다. 교사-학생 한 쌍과 한 데이터셋의 결과이므로 다른 구조에서 같은 크기의 효과가 나타나는지는 "
        "알 수 없다. 보정용 데이터는 시험 데이터에서 분리한 것이다. 양자화는 32비트 연산으로 흉내 낸 것이며 정수 "
        "연산 장치의 반올림 방식과 다를 수 있다. 서버 모델은 항상 사용할 수 있다고 가정하였고 무선 채널의 손실과 "
        "지연은 고려하지 않았다.",
    )
    # ------------------------------------------------------------ IV
    B += [blank(), T[44]]
    B += bp(
        "본 논문은 Z-score 로짓 표준화 지식 증류의 손실이 학생 로짓의 크기와 이동을 제약하지 않는다는 성질에서 출발하여, "
        "로짓 크기 방향의 기울기가 정답 손실에서만 나온다는 것을 보였다. 이어서 이 학생을 양자화했을 때의 확신도와 "
        "서버 전송 판단을 분석하였다.",
        "[[실험 결과, Z-score 증류 학생은 정확도(%s%%)와 정답 구분력이 가장 높았지만 평균 확신도가 %s%%인 심한 과소 "
        "확신을 보였고, 이는 정답 손실 가중치를 키우면 완화되었다. 32비트에서 정한 임계값을 양자화 모델에 재사용하면 "
        "전송 비율이 목표에서 크게 벗어났으나, 학습 때와 같이 로짓을 표준화하여 읽으면 w4a8의 편차가 %s%%p에서 %s%%p로 "
        "줄었다. 따라서 Z-score 증류 모델을 협력 추론에 사용할 때는 표준화 판독을 사용하고, 압축 후 전송 비율을 "
        "확인하는 것이 바람직하다.]]" % (f1(zk[0]), f1(zk[2]), f1(d_ts), f1(d_std)),
        "향후에는 다른 데이터셋과 교사-학생 구조, 실제 정수 연산 하드웨어, 무선 채널을 포함한 협력 추론 환경에서 "
        "결과를 확인할 필요가 있다.",
    )
    return B


# ================================================================ references
def journal(authors, title, name, rest):
    return [("%s, “%s,” " % (authors, title), 0), (name, 1), (", %s" % rest, 0)]


def plain(text):
    return [(text, 0)]


doi = "(https://doi.org/%s)"
JKICS = "J. Korean Inst. Commun. Inf. Sci."
REFS.update(
    {
        "mcunet": plain(
            "J. Lin, W.-M. Chen, Y. Lin, J. Cohn, C. Gan, and S. Han, “MCUNet: Tiny deep learning on IoT "
            "devices,” in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), 2020. "
            + doi
            % "10.48550/arXiv.2007.10319"
        ),
        "nagel": plain(
            "M. Nagel, M. Fournarakis, R. A. Amjad, Y. Bondarenko, M. van Baalen, and T. Blankevoort, “A white "
            "paper on neural network quantization,” arXiv preprint arXiv:2106.08295, Jun. 2021. "
            + doi
            % "10.48550/arXiv.2106.08295"
        ),
        "branchy": plain(
            "S. Teerapittayanon, B. McDanel, and H. T. Kung, “BranchyNet: Fast inference via early exiting "
            "from deep neural networks,” in Proc. 23rd Int. Conf. Pattern Recognit. (ICPR), pp. 2464-2469, "
            "Cancun, Mexico, Dec. 2016. " + doi % "10.1109/ICPR.2016.7900006"
        ),
        "ddnn": plain(
            "S. Teerapittayanon, B. McDanel, and H. T. Kung, “Distributed deep neural networks over the cloud, "
            "the edge and end devices,” in Proc. IEEE 37th Int. Conf. Distrib. Comput. Syst. (ICDCS), "
            "pp. 328-339, Atlanta, GA, USA, Jun. 2017. "
            + doi
            % "10.1109/ICDCS.2017.226"
        ),
        "choimec": journal(
            "H.-H. Choi",
            "Cooperative inference and resource optimization based on confidence in "
            "multi-device mobile edge computing systems",
            JKICS,
            "vol. 51, no. 2, pp. 312-323, Feb. 2026. "
            + doi % "10.7840/kics.2026.51.2.312",
        ),
        "xiaq": plain(
            "G. Xia, S. Ha, T. Azevedo, and P. Maji, “An underexplored dilemma between confidence and "
            "calibration in quantized neural networks,” in NeurIPS Workshop on I (Still) Can't Believe It's "
            "Not Better, 2021. " + doi % "10.48550/arXiv.2111.08163"
        ),
        "dkd": plain(
            "B. Zhao, Q. Cui, R. Song, Y. Qiu, and J. Liang, “Decoupled knowledge distillation,” in Proc. "
            "IEEE/CVF Conf. Comput. Vision and Pattern Recognit. (CVPR), pp. 11943-11952, New Orleans, LA, USA, "
            "Jun. 2022. " + doi % "10.1109/CVPR52688.2022.01165"
        ),
        "stanton": plain(
            "S. Stanton, P. Izmailov, P. Kirichenko, A. A. Alemi, and A. G. Wilson, “Does knowledge "
            "distillation really work?,” in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), 2021. "
            + doi
            % "10.48550/arXiv.2106.05945"
        ),
        "tcal": journal(
            "S. Kim, S. Park, J. Lee, and N. Kwak",
            "The role of teacher calibration in knowledge distillation",
            "IEEE Access",
            "vol. 13, pp. 115548-115557, 2025. " + doi % "10.1109/ACCESS.2025.3585106",
        ),
        "luminet": journal(
            "M. I. Hossain, M. M. L. Elahi, S. Ramasinghe, A. Cheraghian, F. Rahman, N. Mohammed, and "
            "S. Rahman",
            "LumiNet: Perception-driven knowledge distillation via statistical logit "
            "calibration",
            "Trans. Mach. Learn. Res.",
            "Aug. 2025. " + doi % "10.48550/arXiv.2310.03669",
        ),
        "galil": plain(
            "I. Galil, M. Dabbah, and R. El-Yaniv, “What can we learn from the selective prediction and "
            "uncertainty estimation performance of 523 ImageNet classifiers,” in Proc. Int. Conf. Learn. "
            "Represent. (ICLR), 2023. " + doi % "10.48550/arXiv.2302.11874"
        ),
        "swnq": journal(
            "G.-W. Ban and J. Yoo",
            "SWNQ: Scaled weight normalization based post-training quantization method",
            JKICS,
            "vol. 46, no. 3, pp. 583-590, Mar. 2021. "
            + doi % "10.7840/kics.2021.46.3.583",
        ),
        "mpq": journal(
            "H.-S. Lee, M.-K. Jung, and K. Son",
            "Sparsification and sparsity-preserving PSD correction for "
            "cross-layer aware mixed-precision quantization",
            JKICS,
            "vol. 51, no. 4, pp. 884-894, Apr. 2026. "
            + doi % "10.7840/kics.2026.51.4.884",
        ),
        "logitnorm": plain(
            "H. Wei, R. Xie, H. Cheng, L. Feng, B. An, and Y. Li, “Mitigating neural network "
            "overconfidence with logit normalization,” in Proc. 39th Int. Conf. Mach. Learn. (ICML), "
            "pp. 23631-23644, Baltimore, MD, USA, Jul. 2022. "
            "(https://proceedings.mlr.press/v162/wei22d.html)"
        ),
        "xials": plain(
            "G. Xia, O. Laurent, G. Franchi, and C.-S. Bouganis, “Towards understanding why label smoothing "
            "degrades selective classification and how to fix it,” in Proc. Int. Conf. Learn. Represent. "
            "(ICLR), 2025. " + doi % "10.48550/arXiv.2403.14715"
        ),
    }
)


# ================================================================ assembly
def retitle(p, text):
    set_runs(p, runs_from(text, base_rpr(p)))


new_body = build_body() + references()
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
notice = para_like(title_ps[2])
notice.extend(runs_from("[[%s]]" % NOTICE, base_rpr(title_ps[6], -1)))
title_ps[2].addprevious(notice)
fill_equations()

sect = body[-1]
assert sect.tag == q("w:sectPr")
head = T[:4]
tail = copy.deepcopy(T[71])
for child in list(body):
    body.remove(child)
body.extend(head + new_body + [tail, sect])

hdr = etree.fromstring(zin.read("word/header1.xml"))
target_p = next(
    p
    for p in hdr.iter(q("w:p"))
    if "논문제목" in "".join(t.text or "" for t in p.iter(q("w:t")))
)
texts = list(target_p.iter(q("w:t")))
texts[0].text = "".join(t.text or "" for t in texts).replace("논문제목", TITLE_KO)
texts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
for t_ in texts[1:]:
    t_.text = ""

IMG = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
rels = zin.read("word/_rels/document.xml.rels").decode()
rels = rels.replace(
    "</Relationships>",
    "".join(
        '<Relationship Id="%s" Type="%s" Target="media/%s"/>' % (rid, IMG, name)
        for rid, name in PICS
    )
    + "</Relationships>",
)
ctypes = zin.read("[Content_Types].xml").decode()
if 'Extension="png"' not in ctypes:
    ctypes = ctypes.replace(
        "<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1
    )

for e in body.iter():
    for name in ("paraId", "textId"):
        e.attrib.pop("{%s}%s" % (W14, name), None)


def xml(e):
    return etree.tostring(e, xml_declaration=True, encoding="UTF-8", standalone=True)


changed = {
    "word/document.xml": xml(doc),
    "word/header1.xml": xml(hdr),
    "word/_rels/document.xml.rels": rels.encode(),
    "[Content_Types].xml": ctypes.encode(),
}
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        zout.writestr(info, changed.get(info.filename, zin.read(info.filename)))
    for _, name in PICS:
        zout.write(FIGDIR / name, "word/media/" + name)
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
