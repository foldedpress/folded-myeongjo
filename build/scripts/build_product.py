"""Folded Myeongjo (접힌명조) build from Source Han Serif KR VF."""
import sys, os, json, statistics as st
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.varLib.models import normalizeLocation, piecewiseLinearMap
from fontTools.varLib.varStore import VarStoreInstancer
import geom

VF, OUT = sys.argv[1], sys.argv[2]
CAL = json.load(open('/home/claude/work/cal.json'))
WS, VS, HS, CY = CAL['w'], CAL['V'], CAL['H'], CAL['cy']
CX = 483.0
W = 910                 # Hangul and full-width advance
SXH, SYH = 0.95, 0.98   # Hangul module scale
SFW = 0.91              # Hanja and full-width symbols, uniform
SXL = 0.95              # Latin and half-width, horizontal only
D = 100.0
YS = [-100 + 20 * i for i in range(49)]
PROP_MEAN = 870         # mean Hangul advance in proportional (palt) mode

STYLES = [
    # name, vertical stem, horizontal stroke, usWeightClass
    ('Regular', 76.0, 61.0, 400),
    ('Bold', 112.0, 76.0, 700),
]

PUNCT = {
    0x28: (30, 12, 72), 0x29: (12, 30, 72),
    0x5B: (34, 14, 72), 0x5D: (14, 34, 72),
    0x201C: (40, 12, 40), 0x201D: (12, 40, 40),
    0x2018: (40, 12, 40), 0x2019: (12, 40, 40),
    0x2E: (28, 60, 0), 0x2C: (28, 60, 0),
    0x3A: (40, 60, 0), 0x3B: (40, 60, 0),
    0x21: (40, 55, 0), 0x3F: (40, 50, 0),
    0x300C: (70, 15, 0), 0x300D: (15, 70, 0),
    0x300E: (70, 15, 0), 0x300F: (15, 70, 0),
    0x3008: (60, 15, 0), 0x3009: (15, 60, 0),
    0x300A: (60, 15, 0), 0x300B: (15, 60, 0),
    0x2014: (30, 30, 106),
    0x2026: (60, 60, 0),
}
OPN = [0x28, 0x5B, 0x201C, 0x2018]
CLS = [0x29, 0x5D, 0x201D, 0x2019]


def is_hangul(c):
    return 0xAC00 <= c <= 0xD7A3 or 0x3131 <= c <= 0x318E


def is_hanja(c):
    return 0x4E00 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF


def ksx2(c):
    try:
        return len(chr(c).encode('euc_kr')) == 2
    except UnicodeEncodeError:
        return False


def inv(curve, target):
    for i in range(len(curve) - 1):
        a, b = curve[i], curve[i + 1]
        if a <= target <= b:
            return WS[i] + (target - a) * (WS[i + 1] - WS[i]) / (b - a)
    return WS[0] if target < curve[0] else WS[-1]


def gname(c):
    return 'uni%04X' % c


def codepoints(cmap):
    cps = set(range(0xAC00, 0xD7A4))
    cps |= {c for c in range(0x3000, 0x10000) if c not in cps and ksx2(c)}
    cps |= {c for c in range(0xA0, 0x3000) if ksx2(c)}
    cps |= set(range(0x20, 0x7F)) | set(range(0xA0, 0x180)) | set(range(0x2010, 0x205F))
    cps |= {0x20A9, 0x20AC, 0x2116, 0x2122, 0x2212, 0x2190, 0x2191, 0x2192, 0x2193}
    return sorted(c for c in cps if c in cmap)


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


def latin_kern(vf, w, rev, allowed):
    """Flatten the source 'kern' pairs among allowed glyphs, evaluated at weight w."""
    gpos = vf['GPOS'].table
    inst = VarStoreInstancer(vf['GDEF'].table.VarStore, vf['fvar'].axes, norm_loc(vf, w))

    def val(v):
        if v is None:
            return 0
        x = getattr(v, 'XAdvance', 0) or 0
        dev = getattr(v, 'XAdvDevice', None)
        if dev is not None and getattr(dev, 'DeltaFormat', 0) == 0x8000:
            x += inst[(dev.StartSize << 16) + dev.EndSize]
        return x

    subs = []
    seen = set()
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag != 'kern':
            continue
        for li in fr.Feature.LookupListIndex:
            if li in seen:
                continue
            seen.add(li)
            lk = gpos.LookupList.Lookup[li]
            for s in lk.SubTable:
                t = lk.LookupType
                if t == 9:
                    t, s = s.ExtensionLookupType, s.ExtSubTable
                if t == 2:
                    subs.append(s)
    prepared = []
    for s in subs:
        idx = {g: i for i, g in enumerate(s.Coverage.glyphs)}
        if s.Format == 1:
            pm = {g: {r.SecondGlyph: r.Value1 for r in s.PairSet[i].PairValueRecord} for g, i in idx.items()}
            prepared.append((1, idx, pm))
        else:
            prepared.append((2, idx, s))
    allowed = list(allowed)
    pairs = {}
    for g1 in allowed:
        tabs = [t for t in prepared if g1 in t[1]]
        if not tabs:
            continue
        for g2 in allowed:
            for fmt, idx, obj in tabs:
                if fmt == 1:
                    v1 = obj[g1].get(g2)
                    if v1 is None:
                        continue
                    v = val(v1)
                else:
                    c1 = obj.ClassDef1.classDefs.get(g1, 0)
                    c2 = obj.ClassDef2.classDefs.get(g2, 0)
                    v = val(obj.Class1Record[c1].Class2Record[c2].Value1)
                v = round(v * SXL)
                if v:
                    pairs[(rev[g1], rev[g2])] = v
                break
    return pairs


def build(args):
    style, V, H, wclass, cyh = args
    vf = TTFont(VF)
    cmap = vf.getBestCmap()
    cache = {}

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
    fails = 0
    glyphs = {'.notdef': ([('moveTo', ((50, 0),)), ('lineTo', ((450, 0),)), ('lineTo', ((450, 700),)), ('lineTo', ((50, 700),)), ('closePath', ()),
                           ('moveTo', ((100, 50),)), ('lineTo', ((100, 650),)), ('lineTo', ((400, 650),)), ('lineTo', ((400, 50),)), ('closePath', ())], 500)}
    order = ['.notdef']
    cmap_out = {}
    alts = {}
    hang_geo = {}
    cps = codepoints(cmap)
    for c in cps:
        src = cmap[c]
        orig_adv = vf['hmtx'][src][0]
        if is_hangul(c):
            cls = 'han'
        elif is_hanja(c) or orig_adv >= 900:
            cls = 'fw'
        else:
            cls = 'lat'
        ax, ay = wts[cls]
        vx = geom.record(gs(ax)[src])
        if abs(ax - ay) > 0.25:
            val = geom.combine(vx, geom.record(gs(ay)[src]))
            if val is None:
                fails += 1
                val = vx
        else:
            val = vx
        if cls == 'han':
            val = geom.mapxy(val, lambda p: (CX + (p[0] - CX) * SXH, CY + (p[1] - CY) * SYH))
            adv = W
            b = geom.bounds(val)
            if b and b[2] - b[0] > W - 18:
                k, cxg = (W - 18) / (b[2] - b[0]), (b[0] + b[2]) / 2
                val = geom.mapxy(val, lambda p: (cxg + (p[0] - cxg) * k, p[1]))
                b = geom.bounds(val)
            if b:
                inl, inr = insets(val, b)
                ink = b[2] - b[0]
                lsb = (W - ink + inr - inl) / 2
                if lsb < 3 or W - ink - lsb < 3:
                    lsb = (W - ink) / 2
                dx = lsb - b[0]
                val = geom.mapxy(val, lambda p: (p[0] + dx, p[1]))
                hang_geo[c] = (lsb, ink, inl, inr)
        elif cls == 'fw':
            val = geom.mapxy(val, lambda p: (W / 2 + (p[0] - 500) * SFW, cyh + (p[1] - cyh) * SFW))
            adv = W
        else:
            val = geom.mapxy(val, lambda p: (p[0] * SXL, p[1]))
            adv = round(gs(ax)[src].width * SXL)
        if c in PUNCT and val:
            lt, rt, dy = PUNCT[c]
            b = geom.bounds(val)
            if b:
                dx = lt - b[0]
                val = geom.mapxy(val, lambda p: (p[0] + dx, p[1]))
                adv = round(lt + (b[2] - b[0]) + rt)
                if dy:
                    alts[gname(c) + '.hang'] = (geom.mapxy(val, lambda p: (p[0], p[1] + dy)), adv)
        if c == 0x20:
            n = 'space'
        else:
            n = gname(c)
        glyphs[n] = (val, adv)
        order.append(n)
        cmap_out[c] = n
    if 0xA0 not in cmap_out:
        cmap_out[0xA0] = 'space'
    for n, v in alts.items():
        glyphs[n] = v
        order.append(n)

    # proportional mode (palt) for Hangul
    sylls = [c for c in hang_geo if 0xAC00 <= c <= 0xD7A3]
    base = st.mean(hang_geo[c][1] - hang_geo[c][2] - hang_geo[c][3] for c in sylls)
    T = (PROP_MEAN - base) / 2
    palt = []
    prop_adv = []
    for c, (lsb, ink, inl, inr) in hang_geo.items():
        pl = max(T - inl, 8)
        pr = max(T - inr, 8)
        padv = pl + ink + pr
        dx, dadv = round(pl - lsb), round(padv - W)
        if 0xAC00 <= c <= 0xD7A3:
            prop_adv.append(W + dadv)
        if dx or dadv:
            palt.append(f'  pos {gname(c)} <{dx} 0 {dadv} 0>;')

    # Latin kerning from the source, evaluated at the Latin x weight
    rev = {}
    for c in cps:
        if not (is_hangul(c) or is_hanja(c)) and vf['hmtx'][cmap[c]][0] < 900 and c not in PUNCT:
            rev[cmap[c]] = 'space' if c == 0x20 else gname(c)
    kern = latin_kern(vf, wts['lat'][0], rev, list(rev))

    fb = FontBuilder(1000, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap_out)
    cs, metrics = {}, {}
    for n in order:
        val, adv = glyphs[n]
        pen = T2CharStringPen(adv, None)
        geom.replay(val, pen)
        cs[n] = pen.getCharString()
        b = geom.bounds(val) if val else None
        metrics[n] = (int(adv), int(round(b[0])) if b else 0)
    fam_en, fam_ko = 'Folded Myeongjo', '접힌명조'
    ps = 'FoldedMyeongjo-' + style
    copy = ("Copyright 2017-2022 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. "
            "Copyright 2026 Folded Press (https://notjust.co.kr).")
    fb.setupCFF(ps, {'FullName': f'{fam_en} {style}', 'FamilyName': fam_en, 'Weight': style, 'Notice': copy, 'version': '1.000'}, cs, {})
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1151, descent=-286)
    fb.setupNameTable({
        'copyright': copy,
        'familyName': {'en': fam_en, 'ko': fam_ko},
        'styleName': style,
        'uniqueFontIdentifier': f'1.000;FLDP;{ps}',
        'fullName': {'en': f'{fam_en} {style}', 'ko': f'{fam_ko} {style}'},
        'psName': ps,
        'version': 'Version 1.000',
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
    fb.setupPost()
    fb.font['head'].macStyle = 1 if style == 'Bold' else 0
    fb.font['head'].fontRevision = 1.0
    path = os.path.join(OUT, ps + '.otf')
    fb.save(path)

    cjk = ' '.join(n for n in order if n.startswith('uni') and '.' not in n and (is_hangul(int(n[3:], 16)) or is_hanja(int(n[3:], 16))))
    kern_lines = '\n'.join(f'  pos {a} {b} {v};' for (a, b), v in sorted(kern.items()))
    fea = f'''languagesystem DFLT dflt;
languagesystem hang dflt;
languagesystem latn dflt;
@CJK = [{cjk}];
@BOPEN = [uni300C uni300E uni3008 uni300A];
@BCLOSE = [uni300D uni300F uni3009 uni300B];
@OPN = [{' '.join(gname(c) for c in OPN)}];
@OPNH = [{' '.join(gname(c) + '.hang' for c in OPN)}];
@CLS = [{' '.join(gname(c) for c in CLS)}];
@CLSH = [{' '.join(gname(c) + '.hang' for c in CLS)}];
@AFT = [uni002E uni002C uni0021 uni003F];
lookup TOHANG {{
  sub @OPN by @OPNH;
  sub @CLS by @CLSH;
  sub uni2014 by uni2014.hang;
}} TOHANG;
feature calt {{
  sub @OPN' lookup TOHANG [@CJK @BOPEN];
  sub @OPN' lookup TOHANG @OPN [@CJK @BOPEN];
  sub [@CJK @BCLOSE] @CLS' lookup TOHANG;
  sub [@CJK @BCLOSE] @AFT @CLS' lookup TOHANG;
  sub [@CJK @BCLOSE] @CLSH @CLS' lookup TOHANG;
  sub @CJK uni2014' lookup TOHANG;
  sub uni2014' lookup TOHANG @CJK;
}} calt;
feature palt {{
{chr(10).join(palt)}
}} palt;
feature kern {{
{kern_lines}
}} kern;
'''
    f = TTFont(path)
    addOpenTypeFeaturesFromString(f, fea)
    try:
        f['OS/2'].recalcUnicodeRanges(f)
        f['OS/2'].recalcCodePageRanges(f)
    except Exception as e:
        print('ranges skipped', e)
    f.save(path)
    size_before = os.path.getsize(path)
    try:
        import cffsubr
        f = TTFont(path)
        cffsubr.subroutinize(f)
        f.save(path)
    except Exception as e:
        print('subroutinize skipped', e)
    f = TTFont(path)
    f.flavor = 'woff2'
    f.save(os.path.join(OUT, ps + '.woff2'))
    return {'style': style, 'V': V, 'H': H, 'ratio': round(V / H, 2), 'w_han': [round(x) for x in wts['han']],
            'w_fw': [round(x) for x in wts['fw']], 'w_lat': [round(x) for x in wts['lat']], 'fails': fails,
            'glyphs': len(order), 'hangul': len(sylls), 'T': round(T, 1), 'prop_mean': round(st.mean(prop_adv), 1),
            'kern_pairs': len(kern), 'palt': len(palt), 'size_raw': size_before, 'size': os.path.getsize(path)}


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
    print('hanja center', round(cyh, 1), 'codepoints', len(codepoints(cmap)), flush=True)
    with Pool(2) as p:
        res = p.map(build, [(s, v, h, w, cyh) for s, v, h, w in STYLES])
    for r in res:
        print(json.dumps(r, ensure_ascii=False), flush=True)
    json.dump(res, open(os.path.join(OUT, 'build.json'), 'w'), ensure_ascii=False, indent=1)
