"""Folded Myeongjo (접힌명조) build from Source Han Serif KR VF.

1.200
- strokes are Source Han Serif's own again: Regular 71/44 and Bold 116/68 (vertical/
  horizontal, measured on the final glyphs). 1.000-1.101 thickened the horizontals
  (Regular 76/61, Bold 112/76), which lowered the contrast and made the text gray about
  25% darker and uneven in print. Only spacing, punctuation, width and features differ
  from the source now.

1.101
- a closing quote looks past apostrophes and other closing quotes for its opening one;
  when none is in reach it drops to Latin height only after 50 glyphs (a long Latin
  quotation), not right after a break. Web browsers shape Hangul and Latin in separate
  runs, so a quote opened right after Hangul kept its opening mark at Hangul height while
  the 1.100 rule dropped the closing one. An apostrophe inside a Latin word always drops.
  Released 1.101 fonts were made by patching only this GSUB rule into the 1.100 fonts
  (patch_calt_1101.py); outlines and hints are those of 1.100.

1.100
- every glyph of Source Han Serif KR is carried: all hanja, Old Hangul jamo and their
  positional variants, vertical forms, symbols (same cmap and UVS as the source)
- brackets, quotes, dashes and the hyphen are drawn at Hangul height by default;
  'calt' lowers them only beside Latin letters, so programs without 'calt' get the
  Korean setting
- proportional glyphs wider than 900 units (M, m, W, %, Cyrillic Ж ...) are no longer
  treated as full-width (1.001 bug)
- the source GSUB is kept except its Hangul-space 'calt' and its 'locl' (Korean-tagged
  text would otherwise get the wider source punctuation and space); GPOS values and
  anchors are transformed per glyph; vertical metrics and VORG are written
"""
import sys, os, json, copy, unicodedata, statistics as st
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fontTools.ttLib import TTFont, newTable
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.varLib.models import normalizeLocation, piecewiseLinearMap
from fontTools.varLib.varStore import VarStoreInstancer
import geom

VF, OUT = sys.argv[1], sys.argv[2]
ONLY = os.environ.get('FM_STYLE')
VERSION = '1.200'
CAL = json.load(open('/home/claude/work/cal.json'))
WS, VS, HS, CY = CAL['w'], CAL['V'], CAL['H'], CAL['cy']
CX = 483.0              # centre of the 966 Hangul cell in the source
W = 910                 # Hangul and full-width advance
SXH, SYH = 0.95, 0.98   # Hangul module scale
SFW = 0.91              # Hanja and full-width symbols, uniform
SXL = 0.95              # proportional glyphs, horizontal only
D = 100.0
YS = [-100 + 20 * i for i in range(49)]
PROP_MEAN = 870         # mean Hangul advance in proportional (palt) mode

STYLES = [
    # name, vertical stem, horizontal stroke, usWeightClass
    ('Regular', 71.06, 44.09, 400),   # 1.200: Source Han Serif's own strokes (wght 400, cal.json)
    ('Bold', 115.78, 68.28, 700),     # 1.200: Source Han Serif's own strokes (wght 700, cal.json)
]

# variable-font masters (FM_VF=1): the source is a two-master VF, linear in its normalised
# coordinate n (ExtraLight n=0, Heavy n=1), so strokes are V = V0 + KV*n and H = H0 + KH*n.
# Masters are built straight in n, extrapolating below ExtraLight and above Heavy, from the
# target vertical stem V; the horizontal follows the same n. Zero-valued positioning entries
# are kept and charstrings are left unoptimised so every master has the same structure.
VFM = bool(os.environ.get('FM_VF'))
V0, KV = CAL['V'][0], CAL['V'][-1] - CAL['V'][0]
H0, KH = CAL['H'][0], CAL['H'][-1] - CAL['H'][0]
def vf_h(v):
    return H0 + KH * (v - V0) / KV
if VFM:
    STYLES = [
        # name, vertical stem, horizontal stroke, usWeightClass
        ('W100', 37.0, vf_h(37.0), 100),
        ('W400', 71.06, vf_h(71.06), 400),
        ('W900', 139.0, vf_h(139.0), 900),
    ]

# side bearings (left, right) for punctuation re-spaced for Korean text
PUNCT = {
    0x28: (30, 12), 0x29: (12, 30), 0x5B: (34, 14), 0x5D: (14, 34),
    0x201C: (40, 12), 0x201D: (12, 40), 0x2018: (40, 12), 0x2019: (12, 40),
    0x2E: (28, 60), 0x2C: (28, 60), 0x3A: (40, 60), 0x3B: (40, 60),
    0x21: (40, 55), 0x3F: (40, 50),
    0x300C: (70, 15), 0x300D: (15, 70), 0x300E: (70, 15), 0x300F: (15, 70),
    0x3008: (60, 15), 0x3009: (15, 60), 0x300A: (60, 15), 0x300B: (15, 60),
    0x2014: (30, 30), 0x2026: (60, 60),
}
# raised to Hangul height in the default glyph; '.lat' keeps the Latin height
RAISE = {0x28: 72, 0x29: 72, 0x5B: 72, 0x5D: 72, 0x201C: 40, 0x201D: 40, 0x2018: 40, 0x2019: 40,
         0x2014: 106, 0x2013: 97, 0x2D: 97}
OPN_B, CLS_B = [0x28, 0x5B], [0x29, 0x5D]
OPN_Q, CLS_Q = [0x201C, 0x2018], [0x201D, 0x2019]
DASH = [0x2014, 0x2013, 0x2D]
AFTER = [0x2E, 0x2C, 0x21, 0x3F, 0x3A, 0x3B]
KEEP_SPACE = set(range(0x2000, 0x200B))
SPAN = 50              # how far back a closing bracket or quote looks for its opening one
JAMO_FEATS = ('ccmp', 'ljmo', 'vjmo', 'tjmo')
GPOS_KEEP = ('palt', 'halt', 'vhal', 'vpal', 'vkrn', 'mark', 'vert')
DROP_GSUB = ('locl',)
LANGSYS = [('DFLT', 'dflt')] + [(s, l) for s in ('cyrl', 'grek', 'hang', 'hani', 'kana', 'latn') for l in ('dflt', 'KOR')]
NOTDEF = [('moveTo', ((50, 0),)), ('lineTo', ((450, 0),)), ('lineTo', ((450, 700),)), ('lineTo', ((50, 700),)), ('closePath', ()),
          ('moveTo', ((100, 50),)), ('lineTo', ((100, 650),)), ('lineTo', ((400, 650),)), ('lineTo', ((400, 50),)), ('closePath', ())]
WKEY = {'han': 'han', 'jcell': 'han', 'jover': 'han', 'fw': 'fw', 'fover': 'fw', 'half': 'fw', 'lat': 'lat', 'space': 'lat', 'notdef': 'lat'}


def is_syll(c):
    return 0xAC00 <= c <= 0xD7A3


def is_compat(c):
    return 0x3131 <= c <= 0x318E


def is_jamo(c):
    return 0x1100 <= c <= 0x11FF or 0xA960 <= c <= 0xA97F or 0xD7B0 <= c <= 0xD7FF


def inv(curve, target):
    for i in range(len(curve) - 1):
        a, b = curve[i], curve[i + 1]
        if a <= target <= b:
            return WS[i] + (target - a) * (WS[i + 1] - WS[i]) / (b - a)
    return WS[0] if target < curve[0] else WS[-1]


def insets(val, b):
    left, right = geom.profiles(val, YS)
    inl = st.mean(min(l - b[0], D) if l is not None else D for l in left)
    inr = st.mean(min(b[2] - r, D) if r is not None else D for r in right)
    return inl, inr


def norm_loc(vf, w):
    axes = {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in vf['fvar'].axes}
    loc = normalizeLocation({'wght': w}, axes)
    if 'avar' in vf and 'wght' in vf['avar'].segments:
        loc['wght'] = piecewiseLinearMap(loc['wght'], vf['avar'].segments['wght'])
    return loc


class Inst:
    """VarStore instancers cached by weight."""
    def __init__(self, vf, store):
        self.vf, self.store, self.cache = vf, store, {}

    def __call__(self, w):
        w = round(w * 2) / 2
        if w not in self.cache:
            self.cache[w] = VarStoreInstancer(self.store, self.vf['fvar'].axes, norm_loc(self.vf, w))
        return self.cache[w]


class XInst:
    """VF mode: deltas at n, extrapolated (single region 0..1, so the scalar is n itself)."""
    def __init__(self, vf, store):
        self.full = VarStoreInstancer(store, vf['fvar'].axes, {'wght': 1.0})

    def __call__(self, n):
        full = self.full

        class _At:
            def __getitem__(self, idx):
                return full[idx] * n
        return _At()


class XGlyphSet:
    """VF mode: outlines at normalised n by blending the two source masters (extrapolates)."""
    def __init__(self, gs0, gs1, n):
        self.gs0, self.gs1, self.n = gs0, gs1, n

    def __getitem__(self, name):
        g0, g1, n = self.gs0[name], self.gs1[name], self.n

        class _G:
            width = g0.width + n * (g1.width - g0.width)

            def draw(self, pen):
                a, b = geom.record(g0), geom.record(g1)
                for (op, pa), (op2, pb) in zip(a, b):
                    assert op == op2
                    getattr(pen, op)(*[(x0 + n * (x1 - x0), y0 + n * (y1 - y0)) for (x0, y0), (x1, y1) in zip(pa, pb)])
        return _G()


def dev(d, inst):
    if d is None or getattr(d, 'DeltaFormat', 0) != 0x8000:
        return 0
    return inst[(d.StartSize << 16) + d.EndSize]


def nested_records(s):
    out = []
    for attr in ('SubstLookupRecord', 'PosLookupRecord'):
        out += list(getattr(s, attr, None) or [])
    for sa, ra in (('ChainSubRuleSet', 'ChainSubRule'), ('ChainSubClassSet', 'ChainSubClassRule'),
                   ('SubRuleSet', 'SubRule'), ('SubClassSet', 'SubClassRule')):
        for rs in getattr(s, sa, None) or []:
            if rs is None:
                continue
            for r in getattr(rs, ra, None) or []:
                out += list(getattr(r, 'SubstLookupRecord', None) or [])
    return out


def closure(table, feats):
    idx = set()
    for r in table.FeatureList.FeatureRecord:
        if r.FeatureTag in feats:
            idx.update(r.Feature.LookupListIndex)
    stack = list(idx)
    while stack:
        li = stack.pop()
        for s in table.LookupList.Lookup[li].SubTable:
            s = getattr(s, 'ExtSubTable', s)
            for rec in nested_records(s):
                if rec.LookupListIndex not in idx:
                    idx.add(rec.LookupListIndex)
                    stack.append(rec.LookupListIndex)
    return idx


def outputs(table, idx):
    out = set()
    for li in idx:
        for s in table.LookupList.Lookup[li].SubTable:
            s = getattr(s, 'ExtSubTable', s)
            m = getattr(s, 'mapping', None)
            if m:
                for v in m.values():
                    out.update(v if isinstance(v, (list, tuple)) else [v])
            for v in (getattr(s, 'alternates', None) or {}).values():
                out.update(v)
            for v in (getattr(s, 'ligatures', None) or {}).values():
                for lig in v:
                    out.add(lig.LigGlyph)
    return out


def fw_overlay(glyph):
    """zero-width marks drawn back over a full-width cell (tone marks, kana voicing, enclosing circle)"""
    b = geom.bounds(geom.record(glyph))
    return bool(b) and b[2] <= 0 and b[0] < -150


def drop_features(T, tags):
    recs = T.FeatureList.FeatureRecord
    keep = [i for i, r in enumerate(recs) if r.FeatureTag not in tags]
    remap = {o: n for n, o in enumerate(keep)}
    T.FeatureList.FeatureRecord = [recs[i] for i in keep]
    T.FeatureList.FeatureCount = len(keep)
    for sr in T.ScriptList.ScriptRecord:
        for ls in [sr.Script.DefaultLangSys] + [l.LangSys for l in sr.Script.LangSysRecord]:
            if ls is None:
                continue
            ls.FeatureIndex = [remap[i] for i in ls.FeatureIndex if i in remap]
            ls.FeatureCount = len(ls.FeatureIndex)
            if ls.ReqFeatureIndex != 0xFFFF:
                ls.ReqFeatureIndex = remap.get(ls.ReqFeatureIndex, 0xFFFF)
    return len(recs) - len(keep)


def classify(vf):
    cmap = vf.getBestCmap()
    hm = vf['hmtx']
    inv_cm = {}
    for c, n in cmap.items():
        inv_cm.setdefault(n, []).append(c)
    jam = outputs(vf['GSUB'].table, closure(vf['GSUB'].table, JAMO_FEATS))
    g400 = vf.getGlyphSet()
    cls = {}
    for n in vf.getGlyphOrder():
        if n == '.notdef':
            cls[n] = 'notdef'
            continue
        adv = hm[n][0]
        cps = inv_cm.get(n, [])
        if any(is_syll(c) or is_compat(c) for c in cps):
            cls[n] = 'han'
        elif any(is_jamo(c) for c in cps):
            cls[n] = 'jcell'
        elif not cps and adv == 966:
            cls[n] = 'jcell'
        elif not cps and adv == 0 and n in jam:
            cls[n] = 'jover'
        elif adv == 0 and fw_overlay(g400[n]):
            cls[n] = 'fover'
        elif cps and all(c in KEEP_SPACE for c in cps):
            cls[n] = 'space'
        elif adv == 1000:
            cls[n] = 'fw'
        elif adv == 500 and (not cps or any(0xFF61 <= c <= 0xFFEF for c in cps)):
            cls[n] = 'half'
        else:
            cls[n] = 'lat'
    return cls, inv_cm


def build(args):
    style, V, H, wclass, cyh = args
    vf = TTFont(VF)
    cmap = vf.getBestCmap()
    hm, vm = vf['hmtx'], vf['vmtx']
    vorder = vf.getGlyphOrder()
    cls, inv_cm = classify(vf)
    cache = {}

    if VFM:
        ends = (vf.getGlyphSet(location={'wght': 250}), vf.getGlyphSet(location={'wght': 900}))

        def gs(n):
            n = round(n, 5)
            if n not in cache:
                cache[n] = XGlyphSet(ends[0], ends[1], n)
            return cache[n]

        nv, nh = (lambda v: (v - V0) / KV), (lambda h: (h - H0) / KH)
        wts = {
            'han': (nv(V / SXH), nh(H / SYH)),
            'fw': (nv(V / SFW), nh(H / SFW)),
            'lat': (nv(V / SXL), nh(H)),
        }
    else:
        def gs(w):
            w = round(w * 2) / 2
            if w not in cache:
                cache[w] = vf.getGlyphSet(location={'wght': w})
            return cache[w]

        wts = {
            'han': (inv(VS, V / SXH), inv(HS, H / SYH)),
            'fw': (inv(VS, V / SFW), inv(HS, H / SFW)),
            'lat': (inv(VS, V / SXL), inv(HS, H)),
        }
    punct = {cmap[c]: PUNCT[c] for c in PUNCT if c in cmap}
    raised = {cmap[c]: dy for c, dy in RAISE.items() if c in cmap}
    glyphs, aff, hang_geo = {}, {}, {}
    fails = 0
    for n in vorder:
        k = cls[n]
        if k == 'notdef':
            glyphs[n], aff[n] = (NOTDEF, 500), (1, 0, 1, 0)
            continue
        if k == 'space':
            glyphs[n], aff[n] = ([], hm[n][0]), (1, 0, 1, 0)
            continue
        ax, ay = wts[WKEY[k]]
        src = gs(ax)[n]
        vx = geom.record(src)
        val = vx
        if vx and abs(ax - ay) > (1e-4 if VFM else 0.25):
            val = geom.combine(vx, geom.record(gs(ay)[n]))
            if val is None:
                fails += 1
                val = vx
        if k == 'han':
            sx, bx, sy, by = SXH, CX * (1 - SXH), SYH, CY * (1 - SYH)
            val = geom.mapxy(val, lambda p: (sx * p[0] + bx, sy * p[1] + by))
            adv = W
            b = geom.bounds(val)
            if b and b[2] - b[0] > W - 18:
                kk, cxg = (W - 18) / (b[2] - b[0]), (b[0] + b[2]) / 2
                val = geom.mapxy(val, lambda p: (cxg + (p[0] - cxg) * kk, p[1]))
                sx, bx = sx * kk, cxg + (bx - cxg) * kk
                b = geom.bounds(val)
            if b:
                inl, inr = insets(val, b)
                ink = b[2] - b[0]
                lsb = (W - ink + inr - inl) / 2
                if lsb < 3 or W - ink - lsb < 3:
                    lsb = (W - ink) / 2
                dx = lsb - b[0]
                val = geom.mapxy(val, lambda p: (p[0] + dx, p[1]))
                bx += dx
                hang_geo[n] = (lsb, ink, inl, inr)
        else:
            if k == 'jcell':
                sx, bx, sy, by, adv = SXH, W / 2 - hm[n][0] / 2 * SXH, SYH, CY * (1 - SYH), W
            elif k == 'jover':
                sx, bx, sy, by, adv = SXH, CX * SXH - W / 2, SYH, CY * (1 - SYH), 0
            elif k == 'fw':
                sx, bx, sy, by, adv = SFW, W / 2 - 500 * SFW, SFW, cyh * (1 - SFW), W
            elif k == 'fover':
                sx, bx, sy, by, adv = SFW, 500 * SFW - W / 2, SFW, cyh * (1 - SFW), 0
            elif k == 'half':
                sx, bx, sy, by, adv = SFW, W / 4 - 250 * SFW, SFW, cyh * (1 - SFW), W // 2
            else:
                sx, bx, sy, by, adv = SXL, 0.0, 1.0, 0.0, round(src.width * SXL)
            val = geom.mapxy(val, lambda p: (sx * p[0] + bx, sy * p[1] + by))
        if n in punct and val:
            lt, rt = punct[n]
            b = geom.bounds(val)
            if b:
                dx = lt - b[0]
                val = geom.mapxy(val, lambda p: (p[0] + dx, p[1]))
                bx += dx
                adv = round(lt + (b[2] - b[0]) + rt)
        glyphs[n], aff[n] = (val, adv), (sx, bx, sy, by)
        if n in raised:
            dy = raised[n]
            glyphs[n + '.lat'], aff[n + '.lat'] = (val, adv), (sx, bx, sy, by)
            glyphs[n] = (geom.mapxy(val, lambda p: (p[0], p[1] + dy)), adv)
            aff[n] = (sx, bx, sy, by + dy)
    extra = [n + '.lat' for n in sorted(raised, key=lambda x: vorder.index(x))]
    order = vorder + extra
    for n in extra:
        cls[n] = cls[n[:-4]]

    def wt(g, axis):
        return wts[WKEY[cls[g]]][axis]

    # ---------------- GPOS as feature code ----------------
    gdef_store = vf['GDEF'].table.VarStore
    inst = (XInst if VFM else Inst)(vf, gdef_store)

    def vrec(v, g):
        if v is None:
            return (0, 0, 0, 0)
        sx, bx, sy, by = aff[g]
        ix, iy = inst(wt(g, 0)), inst(wt(g, 1))
        xp = (getattr(v, 'XPlacement', 0) or 0) + dev(getattr(v, 'XPlaDevice', None), ix)
        yp = (getattr(v, 'YPlacement', 0) or 0) + dev(getattr(v, 'YPlaDevice', None), iy)
        xa = (getattr(v, 'XAdvance', 0) or 0) + dev(getattr(v, 'XAdvDevice', None), ix)
        ya = (getattr(v, 'YAdvance', 0) or 0) + dev(getattr(v, 'YAdvDevice', None), iy)
        return (round(xp * sx), round(yp * sy), round(xa * sx), round(ya * sy))

    def anchor(a, g):
        sx, bx, sy, by = aff[g]
        x = a.XCoordinate + dev(getattr(a, 'XDeviceTable', None), inst(wt(g, 0)))
        y = a.YCoordinate + dev(getattr(a, 'YDeviceTable', None), inst(wt(g, 1)))
        return round(sx * x + bx), round(sy * y + by)

    gp = vf['GPOS'].table
    skip_h = set(punct) | {n + '.lat' for n in raised}
    feats = {}
    for r in gp.FeatureList.FeatureRecord:
        if r.FeatureTag in GPOS_KEEP:
            lst = feats.setdefault(r.FeatureTag, [])
            for li in r.Feature.LookupListIndex:
                if li not in lst:
                    lst.append(li)
    mark_defs, blocks, mark_glyphs = [], [], set()
    stats = {}
    for tag, lis in feats.items():
        lk_text = []
        for li in lis:
            lk = gp.LookupList.Lookup[li]
            name = f'{tag.upper()}_{li}'
            body, seen = [], set()
            for s in lk.SubTable:
                t = lk.LookupType
                if t == 9:
                    t, s = s.ExtensionLookupType, s.ExtSubTable
                if t == 1:
                    for i, g in enumerate(s.Coverage.glyphs):
                        horiz = tag in ('palt', 'halt')
                        if g in seen or (horiz and (g in skip_h or cls[g] == 'han')):
                            continue
                        seen.add(g)
                        v = vrec(s.Value if s.Format == 1 else s.Value[i], g)
                        if any(v) or VFM:
                            body.append(f'pos {g} <{v[0]} {v[1]} {v[2]} {v[3]}>;')
                elif t == 2 and s.Format == 1:
                    for i, g1 in enumerate(s.Coverage.glyphs):
                        for rec in s.PairSet[i].PairValueRecord:
                            g2 = rec.SecondGlyph
                            if (g1, g2) in seen or g1 in skip_h or g2 in skip_h:
                                continue
                            seen.add((g1, g2))
                            v = vrec(rec.Value1, g1)
                            if any(v) or VFM:
                                body.append(f'pos {g1} {g2} <{v[0]} {v[1]} {v[2]} {v[3]}>;')
                elif t == 4:
                    for j, m in enumerate(s.MarkCoverage.glyphs):
                        mr = s.MarkArray.MarkRecord[j]
                        x, y = anchor(mr.MarkAnchor, m)
                        mark_defs.append(f'markClass {m} <anchor {x} {y}> @M{li}_{mr.Class};')
                        mark_glyphs.add(m)
                    for i, b in enumerate(s.BaseCoverage.glyphs):
                        parts = []
                        for ci, a in enumerate(s.BaseArray.BaseRecord[i].BaseAnchor):
                            if a is not None:
                                x, y = anchor(a, b)
                                parts.append(f'<anchor {x} {y}> mark @M{li}_{ci}')
                        if parts:
                            body.append(f'pos base {b} ' + ' '.join(parts) + ';')
            stats[name] = len(body)
            if body:
                lk_text.append(f'lookup {name} {{\n' + '\n'.join(body) + f'\n}} {name};')
        if tag == 'palt':
            # proportional Hangul (our own)
            sylls = [g for g in hang_geo if cls[g] == 'han' and any(is_syll(c) for c in inv_cm.get(g, []))]
            base = st.mean(hang_geo[g][1] - hang_geo[g][2] - hang_geo[g][3] for g in sylls)
            T = (PROP_MEAN - base) / 2
            body, prop_adv = [], []
            for g, (lsb, ink, inl, inr) in hang_geo.items():
                pl, pr = max(T - inl, 8), max(T - inr, 8)
                dx, dadv = round(pl - lsb), round(pl + ink + pr - W)
                if g in sylls:
                    prop_adv.append(W + dadv)
                if dx or dadv or VFM:
                    body.append(f'pos {g} <{dx} 0 {dadv} 0>;')
            stats['PALT_HAN'] = len(body)
            stats['prop_mean'] = round(st.mean(prop_adv), 1)
            stats['T'] = round(T, 1)
            lk_text.append('lookup PALT_HAN {\n' + '\n'.join(body) + '\n} PALT_HAN;')
        if lk_text:
            blocks.append(f'feature {tag} {{\n' + '\n'.join(lk_text) + f'\n}} {tag};')

    # kerning: the source pairs among proportional glyphs, at the Latin x weight
    kern_lines = []
    allowed = {g for g in order if cls[g] == 'lat' and g not in skip_h}
    ik = inst(wts['lat'][0])
    seen = set()
    for r in gp.FeatureList.FeatureRecord:
        if r.FeatureTag != 'kern':
            continue
        for li in r.Feature.LookupListIndex:
            lk = gp.LookupList.Lookup[li]
            for s in lk.SubTable:
                t = lk.LookupType
                if t == 9:
                    t, s = s.ExtensionLookupType, s.ExtSubTable
                if t != 2:
                    continue
                if s.Format == 1:
                    for i, g1 in enumerate(s.Coverage.glyphs):
                        if g1 not in allowed:
                            continue
                        for rec in s.PairSet[i].PairValueRecord:
                            g2 = rec.SecondGlyph
                            if g2 not in allowed or (g1, g2) in seen:
                                continue
                            seen.add((g1, g2))
                            v1 = rec.Value1
                            x = (getattr(v1, 'XAdvance', 0) or 0) + dev(getattr(v1, 'XAdvDevice', None), ik) if v1 else 0
                            x = round(x * SXL)
                            if x or VFM:
                                kern_lines.append((g1, g2, x))
                else:
                    c2g = {}
                    for g, c in s.ClassDef2.classDefs.items():
                        c2g.setdefault(c, []).append(g)
                    for g1 in s.Coverage.glyphs:
                        if g1 not in allowed:
                            continue
                        c1 = s.ClassDef1.classDefs.get(g1, 0)
                        for c2, g2s in c2g.items():
                            v1 = s.Class1Record[c1].Class2Record[c2].Value1
                            x = (getattr(v1, 'XAdvance', 0) or 0) + dev(getattr(v1, 'XAdvDevice', None), ik) if v1 else 0
                            x = round(x * SXL)
                            for g2 in g2s:
                                if (x or VFM) and g2 in allowed and (g1, g2) not in seen:
                                    seen.add((g1, g2))
                                    kern_lines.append((g1, g2, x))
    # the lowered hyphen and en dash keep the pairs of their default glyph
    low = {n: n + '.lat' for n in raised if n not in punct}
    more = []
    for g1, g2, x in kern_lines:
        if g1 in low:
            more.append((low[g1], g2, x))
        if g2 in low:
            more.append((g1, low[g2], x))
    kern_lines += more
    blocks.append('feature kern {\nlookup KERN {\n' + '\n'.join(f'pos {a} {b} {x};' for a, b, x in kern_lines) + '\n} KERN;\n} kern;')
    stats['kern_pairs'] = len(kern_lines)

    # BASE: ideographic face of the scaled hanja
    bt = vf['BASE'].table
    binst = (XInst if VFM else Inst)(vf, bt.VarStore)
    base_txt = []
    for axname, axis in (('HorizAxis', 0), ('VertAxis', 1)):
        a = getattr(bt, axname)
        tags = a.BaseTagList.BaselineTag
        rows = []
        for rec in a.BaseScriptList.BaseScriptRecord:
            bv = rec.BaseScript.BaseValues
            vals = []
            for tg, c in zip(tags, bv.BaseCoord):
                v = c.Coordinate + (dev(getattr(c, 'DeviceTable', None), binst(wts['fw'][1 - axis])) if c.Format == 3 else 0)
                if tg in ('icfb', 'icft'):
                    v = cyh + (v - cyh) * SFW if axis == 0 else 500 + (v - 500) * SFW
                vals.append(str(round(v)))
            rows.append(f'{rec.BaseScriptTag} {tags[bv.DefaultIndex]} ' + ' '.join(vals))
        base_txt.append(f'{axname}.BaseTagList ' + ' '.join(tags) + ';')
        base_txt.append(f'{axname}.BaseScriptList ' + ', '.join(rows) + ';')

    vg = vf['GDEF'].table.GlyphClassDef.classDefs
    marks = sorted(set(g for g, c in vg.items() if c == 3) | mark_glyphs)
    gpos_fea = '\n'.join(f'languagesystem {s} {l};' for s, l in LANGSYS) + '\n'
    gpos_fea += 'table GDEF {\nGlyphClassDef , , [' + ' '.join(marks) + '], ;\n} GDEF;\n'
    gpos_fea += 'table BASE {\n' + '\n'.join(base_txt) + '\n} BASE;\n'
    gpos_fea += '\n'.join(mark_defs) + '\n' + '\n'.join(blocks) + '\n'

    # ---------------- GSUB: the source table plus our calt ----------------
    def names(cps):
        return sorted({cmap[c] for c in cps if c in cmap})

    def script_ok(c):
        return c < 0x0530 or 0x1E00 <= c <= 0x1EFF or 0xFB00 <= c <= 0xFB06

    lc_cps = [c for c in cmap if script_ok(c) and unicodedata.category(chr(c)) == 'Ll']
    let_cps = [c for c in cmap if script_ok(c) and unicodedata.category(chr(c))[0] == 'L']
    latd_cps = let_cps + [c for c in cmap if script_ok(c) and unicodedata.category(chr(c)) == 'Nd']
    LC, LET, LATD = set(names(lc_cps)), set(names(let_cps)), set(names(latd_cps))
    # Latin ligatures and precomposed accent glyphs reached through ccmp and liga
    g = vf['GSUB'].table
    for li in closure(g, ('ccmp', 'liga')):
        for s in g.LookupList.Lookup[li].SubTable:
            s = getattr(s, 'ExtSubTable', s)
            for first, ligs in (getattr(s, 'ligatures', None) or {}).items():
                for lig in ligs:
                    for cl_, src_ in ((LC, LC), (LET, LET), (LATD, LATD)):
                        if first in src_:
                            cl_.add(lig.LigGlyph)
    for st_ in (LC, LET, LATD):
        st_ -= set(raised) | set(punct)

    def cl(cps):
        return ' '.join(names(cps))

    def cll(cps):
        return ' '.join(n + '.lat' for n in names(cps))

    brk = set(names(OPN_B + CLS_B))
    qts = set(names(OPN_Q + CLS_Q))
    nbb = [n for n in order if n not in brk and n[:-4] not in brk]
    nbq = [n for n in order if n not in qts and n[:-4] not in qts]
    # a closing bracket or quote follows the height of its opening one, looked for up to SPAN glyphs back
    rules = []
    for k in range(SPAN):
        rules.append('  sub @OPNB_L' + ' @NBB' * k + " @CLSB' lookup LOWER;")
    for k in range(SPAN):
        rules.append('  ignore sub @OPNB' + ' @NBB' * k + " @CLSB';")
    # quotes look past apostrophes and other closing quotes for their opening one (1.101)
    qrules = []
    for k in range(SPAN):
        qrules.append('  sub @OPNQ_L' + ' @NBQ2' * k + " @CLSQ' lookup LOWER;")
    for k in range(SPAN):
        qrules.append('  ignore sub @OPNQ' + ' @NBQ2' * k + " @CLSQ';")
    calt_fea = '\n'.join(f'languagesystem {s} {l};' for s, l in LANGSYS) + f'''
@LC = [{' '.join(sorted(LC))}];
@LET = [{' '.join(sorted(LET))}];
@LATD = [{' '.join(sorted(LATD))}];
@AFT = [{cl(AFTER)}];
@OPNB = [{cl(OPN_B)}];
@OPNB_L = [{cll(OPN_B)}];
@CLSB = [{cl(CLS_B)}];
@OPNQ = [{cl(OPN_Q)}];
@OPNQ_L = [{cll(OPN_Q)}];
@CLSQ = [{cl(CLS_Q)}];
@DASH = [{cl(DASH)}];
@NBB = [{' '.join(nbb)}];
@NBQ = [{' '.join(nbq)}];
@NBQ2 = [@NBQ @CLSQ {cll(CLS_Q)}];
@ANY = [@NBQ2 @OPNQ @OPNQ_L];
@APOS = [{cl([0x2019])}];
lookup LOWER {{
{chr(10).join(f'  sub {n} by {n}.lat;' for n in names(RAISE))}
}} LOWER;
feature calt {{
  sub @OPNB' lookup LOWER @LET;
{chr(10).join(rules)}
  sub @LET @CLSB' lookup LOWER;
  sub @LET @AFT @CLSB' lookup LOWER;
  sub @OPNQ' lookup LOWER @LATD;
  sub @LET @APOS' lookup LOWER @LET;
{chr(10).join(qrules)}
  sub{' @ANY' * (SPAN - 1)} @LATD @CLSQ' lookup LOWER;
  sub{' @ANY' * (SPAN - 2)} @LATD @AFT @CLSQ' lookup LOWER;
  sub @LC @DASH' lookup LOWER;
  sub @DASH' lookup LOWER @LC;
}} calt;
'''
    tmp = TTFont()
    tmp.setGlyphOrder(order)
    addOpenTypeFeaturesFromString(tmp, calt_fea, tables={'GSUB'})
    ours = tmp['GSUB'].table
    vf['GSUB'].table.ensureDecompiled(recurse=True)
    G = copy.deepcopy(vf['GSUB'].table)
    off = len(G.LookupList.Lookup)
    for lk in ours.LookupList.Lookup:
        for s in lk.SubTable:
            for rec in nested_records(getattr(s, 'ExtSubTable', s)):
                rec.LookupListIndex += off
        G.LookupList.Lookup.append(lk)
    G.LookupList.LookupCount = len(G.LookupList.Lookup)
    our_calt = [i + off for r in ours.FeatureList.FeatureRecord if r.FeatureTag == 'calt' for i in r.Feature.LookupListIndex]
    our_calt = sorted(set(our_calt))
    n_calt = 0
    for r in G.FeatureList.FeatureRecord:
        if r.FeatureTag == 'calt':
            r.Feature.LookupListIndex = list(our_calt)
            r.Feature.LookupCount = len(our_calt)
            n_calt += 1
    assert n_calt, 'no calt records in the source GSUB'
    # locl: the source swaps punctuation and the space for wider Korean forms when text is tagged Korean,
    # and digits for other forms in untagged Latin runs; both would bypass the spacing above, so it goes
    n_locl = drop_features(G, DROP_GSUB)

    # ---------------- assemble ----------------
    vo = vf['VORG']
    vorg = dict(vo.VOriginRecords)
    cmap_out = dict(cmap)
    uvs = []
    for t in vf['cmap'].tables:
        if t.format == 14:
            for sel, lst in t.uvsDict.items():
                uvs += [(u, sel, gn) for u, gn in lst]
            break
    fb = FontBuilder(1000, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap_out, uvs=uvs)
    cs, metrics, vmetrics, vorigins = {}, {}, {}, {}
    for n in order:
        val, adv = glyphs[n]
        pen = T2CharStringPen(adv, None)
        geom.replay(val, pen)
        cs[n] = pen.getCharString(optimize=not VFM)
        b = geom.bounds(val) if val else None
        metrics[n] = (int(adv), int(round(b[0])) if b else 0)
        base = n[:-4] if n.endswith('.lat') else n
        vy = vorg.get(base, vo.defaultVertOriginY)
        if vy != vo.defaultVertOriginY:
            vorigins[n] = vy
        vmetrics[n] = (vm[base][0], int(round(vy - b[3])) if b else 0)
    fam_en, fam_ko = 'Folded Myeongjo', '접힌명조'
    ps = 'FoldedMyeongjo-' + style
    copy_s = ("Copyright 2017-2022 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. "
              "Copyright 2026 Folded Press (https://notjust.co.kr).")
    fb.setupCFF(ps, {'FullName': f'{fam_en} {style}', 'FamilyName': fam_en, 'Weight': style, 'Notice': copy_s,
                     'version': VERSION}, cs, {})
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1151, descent=-286)
    fb.setupVerticalMetrics(vmetrics)
    fb.setupVerticalHeader(ascent=500, descent=-500)
    fb.setupVerticalOrigins(vorigins, defaultVerticalOrigin=vo.defaultVertOriginY)
    fb.setupNameTable({
        'copyright': copy_s,
        'familyName': {'en': fam_en, 'ko': fam_ko},
        'styleName': style,
        'uniqueFontIdentifier': f'{VERSION};FLDP;{ps}',
        'fullName': {'en': f'{fam_en} {style}', 'ko': f'{fam_ko} {style}'},
        'psName': ps,
        'version': f'Version {VERSION}',
        'manufacturer': 'Folded Press',
        'designer': 'Han Haram Design Studio',
        'vendorURL': 'https://notjust.co.kr',
        'designerURL': 'https://notjust.co.kr',
        'licenseDescription': 'This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org',
        'licenseInfoURL': 'https://openfontlicense.org',
    })
    fb.setupOS2(sTypoAscender=880, sTypoDescender=-120, sTypoLineGap=0, usWinAscent=1151, usWinDescent=286,
                sxHeight=514, sCapHeight=729, fsType=0, achVendID='FLDP', usWeightClass=wclass,
                fsSelection=(0x20 if style == 'Bold' else 0x40))
    fb.setupPost(keepGlyphNames=False, underlinePosition=vf['post'].underlinePosition,
                 underlineThickness=vf['post'].underlineThickness)
    f = fb.font
    f['head'].macStyle = 1 if style == 'Bold' else 0
    f['head'].fontRevision = float(VERSION)
    f['GSUB'] = newTable('GSUB')
    f['GSUB'].table = G
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, f'gpos_{style}.fea'), 'w').write(gpos_fea)
    open(os.path.join(OUT, f'calt_{style}.fea'), 'w').write(calt_fea)
    addOpenTypeFeaturesFromString(f, gpos_fea, tables={'GPOS', 'GDEF', 'BASE'})
    f['OS/2'].recalcUnicodeRanges(f)
    f['OS/2'].recalcCodePageRanges(f)
    path = os.path.join(OUT, f'{style}-raw.otf')
    f.save(path)
    size_raw = os.path.getsize(path)
    if not VFM:
        import cffsubr
        f = TTFont(path)
        cffsubr.subroutinize(f)
        f.save(path)
    json.dump(cls, open(os.path.join(OUT, f'classes_{style}.json'), 'w'))
    from collections import Counter
    return {'style': style, 'V': V, 'H': H, 'ratio': round(V / H, 2),
            'w_han': [round(x, 3 if VFM else None) for x in wts['han']], 'w_fw': [round(x, 3 if VFM else None) for x in wts['fw']],
            'w_lat': [round(x, 3 if VFM else None) for x in wts['lat']], 'fails': fails, 'glyphs': len(order),
            'classes': dict(Counter(cls.values())), 'codepoints': len(cmap_out), 'uvs': len(uvs),
            'raised': sorted(raised), 'calt_records': n_calt, 'locl_dropped': n_locl, 'stats': stats,
            'size_raw': size_raw, 'size': os.path.getsize(path)}


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    vf = TTFont(VF)
    cmap = vf.getBestCmap()
    g4 = vf.getGlyphSet(location={'wght': 400})
    cen = []
    for c in range(0x4E00, 0x9FA6, 53):
        if c in cmap:
            b = geom.bounds(geom.record(g4[cmap[c]]))
            if b:
                cen.append((b[1] + b[3]) / 2)
    cyh = st.median(cen)
    print('hanja center', round(cyh, 1), 'codepoints', len(cmap), flush=True)
    jobs = [(s, v, h, w, cyh) for s, v, h, w in STYLES if not ONLY or s == ONLY]
    with Pool(len(jobs)) as p:
        res = p.map(build, jobs)
    for r in res:
        print(json.dumps(r, ensure_ascii=False), flush=True)
    json.dump(res, open(os.path.join(OUT, 'build.json'), 'w'), ensure_ascii=False, indent=1)
