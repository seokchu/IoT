# Build the Project 2 report as one HWPX file: section 0 = course cover page (rebuilt from the cover
# docx), section 1 = paper in the 한국전기전자학회 journal template (sample paper, styles kept as is).
# Usage: python3 build_ikeee_hwpx.py            -> report with cover (needs the cover docx)
#        python3 build_ikeee_hwpx.py --no-cover -> paper only (public repository copy)
# Set IKEEE_CORRESP_EMAIL to print the corresponding-author e-mail.
import copy
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

import docx
from lxml import etree
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import MathTextParser

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import content_ikeee as C

SRC = ROOT / "전기전자공학회_최종투고(샘플).hwpx"
COVER = ROOT.parent / "Paper Review" / "[사물인터넷]_Project2_최종보고서_표지_8팀.docx"
WITH_COVER = "--no-cover" not in sys.argv
VERSION = "v3"  # v1 = 2026-12-04 (threshold reuse), v2 = 2026-12-14 (self-scaled confidence), v3 = 2026-12-14 (lite scope: Paper Review runs)
OUT = (
    ROOT / ("[사물인터넷]_Project2_보고서_초안_%s_오전반_8팀(밭밭특공대).hwpx" % VERSION)
    if WITH_COVER
    else HERE / ("draft_ikeee_%s.hwpx" % VERSION)
)
FIGDIR = ROOT / "figures" / "clean"
V2 = json.loads((HERE / "content_v2.json").read_text(encoding="utf-8"))

NS = {
    "hp": "http://www.hancom.co.kr/hwpml/2011/paragraph",
    "hs": "http://www.hancom.co.kr/hwpml/2011/section",
    "hc": "http://www.hancom.co.kr/hwpml/2011/core",
    "hh": "http://www.hancom.co.kr/hwpml/2011/head",
}


def q(tag):
    p, t = tag.split(":")
    return "{%s}%s" % (NS[p], t)


zin = zipfile.ZipFile(SRC)
sec = etree.fromstring(zin.read("Contents/section0.xml"))
HDR = [zin.read("Contents/header.xml").decode("utf-8")]
TPL = list(sec)  # template paragraphs by index

COL_W = (48190 - 2270) // 2  # text width of one column (HWPUNIT)
_id = [1500000000]


def new_id():
    _id[0] += 1
    return str(_id[0])


# ---------------------------------------------------------------- header additions
def add_item(group, xml_fn):
    """Append one item to a header group (charProperties, paraProperties, ...) and return its id."""
    h = HDR[0]
    cnt = int(re.search(r'<hh:%s itemCnt="(\d+)"' % group, h).group(1))
    block = re.search(r"<hh:%s .*?</hh:%s>" % (group, group), h, re.DOTALL).group(0)
    tag = {
        "charProperties": "charPr",
        "paraProperties": "paraPr",
        "borderFills": "borderFill",
        "tabProperties": "tabPr",
    }[group]
    n = (
        max(int(i) for i in re.findall(r'<hh:%s id="(\d+)"' % tag, block)) + 1
    )  # borderFill ids start at 1
    h = h.replace("</hh:%s>" % group, xml_fn(n) + "</hh:%s>" % group, 1)
    h = h.replace(
        '<hh:%s itemCnt="%d"' % (group, cnt),
        '<hh:%s itemCnt="%d"' % (group, cnt + 1),
        1,
    )
    HDR[0] = h
    return n


def para_pr(align="CENTER", line=130, prev=0, nxt=0, tab=0, border=1, offset_bottom=0):
    def margin(k):
        return (
            '<hh:margin><hc:intent value="0" unit="HWPUNIT"/><hc:left value="0" unit="HWPUNIT"/>'
            '<hc:right value="0" unit="HWPUNIT"/><hc:prev value="%d" unit="HWPUNIT"/>'
            '<hc:next value="%d" unit="HWPUNIT"/></hh:margin>'
            '<hh:lineSpacing type="PERCENT" value="%d" unit="HWPUNIT"/>'
            % (prev * k, nxt * k, line)
        )

    return lambda n: (
        '<hh:paraPr id="%d" tabPrIDRef="%d" condense="0" fontLineHeight="0" snapToGrid="1" '
        'suppressLineNumbers="0" checked="0"><hh:align horizontal="%s" vertical="BASELINE"/>'
        '<hh:heading type="NONE" idRef="0" level="0"/><hh:breakSetting breakLatinWord="KEEP_WORD" '
        'breakNonLatinWord="KEEP_WORD" widowOrphan="0" keepWithNext="0" keepLines="0" pageBreakBefore="0" '
        'lineWrap="BREAK"/><hh:autoSpacing eAsianEng="0" eAsianNum="0"/><hp:switch><hp:case '
        'hp:required-namespace="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar">%s</hp:case>'
        '<hp:default>%s</hp:default></hp:switch><hh:border borderFillIDRef="%d" offsetLeft="0" '
        'offsetRight="0" offsetTop="0" offsetBottom="%d" connect="0" ignoreMargin="0"/></hh:paraPr>'
        % (n, tab, align, margin(1), margin(2), border, offset_bottom)
    )


def char_pr(pt, color="#000000", bold=False, font=1):
    langs = ("hangul", "latin", "hanja", "japanese", "other", "symbol", "user")
    attrs = lambda v: " ".join('%s="%s"' % (lang, v) for lang in langs)
    return lambda n: (
        '<hh:charPr id="%d" height="%d" textColor="%s" shadeColor="none" useFontSpace="0" useKerning="0" '
        'symMark="NONE" borderFillIDRef="2"><hh:fontRef %s/><hh:ratio %s/><hh:spacing %s/><hh:relSz %s/>'
        '<hh:offset %s/>%s<hh:underline type="NONE" shape="SOLID" color="#000000"/><hh:strikeout '
        'shape="NONE" color="#000000"/><hh:outline type="NONE"/><hh:shadow type="NONE" color="#B2B2B2" '
        'offsetX="10" offsetY="10"/></hh:charPr>'
        % (
            n,
            int(pt * 100),
            color,
            attrs(font),
            attrs(100),
            attrs(0),
            attrs(100),
            attrs(0),
            "<hh:bold/>" if bold else "",
        )
    )


def border_fill(sides, width="0.25 mm", color="#000000", fill=None):
    def b(side):
        t = "SOLID" if side in sides else "NONE"
        return '<hh:%sBorder type="%s" width="%s" color="%s"/>' % (
            side,
            t,
            width if t == "SOLID" else "0.1 mm",
            color if t == "SOLID" else "#000000",
        )

    brush = (
        '<hc:fillBrush><hc:winBrush faceColor="%s" hatchColor="#FF000000" alpha="0"/></hc:fillBrush>'
        % fill
        if fill
        else ""
    )
    return lambda n: (
        '<hh:borderFill id="%d" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
        '<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
        "%s%s%s%s"
        '<hh:diagonal type="NONE" width="0.1 mm" color="none"/>%s</hh:borderFill>'
        % (n, b("left"), b("right"), b("top"), b("bottom"), brush)
    )


# equation paragraph style: centre tab in the column, right tab for the number
def tab_item(pos, typ):
    return (
        '<hp:switch><hp:case hp:required-namespace="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar">'
        '<hh:tabItem pos="%d" type="%s" leader="NONE" unit="HWPUNIT"/></hp:case><hp:default>'
        '<hh:tabItem pos="%d" type="%s" leader="NONE"/></hp:default></hp:switch>'
        % (pos, typ, 2 * pos, typ)
    )


EQ_TAB = add_item(
    "tabProperties",
    lambda n: (
        '<hh:tabPr id="%d" autoTabLeft="0" autoTabRight="0">%s%s</hh:tabPr>'
        % (n, tab_item(COL_W // 2, "CENTER"), tab_item(COL_W - 40, "RIGHT"))
    ),
)
EQ_PARA = add_item("paraProperties", para_pr("LEFT", 130, 300, 300, tab=EQ_TAB))


# ---------------------------------------------------------------- numbering and citations
LABELS = {}
counts = {"eq": 0, "tab": 0, "fig": 0}
for b in C.BODY:
    kind = b[0]
    if kind == "eq":
        counts["eq"] += 1
        LABELS["eq:" + b[1]] = counts["eq"]
    elif kind in ("table", "ctable"):
        counts["tab"] += 1
        LABELS["tab:" + b[1]] = counts["tab"]
    elif kind == "fig":
        counts["fig"] += 1
        LABELS["fig:" + b[1]] = counts["fig"]

CITES = []


def cite(text):
    def num(m):
        nums = []
        for k in m.group(1).split(","):
            if k not in CITES:
                CITES.append(k)
            nums.append(CITES.index(k) + 1)
        return "[%s]" % ", ".join(map(str, sorted(nums)))

    return re.sub(r"\{([a-z]+(?:,[a-z]+)*)\}", num, text)


# final consonant of the Korean reading of the last digit: True = 받침, "ㄹ" = ㄹ받침
BATCHIM = {
    "0": True,
    "1": "ㄹ",
    "2": False,
    "3": True,
    "4": False,
    "5": False,
    "6": True,
    "7": "ㄹ",
    "8": "ㄹ",
    "9": False,
}
PAIRS = [("으로", "로"), ("은", "는"), ("을", "를"), ("과", "와"), ("이", "가")]


def xref(text):
    def rep(m):
        kind, n = m.group(1), LABELS[m.group(1) + ":" + m.group(2)]
        word = {"eq": "(%d)", "tab": "표 %d", "fig": "그림 %d"}[kind] % n
        rest = m.group(3)
        b = BATCHIM[str(n)[-1]]
        for full, short in PAIRS:
            for cand in (full, short):
                if rest.startswith(cand) and not (
                    cand == "이" and rest[1:2] not in ("", " ", ",", ".")
                ):
                    if full == "으로":
                        pick = "로" if (b is False or b == "ㄹ") else "으로"
                    else:
                        pick = full if b else short
                    return word + pick + rest[len(cand) :]
        return word + rest

    return re.sub(r"\{(eq|tab|fig):([a-z0-9]+)\}([^\s{]*)", rep, text)


def prose(text):
    return cite(xref(text))


# ---------------------------------------------------------------- paragraph helpers
def strip_cache(el):
    for e in list(el.iter(q("hp:linesegarray"))):
        e.getparent().remove(e)


def text_para(tpl_idx, text, char=None):
    p = copy.deepcopy(TPL[tpl_idx])
    strip_cache(p)
    runs = p.findall(q("hp:run"))
    keep = runs[0]
    for r in runs[1:]:
        p.remove(r)
    for c in list(keep):
        keep.remove(c)
    if char is not None:
        keep.set("charPrIDRef", str(char))
    etree.SubElement(keep, q("hp:t")).text = text
    return p


def blank(tpl_idx=18):
    return text_para(tpl_idx, "")


def set_runs(p, parts):
    """Replace the runs of p with (charPrIDRef, text) parts."""
    strip_cache(p)
    for r in p.findall(q("hp:run")):
        p.remove(r)
    for cp, text in parts:
        r = etree.SubElement(p, q("hp:run"), {"charPrIDRef": str(cp)})
        etree.SubElement(r, q("hp:t")).text = text


def new_para(para_id, parts=()):
    p = etree.Element(
        q("hp:p"),
        {
            "id": "0",
            "paraPrIDRef": str(para_id),
            "styleIDRef": "0",
            "pageBreak": "0",
            "columnBreak": "0",
            "merged": "0",
        },
    )
    for cp, text in parts:
        r = etree.SubElement(p, q("hp:run"), {"charPrIDRef": str(cp)})
        etree.SubElement(r, q("hp:t")).text = text
    return p


# ---------------------------------------------------------------- equations
MT = MathTextParser("path")
FP = FontProperties(family="serif", size=10)


def eq_size(latex):
    w, h, d, _, _ = MT.parse("$%s$" % latex, dpi=72, prop=FP)
    width, height = int(w * 100 * 1.12) + 200, int(h * 100 * 1.15) + 100
    base = max(50, min(95, int(100 * (h - d) / h)))
    return width, height, base


def eq_para(label):
    latex, script = C.EQ[label]
    w, h, base = eq_size(latex)
    p = new_para(EQ_PARA)
    r1 = etree.SubElement(p, q("hp:run"), {"charPrIDRef": "39"})
    t1 = etree.SubElement(r1, q("hp:t"))
    etree.SubElement(
        t1,
        q("hp:tab"),
        {"width": str(max(100, COL_W // 2 - w // 2)), "leader": "0", "type": "3"},
    )
    r2 = etree.SubElement(p, q("hp:run"), {"charPrIDRef": "39"})
    eq = etree.SubElement(
        r2,
        q("hp:equation"),
        {
            "id": new_id(),
            "zOrder": "0",
            "numberingType": "EQUATION",
            "textWrap": "TOP_AND_BOTTOM",
            "textFlow": "BOTH_SIDES",
            "lock": "0",
            "dropcapstyle": "None",
            "version": "Equation Version 60",
            "baseLine": str(base),
            "baseUnit": "1000",
            "textColor": "#000000",
            "lineMode": "CHAR",
            "font": "HYhwpEQ",
        },
    )
    etree.SubElement(
        eq,
        q("hp:sz"),
        {
            "width": str(w),
            "widthRelTo": "ABSOLUTE",
            "height": str(h),
            "heightRelTo": "ABSOLUTE",
            "protect": "0",
        },
    )
    etree.SubElement(
        eq,
        q("hp:pos"),
        {
            "treatAsChar": "1",
            "affectLSpacing": "0",
            "flowWithText": "1",
            "allowOverlap": "0",
            "holdAnchorAndSO": "0",
            "vertRelTo": "PARA",
            "horzRelTo": "PARA",
            "vertAlign": "TOP",
            "horzAlign": "LEFT",
            "vertOffset": "0",
            "horzOffset": "0",
        },
    )
    etree.SubElement(
        eq, q("hp:outMargin"), {"left": "56", "right": "56", "top": "0", "bottom": "0"}
    )
    etree.SubElement(eq, q("hp:shapeComment")).text = "수식입니다."
    etree.SubElement(eq, q("hp:script")).text = script
    r3 = etree.SubElement(p, q("hp:run"), {"charPrIDRef": "39"})
    t3 = etree.SubElement(r3, q("hp:t"))
    etree.SubElement(
        t3, q("hp:tab"), {"width": "1000", "leader": "0", "type": "2"}
    ).tail = "(%d)" % LABELS["eq:" + label]
    return p


# ---------------------------------------------------------------- tables (template style)
TBL_P = TPL[98]
TBL = TBL_P.find(".//" + q("hp:tbl"))
TC_HEAD, TC_FIRST, TC_BODY = (tr.find(q("hp:tc")) for tr in TBL.findall(q("hp:tr"))[:3])
TBL_W = 21990
ROW_H = 1000


def make_cell(tpl, text, col, row, width):
    tc = copy.deepcopy(tpl)
    strip_cache(tc)
    p = tc.find(".//" + q("hp:p"))
    for extra in p.getparent().findall(q("hp:p"))[1:]:
        p.getparent().remove(extra)
    run = p.find(q("hp:run"))
    for c in list(run):
        run.remove(c)
    for r in p.findall(q("hp:run"))[1:]:
        p.remove(r)
    etree.SubElement(run, q("hp:t")).text = text
    tc.find(q("hp:cellAddr")).attrib.update({"colAddr": str(col), "rowAddr": str(row)})
    tc.find(q("hp:cellSz")).attrib.update({"width": str(width), "height": str(ROW_H)})
    return tc


def table_block(label, en, ko, rows, widths):
    n = LABELS["tab:" + label]
    out = [
        text_para(85, "Table %d. %s" % (n, en)),
        text_para(97, "표 %d. %s" % (n, ko)),
    ]
    scale = TBL_W / sum(widths)
    ws = [int(w * scale) for w in widths]
    ws[-1] += TBL_W - sum(ws)
    p = copy.deepcopy(TBL_P)
    strip_cache(p)
    tbl = p.find(".//" + q("hp:tbl"))
    tbl.set("id", new_id())
    tbl.set("rowCnt", str(len(rows)))
    tbl.set("colCnt", str(len(rows[0])))
    tbl.find(q("hp:sz")).attrib.update(
        {"width": str(TBL_W), "height": str(ROW_H * len(rows))}
    )
    for tr in tbl.findall(q("hp:tr")):
        tbl.remove(tr)
    for r, row in enumerate(rows):
        tr = etree.SubElement(tbl, q("hp:tr"))
        tpl = TC_HEAD if r == 0 else TC_FIRST if r == 1 else TC_BODY
        for c, cell in enumerate(row):
            tr.append(make_cell(tpl, prose(cell), c, r, ws[c]))
    return out + [p, blank(99)]


V2_TABLES = {b["ko"]: b for b in V2["body"] if b["kind"] == "table"}

# ---------------------------------------------------------------- figures
PIC_P = TPL[114]
BIN = []  # (item id, file)


def figure_block(label, file, en, ko):
    path = FIGDIR / file
    item = "image%d" % (7 + len(BIN))
    BIN.append((item, path))
    pw, ph = struct.unpack(">II", path.read_bytes()[16:24])
    w = 21785
    h = int(w * ph / pw)
    dw, dh = pw * 75 // 8, ph * 75 // 8  # 600 dpi image -> 75 HWPUNIT per 96-dpi pixel
    p = copy.deepcopy(PIC_P)
    strip_cache(p)
    pic = p.find(".//" + q("hp:pic"))
    pid = new_id()
    pic.set("id", pid)
    pic.set("instid", pid)
    for tag in ("hp:sz", "hp:orgSz", "hp:curSz"):
        pic.find(q(tag)).attrib.update({"width": str(w), "height": str(h)})
    pic.find(q("hp:rotationInfo")).attrib.update(
        {"centerX": str(w // 2), "centerY": str(h // 2)}
    )
    for pt, (x, y) in zip(pic.find(q("hp:imgRect")), [(0, 0), (w, 0), (w, h), (0, h)]):
        pt.attrib.update({"x": str(x), "y": str(y)})
    pic.find(q("hp:imgClip")).attrib.update(
        {"left": "0", "top": "0", "right": str(dw), "bottom": str(dh)}
    )
    pic.find(q("hp:imgDim")).attrib.update({"dimwidth": str(dw), "dimheight": str(dh)})
    pic.find(q("hc:img")).set("binaryItemIDRef", item)
    n = LABELS["fig:" + label]
    return [
        p,
        text_para(116, "Fig. %d. %s" % (n, en)),
        text_para(117, "그림 %d. %s" % (n, ko)),
        blank(118),
    ]


# ---------------------------------------------------------------- paper body
body = []
for b in C.BODY:
    kind = b[0]
    if kind == "head":
        if body:
            body.append(blank(13))
        body.append(text_para(14, b[1]))
    elif kind == "sub":
        body += [blank(18), text_para(16, b[1])]
    elif kind == "p":
        body.append(text_para(17, prose(b[1])))
    elif kind == "eq":
        body.append(eq_para(b[1]))
    elif kind == "ctable":
        body += table_block(*b[1:])
    elif kind == "table":
        _, label, v2_ko, en, ko = b
        v = V2_TABLES[v2_ko]
        body += table_block(label, en, ko, v["rows"], v["widths"])
    elif kind == "fig":
        body += figure_block(*b[1:])

REFS = {**V2["refs_by_key"], **C.REFS_EXTRA}


def journal_ref(text):
    text = re.sub(r"\(https://doi\.org/([^)]+)\)", r"DOI: \1", text)
    return re.sub(r"\((https?://[^)]+)\)", r"\1", text)


body += [text_para(150, ""), text_para(151, "References")]
assert set(CITES) == set(REFS), set(CITES) ^ set(REFS)
for n, k in enumerate(CITES, 1):
    body.append(text_para(152, "[%d] %s" % (n, journal_ref(REFS[k]))))

# ---------------------------------------------------------------- title block and footnote box
title_cell = TPL[0].find(".//" + q("hp:tbl")).find(".//" + q("hp:subList"))
tps = title_cell.findall(q("hp:p"))
set_runs(tps[0], [(4, C.TITLE_KO[0])])
set_runs(tps[1], [(4, C.TITLE_KO[1])])
set_runs(tps[2], [(5, C.TITLE_EN)])
ko_names, en_names = [], []
for i, (k, e) in enumerate(C.AUTHORS):
    star = [(9, "★")] if i == 0 else []
    sep = i < len(C.AUTHORS) - 1
    ko_names += [(7, k), (8, "*")] + star + ([(8, ", ")] if sep else [])
    en_names += [(11, e), (8, "*")] + star + ([(11, ", ")] if sep else [])
set_runs(tps[4], ko_names)
set_runs(tps[6], en_names)
set_runs(tps[10], [(17, C.ABS_EN)])
set_runs(tps[14], [(23, C.ABS_KO)])
set_runs(tps[16], [(24, "Key words : "), (25, C.KEY_EN)])
for p in title_cell.iter(q("hp:p")):
    strip_cache(p)

fcell = TPL[1].find(".//" + q("hp:subList"))
fps = fcell.findall(q("hp:p"))
set_runs(fps[0], [(23, C.AFFIL)])
set_runs(fps[3], [(30, C.CORRESP)])
for i in (
    1,
    4,
    5,
    6,
    7,
):  # second affiliation, second e-mail, acknowledgment, manuscript dates
    fcell.remove(fps[i])
for p in fcell.iter(q("hp:p")):
    strip_cache(p)

# ---------------------------------------------------------------- biography
bios = []
for idx, (name, line) in zip((179, 181, 183), C.BIOS):
    p = copy.deepcopy(TPL[idx])
    strip_cache(p)
    tbl = p.find(".//" + q("hp:tbl"))
    tbl.set("id", new_id())
    rows = tbl.findall(q("hp:tr"))
    set_runs(rows[0].find(".//" + q("hp:subList")).findall(q("hp:p"))[-1], [(95, name)])
    photo_cell, info_cell = rows[1].findall(q("hp:tc"))
    for pic in list(photo_cell.iter(q("hp:pic"))):
        pic.getparent().remove(pic)
    for cell, text in ((info_cell, line), (rows[2].find(q("hp:tc")), "")):
        sub = cell.find(q("hp:subList"))
        ps = sub.findall(q("hp:p"))
        set_runs(ps[0], [(23, text)])
        for extra in ps[1:]:
            sub.remove(extra)
    bios.append(p)
tail = [copy.deepcopy(TPL[i]) for i in (177, 178)] + [
    bios[0],
    copy.deepcopy(TPL[180]),
    bios[1],
    copy.deepcopy(TPL[182]),
    bios[2],
]
for p in tail:
    strip_cache(p)

head = [TPL[0], TPL[1], copy.deepcopy(TPL[2]), copy.deepcopy(TPL[3])]
for p in head:
    strip_cache(p)
for child in list(sec):
    sec.remove(child)
for p in head + body + tail:
    sec.append(p)
assert not list(sec.iter(q("hp:linesegarray")))
assert len(list(sec.iter(q("hp:pic")))) == len(BIN)


# ---------------------------------------------------------------- cover section (from the cover docx)
def build_cover():
    d = docx.Document(str(COVER))
    navy, dark, grey, light = "#1F3A5F", "#1F2A3A", "#5A6474", "#A0A7B2"
    cp = {
        "top": add_item("charProperties", char_pr(9.5, grey)),
        "title": add_item("charProperties", char_pr(26, navy, bold=True)),
        "note": add_item("charProperties", char_pr(9, "#7A8494")),
        "label": add_item("charProperties", char_pr(10.5, dark, bold=True)),
        "label_sub": add_item("charProperties", char_pr(8.5, grey)),
        "value": add_item("charProperties", char_pr(10.5)),
        "guide": add_item("charProperties", char_pr(8.5, light)),
        "foot": add_item("charProperties", char_pr(11, navy, bold=True)),
    }
    bf_rule = add_item("borderFills", border_fill({"bottom"}, "0.5 mm", navy))
    bf_label = add_item(
        "borderFills",
        border_fill(
            {"left", "right", "top", "bottom"}, "0.25 mm", "#8C9BB0", "#E8EDF4"
        ),
    )
    bf_value = add_item(
        "borderFills",
        border_fill({"left", "right", "top", "bottom"}, "0.25 mm", "#8C9BB0"),
    )
    pp = {
        "top": add_item("paraProperties", para_pr("CENTER", 130, 0, 600)),
        "title": add_item("paraProperties", para_pr("CENTER", 130, 0, 400)),
        "note": add_item(
            "paraProperties",
            para_pr("CENTER", 130, 0, 1800, border=bf_rule, offset_bottom=1000),
        ),
        "cell_c": add_item("paraProperties", para_pr("CENTER", 130)),
        "cell_l": add_item("paraProperties", para_pr("LEFT", 130)),
        "foot": add_item("paraProperties", para_pr("CENTER", 130, 1200, 0)),
    }

    first = new_para(pp["top"])
    run0 = etree.SubElement(first, q("hp:run"), {"charPrIDRef": str(cp["top"])})
    sp = copy.deepcopy(TPL[0].find(q("hp:run")).find(q("hp:secPr")))
    sp.find(q("hp:pagePr")).find(q("hp:margin")).attrib.update(
        {
            "header": "3540",
            "footer": "3540",
            "left": "5670",
            "right": "5670",
            "top": "5670",
            "bottom": "5000",
        }
    )
    run0.append(sp)
    ctrl = etree.SubElement(run0, q("hp:ctrl"))
    etree.SubElement(
        ctrl,
        q("hp:colPr"),
        {
            "id": "",
            "type": "NEWSPAPER",
            "layout": "LEFT",
            "colCount": "1",
            "sameSz": "1",
            "sameGap": "0",
        },
    )
    paras = d.paragraphs
    first.append(
        etree.fromstring(
            etree.tostring(new_para(0, [(cp["top"], paras[0].text)]).find(q("hp:run")))
        )
    )
    out = [
        first,
        new_para(pp["title"], [(cp["title"], paras[1].text)]),
        new_para(pp["note"], [(cp["note"], paras[2].text)]),
    ]

    widths = (11500, 36690)
    trows = d.tables[0].rows
    tbl_p = new_para(pp["cell_c"])
    trun = etree.SubElement(tbl_p, q("hp:run"), {"charPrIDRef": str(cp["value"])})
    tbl = etree.SubElement(
        trun,
        q("hp:tbl"),
        {
            "id": new_id(),
            "zOrder": "0",
            "numberingType": "TABLE",
            "textWrap": "TOP_AND_BOTTOM",
            "textFlow": "BOTH_SIDES",
            "lock": "0",
            "dropcapstyle": "None",
            "pageBreak": "CELL",
            "repeatHeader": "0",
            "rowCnt": str(len(trows)),
            "colCnt": "2",
            "cellSpacing": "0",
            "borderFillIDRef": str(bf_value),
            "noAdjust": "0",
        },
    )
    etree.SubElement(
        tbl,
        q("hp:sz"),
        {
            "width": str(sum(widths)),
            "widthRelTo": "ABSOLUTE",
            "height": str(3800 * len(trows)),
            "heightRelTo": "ABSOLUTE",
            "protect": "0",
        },
    )
    etree.SubElement(
        tbl,
        q("hp:pos"),
        {
            "treatAsChar": "1",
            "affectLSpacing": "0",
            "flowWithText": "1",
            "allowOverlap": "0",
            "holdAnchorAndSO": "0",
            "vertRelTo": "PARA",
            "horzRelTo": "COLUMN",
            "vertAlign": "TOP",
            "horzAlign": "LEFT",
            "vertOffset": "0",
            "horzOffset": "0",
        },
    )
    etree.SubElement(
        tbl, q("hp:outMargin"), {"left": "0", "right": "0", "top": "0", "bottom": "0"}
    )
    etree.SubElement(
        tbl, q("hp:inMargin"), {"left": "0", "right": "0", "top": "0", "bottom": "0"}
    )
    for r, row in enumerate(trows):
        tr = etree.SubElement(tbl, q("hp:tr"))
        for c, cell in enumerate(row.cells):
            tc = etree.SubElement(
                tr,
                q("hp:tc"),
                {
                    "name": "",
                    "header": "0",
                    "hasMargin": "1",
                    "protect": "0",
                    "editable": "0",
                    "dirty": "0",
                    "borderFillIDRef": str(bf_label if c == 0 else bf_value),
                },
            )
            sub = etree.SubElement(
                tc,
                q("hp:subList"),
                {
                    "id": "",
                    "textDirection": "HORIZONTAL",
                    "lineWrap": "BREAK",
                    "vertAlign": "CENTER",
                    "linkListIDRef": "0",
                    "linkListNextIDRef": "0",
                    "textWidth": "0",
                    "textHeight": "0",
                    "hasTextRef": "0",
                    "hasNumRef": "0",
                },
            )
            for i, cp_ in enumerate(cell.paragraphs):
                if c == 0:
                    style = cp["label"] if i == 0 else cp["label_sub"]
                else:
                    color = next(
                        (
                            run.font.color.rgb
                            for run in cp_.runs
                            if run.font.color and run.font.color.rgb
                        ),
                        None,
                    )
                    style = cp["guide"] if str(color) == "A0A7B2" else cp["value"]
                sub.append(
                    new_para(
                        pp["cell_c"] if c == 0 else pp["cell_l"], [(style, cp_.text)]
                    )
                )
            etree.SubElement(
                tc, q("hp:cellAddr"), {"colAddr": str(c), "rowAddr": str(r)}
            )
            etree.SubElement(tc, q("hp:cellSpan"), {"colSpan": "1", "rowSpan": "1"})
            etree.SubElement(
                tc, q("hp:cellSz"), {"width": str(widths[c]), "height": "3800"}
            )
            m = ("800", "600") if c == 0 else ("1100", "800")
            etree.SubElement(
                tc,
                q("hp:cellMargin"),
                {"left": m[0], "right": m[1], "top": "400", "bottom": "400"},
            )
    out += [tbl_p, new_para(pp["foot"], [(cp["foot"], paras[3].text)])]
    cover = etree.Element(sec.tag, nsmap=sec.nsmap)
    for p in out:
        cover.append(p)
    return cover


sections = [sec]
if WITH_COVER:
    sections = [build_cover(), sec]

# ---------------------------------------------------------------- package
hdr = HDR[0].replace('secCnt="1"', 'secCnt="%d"' % len(sections), 1)
hpf = zin.read("Contents/content.hpf").decode("utf-8")
hpf = re.sub(
    r'<opf:item id="image\d+" href="BinData/[^"]+" media-type="image/BMP" isEmbeded="1"/>',
    "",
    hpf,
)
hpf = re.sub(r'<opf:item id="section0" [^>]*/>', "", hpf)
hpf = re.sub(r'<opf:itemref idref="section0"[^>]*/>', "", hpf)
hpf = hpf.replace(
    "</opf:manifest>",
    "".join(
        '<opf:item id="section%d" href="Contents/section%d.xml" media-type="application/xml"/>'
        % (i, i)
        for i in range(len(sections))
    )
    + "".join(
        '<opf:item id="%s" href="BinData/%s.png" media-type="image/png" isEmbeded="1"/>'
        % (i, i)
        for i, _ in BIN
    )
    + "</opf:manifest>",
)
hpf = hpf.replace(
    "</opf:spine>",
    "".join(
        '<opf:itemref idref="section%d" linear="yes"/>' % i
        for i in range(len(sections))
    )
    + "</opf:spine>",
)
hpf = re.sub(
    r"<opf:title>.*?</opf:title>",
    "<opf:title>%s</opf:title>" % " ".join(C.TITLE_KO),
    hpf,
)

changed = {
    "Contents/header.xml": hdr.encode("utf-8"),
    "Contents/content.hpf": hpf.encode("utf-8"),
}
for i, s in enumerate(sections):
    changed["Contents/section%d.xml" % i] = etree.tostring(
        s, xml_declaration=True, encoding="UTF-8", standalone=True
    )

with zipfile.ZipFile(OUT, "w") as zout:
    names = []
    for info in sorted(zin.infolist(), key=lambda i: i.filename != "mimetype"):
        if info.filename.startswith("BinData/"):
            continue
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = (
            zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
        )
        zi.external_attr = info.external_attr
        zout.writestr(zi, changed.pop(info.filename, zin.read(info.filename)))
    for name, data in changed.items():  # section1.xml
        zout.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
    for item, path in BIN:
        zout.write(path, "BinData/%s.png" % item, compress_type=zipfile.ZIP_STORED)
print(
    "wrote",
    OUT,
    "| sections",
    len(sections),
    "| eq",
    counts["eq"],
    "| tables",
    counts["tab"],
    "| figs",
    counts["fig"],
    "| refs",
    len(CITES),
)
