"""Build paper draft v4 by patching draft_ikeee_v3.hwpx with measured values (texts_v4.py, figures/clean)."""
import copy, os, re, sys, zipfile, shutil
from lxml import etree
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import texts_v4 as X

HP = 'http://www.hancom.co.kr/hwpml/2011/paragraph'
HH = 'http://www.hancom.co.kr/hwpml/2011/head'
NS = {'hp': HP, 'hh': HH}
q = lambda t: '{%s}%s' % (HP, t)
V3 = os.path.join(ROOT, 'paper', 'build', 'draft_ikeee_v3.hwpx')
FIG = os.path.join(ROOT, 'figures', 'clean') + os.sep
# Default: paper only -> paper/build/draft_ikeee_v4.hwpx (the cover has student IDs, so it is not in the repository).
# With the cover: COVER_HWPX=<report with cover>.hwpx python3 paper/build/v4/patch_v4.py
UP = os.environ.get('COVER_HWPX')
NO_COVER = not UP
if NO_COVER:
    OUT = os.path.join(ROOT, 'paper', 'build', 'draft_ikeee_v4.hwpx')
else:
    OUT = os.path.join(ROOT, '[사물인터넷]_Project2_보고서_최종_v4_오전반_8팀(밭밭특공대).hwpx')

zv = zipfile.ZipFile(V3)
zu = None if NO_COVER else zipfile.ZipFile(UP)
paper = etree.fromstring(zv.read('Contents/section0.xml'))
ps = paper.findall('hp:p', NS)


def own_ts(p):
    """hp:t of this paragraph only (not inside nested tables/sublists)."""
    out = []
    for run in p.findall('hp:run', NS):
        out += run.findall('hp:t', NS)
    return out


def set_text(p, text):
    ts = own_ts(p)
    assert ts, ''.join(p.itertext())[:40]
    for i, t in enumerate(ts):
        for ch in list(t):
            t.remove(ch)
        t.text = text if i == 0 else ''


old_text = {i: ''.join(ps[i].itertext()) for i in X.P}
for i, txt in X.P.items():
    set_text(ps[i], txt)

# abstracts in the title table (paragraph 0)
done = 0
for t in ps[0].iter(q('t')):
    s = ''.join(t.itertext())
    if s.startswith('In collaborative inference'):
        for ch in list(t): t.remove(ch)
        t.text = X.ABS_EN; done += 1
    elif s.startswith('협력 추론에서는'):
        for ch in list(t): t.remove(ch)
        t.text = X.ABS_KO; done += 1
assert done == 2, done


def cells(p):
    tbl = p.find('.//hp:tbl', NS)
    return tbl, [tr.findall('hp:tc', NS) for tr in tbl.findall('hp:tr', NS)]


def set_cell(tc, text):
    cp = tc.find('.//hp:p', NS)
    for extra in tc.findall('.//hp:p', NS)[1:]:
        extra.getparent().remove(extra)
    set_text(cp, text)


def set_table(p, rows):
    tbl, grid = cells(p)
    assert [len(r) for r in grid] == [len(r) for r in rows], ([len(r) for r in grid], [len(r) for r in rows])
    for r, row in zip(grid, rows):
        for tc, txt in zip(r, row):
            set_cell(tc, txt)


for idx, rows in [(116, X.TAB3), (129, X.TAB4), (141, X.TAB5), (154, X.TAB6), (170, X.TAB7), (175, X.TAB8)]:
    set_table(ps[idx], rows)
# table 2: Z-KD alpha row
_, grid = cells(ps[110])
for r in grid:
    if ''.join(r[0].itertext()) == 'Z-KD (α, β, τ)':
        set_cell(r[1], '0.1 (0.5, 1.0), 9, 2')
        break
else:
    raise SystemExit('settings row not found')

# new hypotheses after paragraph 99
anchor = ps[99]
for txt in X.NEW_HYP:
    n = copy.deepcopy(ps[99]); set_text(n, txt)
    anchor.addnext(n); anchor = n

_id = [1500009000]


def fresh_ids(el):
    for e in el.iter():
        if e.tag in (q('tbl'), q('pic')) and e.get('id'):
            _id[0] += 1; e.set('id', str(_id[0]))


def clone(i, text=None):
    n = copy.deepcopy(ps[i]); fresh_ids(n)
    if text is not None:
        set_text(n, text)
    return n


new = [clone(162, X.SEC7_HEAD), clone(163, X.SEC7_P1), clone(163, X.SEC7_P2),
       clone(173, X.TAB9_EN), clone(174, X.TAB9_KO)]
t9 = clone(175); set_table(t9, X.TAB9_ROWS); new += [t9, clone(176), clone(177)]
new += [clone(162, X.SEC8_HEAD), clone(163, X.SEC8_P1), clone(163, X.SEC8_P2),
        clone(127, X.TAB10_EN), clone(128, X.TAB10_KO)]
t10 = clone(129); set_table(t10, X.TAB10_ROWS); new += [t10, clone(176), clone(177)]
anchor = ps[177]
for n in new:
    anchor.addnext(n); anchor = n
set_text(ps[178], X.SEC9_HEAD)

# ---------------------------------------------------------------- cover from the uploaded report
def merge_cover():
  global hv, cxml, maps, font_map
  cover = etree.fromstring(zu.read('Contents/section0.xml'))
  for t in cover.iter(q('t')):
      if (t.text or '') == '2026년　　12월　　4　일':
          t.text = '2026년　　12월　　14　일'
  hu = zu.read('Contents/header.xml').decode('utf-8')
  hv = zv.read('Contents/header.xml').decode('utf-8')


  def block(h, group):
      return re.search(r'<hh:%s [^>]*>.*?</hh:%s>' % (group, group), h, re.S).group(0)


  def items(h, group, tag):
      b = block(h, group)
      return {m.group(1): m.group(0) for m in re.finditer(r'<hh:%s id="(\d+)"(?:[^>]*?/>|[^>]*?[^/]>.*?</hh:%s>)' % (tag, tag), b, re.S)}


  def append(h, group, tag, xml):
      b = block(h, group)
      cnt = int(re.search(r'itemCnt="(\d+)"', b).group(1))
      nb = b.replace('</hh:%s>' % group, xml + '</hh:%s>' % group).replace('itemCnt="%d"' % cnt, 'itemCnt="%d"' % (cnt + 1), 1)
      return h.replace(b, nb, 1)


  def next_id(h, group, tag):
      return max(int(i) for i in items(h, group, tag)) + 1


  # fonts: map each language group by face name
  fu_root = etree.fromstring(hu.encode()).find('.//hh:fontfaces', NS)
  font_map = {}
  for ff in fu_root.findall('hh:fontface', NS):
      lang = ff.get('lang')
      vb = re.search(r'<hh:fontface lang="%s"[^>]*>.*?</hh:fontface>' % lang, hv, re.S).group(0)
      vfaces = {m.group(2): m.group(1) for m in re.finditer(r'<hh:font id="(\d+)" face="([^"]+)"', vb)}
      for f in ff.findall('hh:font', NS):
          face = f.get('face')
          if face not in vfaces:
              nid = max(int(i) for i in vfaces.values()) + 1
              fx = etree.tostring(f, encoding='unicode')
              fx = re.sub(r'\sxmlns:\w+="[^"]+"', '', fx)
              fx = re.sub(r'id="\d+"', 'id="%d"' % nid, fx, count=1)
              cnt = int(re.search(r'fontCnt="(\d+)"', vb).group(1))
              nvb = vb.replace('</hh:fontface>', fx + '</hh:fontface>').replace('fontCnt="%d"' % cnt, 'fontCnt="%d"' % (cnt + 1), 1)
              hv = hv.replace(vb, nvb, 1); vb = nvb
              vfaces[face] = str(nid)
          font_map[(lang, f.get('id'))] = vfaces[face]
  LANGS = {'hangul': 'HANGUL', 'latin': 'LATIN', 'hanja': 'HANJA', 'japanese': 'JAPANESE', 'other': 'OTHER', 'symbol': 'SYMBOL', 'user': 'USER'}

  cxml = etree.tostring(cover, encoding='unicode')
  need = {'charPr': set(re.findall(r'charPrIDRef="(\d+)"', cxml)), 'paraPr': set(re.findall(r'paraPrIDRef="(\d+)"', cxml)),
          'borderFill': set(re.findall(r'borderFillIDRef="(\d+)"', cxml))}
  U = {'charPr': items(hu, 'charProperties', 'charPr'), 'paraPr': items(hu, 'paraProperties', 'paraPr'),
       'borderFill': items(hu, 'borderFills', 'borderFill'), 'tabPr': items(hu, 'tabProperties', 'tabPr')}
  need['tabPr'] = set()
  for i in need['charPr']:
      need['borderFill'] |= set(re.findall(r'borderFillIDRef="(\d+)"', U['charPr'][i]))
  for i in need['paraPr']:
      need['borderFill'] |= set(re.findall(r'borderFillIDRef="(\d+)"', U['paraPr'][i]))
      need['tabPr'] |= set(re.findall(r'tabPrIDRef="(\d+)"', U['paraPr'][i]))
  GROUP = {'charPr': 'charProperties', 'paraPr': 'paraProperties', 'borderFill': 'borderFills', 'tabPr': 'tabProperties'}
  maps = {k: {} for k in GROUP}
  for kind in ['borderFill', 'tabPr', 'charPr', 'paraPr']:
      for old in sorted(need[kind], key=int):
          nid = next_id(hv, GROUP[kind], kind)
          xml = U[kind][old]
          xml = re.sub(r'<hh:%s id="\d+"' % kind, '<hh:%s id="%d"' % (kind, nid), xml, count=1)
          if kind in ('charPr', 'paraPr'):
              xml = re.sub(r'borderFillIDRef="(\d+)"', lambda m: 'borderFillIDRef="%s"' % maps['borderFill'][m.group(1)], xml)
          if kind == 'paraPr':
              xml = re.sub(r'tabPrIDRef="(\d+)"', lambda m: 'tabPrIDRef="%s"' % maps['tabPr'].get(m.group(1), m.group(1)), xml)
          if kind == 'charPr':
              def fr(m):
                  attrs = re.sub(r'(\w+)="(\d+)"', lambda a: '%s="%s"' % (a.group(1), font_map[(LANGS[a.group(1)], a.group(2))]), m.group(1))
                  return '<hh:fontRef%s/>' % attrs
              xml = re.sub(r'<hh:fontRef([^/]*)/>', fr, xml)
          hv = append(hv, GROUP[kind], kind, xml)
          maps[kind][old] = str(nid)
  for kind, attr in [('charPr', 'charPrIDRef'), ('paraPr', 'paraPrIDRef'), ('borderFill', 'borderFillIDRef')]:
      cxml = re.sub(r'%s="(\d+)"' % attr, lambda m: '%s="%s"' % (attr, maps[kind][m.group(1)]), cxml)
  hv = hv.replace('secCnt="1"', 'secCnt="2"', 1)


# ---------------------------------------------------------------- package
hv = zv.read('Contents/header.xml').decode('utf-8'); cxml = None; maps = {}; font_map = {}
if not NO_COVER:
    merge_cover()
hpf = zv.read('Contents/content.hpf').decode('utf-8')
if NO_COVER:
    changed = {'Contents/section0.xml': etree.tostring(paper, xml_declaration=True, encoding='UTF-8', standalone=True)}
else:
    hpf = hpf.replace('<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>',
                      '<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>'
                      '<opf:item id="section1" href="Contents/section1.xml" media-type="application/xml"/>')
    hpf = hpf.replace('<opf:itemref idref="section0" linear="yes"/>',
                      '<opf:itemref idref="section0" linear="yes"/><opf:itemref idref="section1" linear="yes"/>')
    assert 'section1' in hpf
    changed = {
        'Contents/header.xml': hv.encode('utf-8'),
        'Contents/content.hpf': hpf.encode('utf-8'),
        'Contents/section0.xml': ('<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>' + cxml).encode('utf-8'),
        'Contents/section1.xml': etree.tostring(paper, xml_declaration=True, encoding='UTF-8', standalone=True),
    }
figs = {'BinData/image8.png': 'fig_reliability.png', 'BinData/image9.png': 'fig_bits.png',
        'BinData/image10.png': 'fig_readout.png', 'BinData/image11.png': 'fig_offload.png'}
with zipfile.ZipFile(OUT, 'w') as zo:
    for info in sorted(zv.infolist(), key=lambda i: i.filename != 'mimetype'):
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_STORED if info.filename == 'mimetype' else info.compress_type
        zi.external_attr = info.external_attr
        if info.filename in figs:
            data = open(FIG + figs[info.filename], 'rb').read()
        else:
            data = changed.pop(info.filename, zv.read(info.filename))
        zo.writestr(zi, data)
    for name, data in changed.items():
        zo.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
print('wrote', OUT)
print('maps', {k: len(v) for k, v in maps.items()}, 'fonts added?', len(font_map))
