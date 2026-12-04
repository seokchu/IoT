# Build the IEIE (대한전자공학회) draft as HWPX from the sample paper template and content_ieie.py.
# The template's own text, images and author data are replaced; its styles (header.xml) are reused,
# with one added tab/paragraph style for numbered equations.
import copy
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

from lxml import etree
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import MathTextParser

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import content_ieie as C

SRC = ROOT / "전기전자공학회_최종투고(샘플).hwpx"
OUT = HERE / "draft_ieie.hwpx"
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
hdr_xml = zin.read("Contents/header.xml").decode("utf-8")
TPL = list(sec)  # template paragraphs by index (see scratch dump)

COL_W = (48190 - 2270) // 2  # text width of one column (HWPUNIT)
_id = [1500000000]


def new_id():
    _id[0] += 1
    return str(_id[0])


# ---------------------------------------------------------------- header: tab + paragraph style for equations
def add_eq_style(h):
    tab_n = int(re.search(r'<hh:tabProperties itemCnt="(\d+)"', h).group(1))
    para_n = int(re.search(r'<hh:paraProperties itemCnt="(\d+)"', h).group(1))

    def item(pos, typ):
        return (
            '<hp:switch><hp:case hp:required-namespace="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar">'
            '<hh:tabItem pos="%d" type="%s" leader="NONE" unit="HWPUNIT"/></hp:case><hp:default>'
            '<hh:tabItem pos="%d" type="%s" leader="NONE"/></hp:default></hp:switch>'
            % (pos, typ, 2 * pos, typ)
        )

    tab = '<hh:tabPr id="%d" autoTabLeft="0" autoTabRight="0">%s%s</hh:tabPr>' % (
        tab_n,
        item(COL_W // 2, "CENTER"),
        item(COL_W - 40, "RIGHT"),
    )
    h = h.replace("</hh:tabProperties>", tab + "</hh:tabProperties>", 1)
    h = h.replace(
        '<hh:tabProperties itemCnt="%d"' % tab_n,
        '<hh:tabProperties itemCnt="%d"' % (tab_n + 1),
        1,
    )
    p21 = re.search(r'<hh:paraPr id="21" .*?</hh:paraPr>', h, re.DOTALL).group(0)
    p_eq = p21.replace('id="21"', 'id="%d"' % para_n, 1).replace(
        'tabPrIDRef="0"', 'tabPrIDRef="%d"' % tab_n, 1
    )
    p_eq = p_eq.replace('horizontal="JUSTIFY"', 'horizontal="LEFT"', 1)
    p_eq = re.sub(
        r'(<hh:lineSpacing type="PERCENT" value=")160(")', r"\g<1>130\2", p_eq
    )
    p_eq = re.sub(r'(<hc:prev value=")0(")', r"\g<1>300\2", p_eq)
    p_eq = re.sub(r'(<hc:next value=")0(")', r"\g<1>300\2", p_eq)
    h = h.replace("</hh:paraProperties>", p_eq + "</hh:paraProperties>", 1)
    h = h.replace(
        '<hh:paraProperties itemCnt="%d"' % para_n,
        '<hh:paraProperties itemCnt="%d"' % (para_n + 1),
        1,
    )
    return h, para_n


hdr_xml, EQ_PARA = add_eq_style(hdr_xml)


# ---------------------------------------------------------------- numbering and citations
LABELS = {}
counts = {"eq": 0, "tab": 0, "fig": 0}
for b in C.BODY:
    kind = b[0]
    if kind == "eq":
        counts["eq"] += 1
        LABELS["eq:" + b[1]] = counts["eq"]
    elif kind in ("table", "table1"):
        counts["tab"] += 1
        LABELS["tab:" + ("related" if kind == "table1" else b[1])] = counts["tab"]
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


# final consonant of the Korean reading of the last digit: True = 받침 있음, "ㄹ" = ㄹ받침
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
    t = etree.SubElement(keep, q("hp:t"))
    t.text = text
    return p


def blank(tpl_idx=18):
    return text_para(tpl_idx, "")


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
    p = etree.Element(
        q("hp:p"),
        {
            "id": "0",
            "paraPrIDRef": str(EQ_PARA),
            "styleIDRef": "0",
            "pageBreak": "0",
            "columnBreak": "0",
            "merged": "0",
        },
    )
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
    tab = etree.SubElement(
        t3, q("hp:tab"), {"width": "1000", "leader": "0", "type": "2"}
    )
    tab.tail = "(%d)" % LABELS["eq:" + label]
    return p


# ---------------------------------------------------------------- tables
TBL_P = TPL[98]
TBL = TBL_P.find(".//" + q("hp:tbl"))
TC_HEAD = TBL.findall(q("hp:tr"))[0].find(q("hp:tc"))
TC_FIRST = TBL.findall(q("hp:tr"))[1].find(q("hp:tc"))
TC_BODY = TBL.findall(q("hp:tr"))[2].find(q("hp:tc"))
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


def table_block(en, ko, rows, widths):
    n = LABELS["tab:" + rows_label[0]]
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
    out += [p, blank(99)]
    return out


rows_label = [None]
V2_TABLES = {b["ko"]: b for b in V2["body"] if b["kind"] == "table"}


# ---------------------------------------------------------------- figures
PIC_P = TPL[114]
BIN = []  # (item id, file)


def png_size(path):
    w, h = struct.unpack(">II", path.read_bytes()[16:24])
    return w, h


def figure_block(label, file, en, ko):
    path = FIGDIR / file
    item = "image%d" % (7 + len(BIN))
    BIN.append((item, path))
    pw, ph = png_size(path)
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
    rect = pic.find(q("hp:imgRect"))
    for pt, (x, y) in zip(rect, [(0, 0), (w, 0), (w, h), (0, h)]):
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


# ---------------------------------------------------------------- body
body = []
for b in C.BODY:
    kind = b[0]
    if kind == "head":
        if body:
            body.append(blank(13))
        body.append(text_para(14, b[1]))
    elif kind == "sub":
        if body and body[-1] is not None:
            body.append(blank(18))
        body.append(text_para(16, b[1]))
    elif kind == "p":
        body.append(text_para(17, prose(b[1])))
    elif kind == "eq":
        body.append(eq_para(b[1]))
    elif kind == "table1":
        rows_label[0] = "related"
        body += table_block(
            "Main focus of related studies",
            "관련 연구의 주요 분석 대상",
            C.TAB_RELATED_ROWS,
            [1722, 600, 700, 800, 600],
        )
    elif kind == "table":
        _, label, v2_ko, en, ko = b
        rows_label[0] = label
        v = V2_TABLES[v2_ko]
        body += table_block(en, ko, v["rows"], v["widths"])
    elif kind == "fig":
        body += figure_block(*b[1:])

# references
REFS = V2["refs_by_key"]


def ieie_ref(text):
    text = re.sub(r"\(https://doi\.org/([^)]+)\)", r"DOI: \1", text)
    return re.sub(r"\((https?://[^)]+)\)", r"\1", text)


body += [text_para(150, ""), text_para(151, "References")]
assert set(CITES) == set(REFS), set(CITES) ^ set(REFS)
for n, k in enumerate(CITES, 1):
    body.append(text_para(152, "[%d] %s" % (n, ieie_ref(REFS[k]))))


# ---------------------------------------------------------------- title block
def set_runs(p, parts):
    """parts: list of (charPrIDRef, text)."""
    strip_cache(p)
    for r in p.findall(q("hp:run")):
        p.remove(r)
    for cp, text in parts:
        r = etree.SubElement(p, q("hp:run"), {"charPrIDRef": str(cp)})
        etree.SubElement(r, q("hp:t")).text = text


title_cell = TPL[0].find(".//" + q("hp:tbl")).find(".//" + q("hp:subList"))
tps = title_cell.findall(q("hp:p"))
set_runs(tps[0], [(4, C.TITLE_KO[0])])
set_runs(tps[1], [(4, C.TITLE_KO[1])])
set_runs(tps[2], [(5, C.TITLE_EN)])
ko_names, en_names = [], []
for i, (k, e) in enumerate(C.AUTHORS):
    sep = ", " if i < len(C.AUTHORS) - 1 else ""
    star = [(9, "★")] if i == 0 else []
    ko_names += [(7, k), (8, "*")] + star + ([(8, sep)] if sep else [])
    en_names += [(11, e), (8, "*")] + star + ([(11, sep)] if sep else [])
set_runs(tps[4], ko_names)
set_runs(tps[6], en_names)
set_runs(tps[10], [(17, C.ABS_EN)])
set_runs(tps[14], [(23, C.ABS_KO)])
set_runs(tps[16], [(24, "Key words : "), (25, C.KEY_EN)])
for p in title_cell.iter(q("hp:p")):
    strip_cache(p)

foot = TPL[1]
fcell = foot.find(".//" + q("hp:subList"))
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
    name_p = rows[0].find(".//" + q("hp:subList")).findall(q("hp:p"))[-1]
    set_runs(name_p, [(95, name)])
    photo_cell, info_cell = rows[1].findall(q("hp:tc"))
    for pic in list(photo_cell.iter(q("hp:pic"))):
        pic.getparent().remove(pic)
    info = info_cell.find(q("hp:subList"))
    ips = info.findall(q("hp:p"))
    set_runs(ips[0], [(23, line)])
    for extra in ips[1:]:
        info.remove(extra)
    last = rows[2].find(q("hp:tc")).find(q("hp:subList"))
    lps = last.findall(q("hp:p"))
    set_runs(lps[0], [(23, "")])
    for extra in lps[1:]:
        last.remove(extra)
    bios.append(p)
tail = [
    copy.deepcopy(TPL[177]),
    copy.deepcopy(TPL[178]),
    bios[0],
    copy.deepcopy(TPL[180]),
    bios[1],
    copy.deepcopy(TPL[182]),
    bios[2],
]
for p in tail:
    strip_cache(p)

# ---------------------------------------------------------------- assemble section
head = [TPL[0], TPL[1], copy.deepcopy(TPL[2]), copy.deepcopy(TPL[3])]
for p in head:
    strip_cache(p)
for child in list(sec):
    sec.remove(child)
for p in head + body + tail:
    sec.append(p)
assert not list(sec.iter(q("hp:linesegarray")))
assert len(list(sec.iter(q("hp:pic")))) == len(BIN)

sec_bytes = etree.tostring(sec, xml_declaration=True, encoding="UTF-8", standalone=True)

hpf = zin.read("Contents/content.hpf").decode("utf-8")
hpf = re.sub(
    r'<opf:item id="image\d+" href="BinData/[^"]+" media-type="image/BMP" isEmbeded="1"/>',
    "",
    hpf,
)
hpf = hpf.replace(
    "</opf:manifest>",
    "".join(
        '<opf:item id="%s" href="BinData/%s.png" media-type="image/png" isEmbeded="1"/>'
        % (i, i)
        for i, _ in BIN
    )
    + "</opf:manifest>",
)
hpf = re.sub(
    r"<opf:title>.*?</opf:title>",
    "<opf:title>%s</opf:title>" % " ".join(C.TITLE_KO),
    hpf,
)

changed = {
    "Contents/section0.xml": sec_bytes,
    "Contents/header.xml": hdr_xml.encode("utf-8"),
    "Contents/content.hpf": hpf.encode("utf-8"),
}
with zipfile.ZipFile(OUT, "w") as zout:
    for info in sorted(zin.infolist(), key=lambda i: i.filename != "mimetype"):
        if info.filename.startswith("BinData/"):
            continue
        data = changed.get(info.filename, zin.read(info.filename))
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = (
            zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
        )
        zi.external_attr = info.external_attr
        zout.writestr(zi, data)
    for item, path in BIN:
        zout.write(path, "BinData/%s.png" % item, compress_type=zipfile.ZIP_STORED)
print(
    "wrote",
    OUT,
    "| eq",
    counts["eq"],
    "| tables",
    counts["tab"],
    "| figs",
    counts["fig"],
    "| refs",
    len(CITES),
)
