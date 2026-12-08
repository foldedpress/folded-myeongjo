import sys, os, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
from fontTools.ttLib import TTFont
import geom

f = TTFont(sys.argv[1], fontNumber=0)
cm = f.getBestCmap()
gs = f.getGlyphSet()
n = f['name']
upm = f['head'].unitsPerEm
print('name', n.getDebugName(4), '| upm', upm, '| glyphs', f['maxp'].numGlyphs)
print('license', (n.getDebugName(13) or '-')[:160].replace('\n', ' '), '|', n.getDebugName(14))
han = [c for c in range(0xAC00, 0xD7A4) if c in cm]
print('hangul', len(han), 'hanja', sum(0x4E00 <= c <= 0x9FFF for c in cm))
adv = Counter(gs[cm[c]].width for c in han)
print('hangul advance', adv.most_common(4))

def gpos_cover(tag):
    hit = set()
    if 'GPOS' not in f:
        return hit
    g = f['GPOS'].table
    for r in g.FeatureList.FeatureRecord:
        if r.FeatureTag != tag:
            continue
        for i in r.Feature.LookupListIndex:
            for s in g.LookupList.Lookup[i].SubTable:
                s = getattr(s, 'ExtSubTable', s)
                c = getattr(s, 'Coverage', None)
                if c:
                    hit |= set(c.glyphs)
    return hit
hg = {cm[c] for c in han}
print('kern hangul', len(gpos_cover('kern') & hg), '| palt hangul', len(gpos_cover('palt') & hg))
print('GSUB', sorted({r.FeatureTag for r in f['GSUB'].table.FeatureList.FeatureRecord}) if 'GSUB' in f else [])

def stem(ch, vertical=True):
    val = geom.record(gs[cm[ord(ch)]])
    cs = geom.contours_of(val)
    bb = [geom.bounds(c) for c in cs]
    if vertical:
        i = max(range(len(cs)), key=lambda k: bb[k][0])
        b = bb[i]
        xs = geom.hcross(geom.flatten(cs[i]), (b[1] + b[3]) / 2)
        return xs[1] - xs[0] if len(xs) >= 2 else None
    i = min(range(len(cs)), key=lambda k: bb[k][1])
    b = bb[i]
    ys = geom.vcross(geom.flatten(cs[i]), (b[0] + b[2]) / 2)
    return ys[1] - ys[0] if len(ys) >= 2 else None

V = [stem(c, True) for c in '이니디']
H = [stem(c, False) for c in '으그느']
print('vertical stem', [round(v, 1) for v in V if v], 'horizontal', [round(h, 1) for h in H if h],
      'ratio V/H', round(st.mean(v for v in V if v) / st.mean(h for h in H if h), 2))

rows = []
for c in han[::5]:
    g = gs[cm[c]]
    b = geom.bounds(geom.record(g))
    if b:
        rows.append((c, b[2] - b[0], b[3] - b[1], b[0], g.width - b[2], (b[1] + b[3]) / 2, b[1], b[3]))
def s(lbl, i):
    a = [r[i] for r in rows]
    print(lbl, 'min', round(min(a)), 'med', round(st.median(a)), 'max', round(max(a)))
s('ink width', 1); s('ink height', 2); s('lsb', 3); s('rsb', 4); s('center y', 5); s('bottom', 6); s('top', 7)
for ch in '가한이리를짠홍':
    g = gs[cm[ord(ch)]]
    b = geom.bounds(geom.record(g))
    print(ch, 'adv', g.width, 'bbox', [round(v) for v in b])
os2 = f['OS/2']
print('capHeight', getattr(os2, 'sCapHeight', None), 'xHeight', getattr(os2, 'sxHeight', None))
for ch in 'Hx(':
    if ord(ch) in cm:
        g = gs[cm[ord(ch)]]
        b = geom.bounds(geom.record(g))
        print(repr(ch), 'adv', g.width, 'bbox', [round(v) for v in b] if b else None)
