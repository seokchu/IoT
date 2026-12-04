# Pull the draft v2 content (text, equations, tables, figures, references) out of build_v2.py
# as a neutral block list, so another template (IEIE HWPX) can be filled with the same content.
# Highlight markers [[...]] and the "(예상값)" caption suffix are dropped here; numbers are unchanged.
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SRC = (HERE / "build_v2.py").read_text(encoding="utf-8").splitlines(keepends=True)


def lines(start, end):  # 1-based inclusive line numbers of build_v2.py
    return "".join(SRC[start - 1 : end])


HEADS = {4: "Ⅰ. 서  론", 7: "Ⅱ. 본  론", 41: "Ⅲ. 실  험", 44: "Ⅳ. 결  론"}
ns = {
    "T": {k: ("head", v) for k, v in HEADS.items()},
    "body_p": lambda t: ("p", t),
    "sub": lambda t: ("sub", t),
    "blank": lambda: ("blank",),
    "equation": lambda tex: ("eq", tex),
    "etable": lambda ko, en, rows, widths, **kw: [("table", ko, en, rows, widths)],
    "efigure": lambda name, ko, en, **kw: [("fig", name, ko, en)],
}
exec(lines(390, 504), ns)  # REFS
exec(
    "import expected_values as E\nE.check()\n" + lines(661, 1297), ns
)  # text + build_body
exec(lines(1301, 1407), ns)  # REFS.update

blocks = [b for b in ns["build_body"]() if b[0] != "blank"]

# Citation numbers by first appearance, in reading order (body text, table cells, captions).
CITES = []


def cite(text):
    def num(m):
        nums = []
        for k in m.group(1).split(","):
            if k not in CITES:
                CITES.append(k)
            nums.append(CITES.index(k) + 1)
        return "[%s]" % ",".join(map(str, sorted(nums)))

    text = text.replace("[[", "").replace("]]", "")
    return re.sub(r"\{([a-z,]+)\}", num, text)


out = []
for b in blocks:
    if b[0] in ("p", "sub", "head"):
        out.append({"kind": b[0], "text": cite(b[1])})
    elif b[0] == "eq":
        out.append({"kind": "eq", "latex": b[1]})
    elif b[0] == "table":
        rows = [[cite(c) if c else "" for c in r] for r in b[3]]
        out.append(
            {"kind": "table", "ko": b[1], "en": b[2], "rows": rows, "widths": b[4]}
        )
    elif b[0] == "fig":
        out.append({"kind": "fig", "file": b[1], "ko": b[2], "en": b[3]})

assert set(CITES) == set(ns["REFS"]), set(CITES) ^ set(ns["REFS"])
refs = ["".join(t for t, _ in ns["REFS"][k]) for k in CITES]

doc = {
    "title_ko": ns["TITLE_KO"],
    "title_en": ns["TITLE_EN"].strip("()"),
    "abs_ko": cite(ns["ABS_KO"]),
    "abs_en": cite(ns["ABS_EN"]),
    "key_ko": ns["KEY_KO"],
    "key_en": ns["KEY_EN"],
    "body": out,
    "refs": refs,
    "refs_by_key": {k: "".join(t for t, _ in v) for k, v in ns["REFS"].items()},
}
dst = HERE / "content_v2.json"
dst.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
print(
    "wrote",
    dst,
    "| blocks",
    len(out),
    "| refs",
    len(refs),
    "| eq",
    sum(b["kind"] == "eq" for b in out),
    "| tables",
    sum(b["kind"] == "table" for b in out),
    "| figs",
    sum(b["kind"] == "fig" for b in out),
)
