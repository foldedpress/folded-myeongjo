# 1.100 구조 점검: 본명조와 글자 대조, 1.001과 폭 대조, 문장부호 높이, 로마자 기준선, 표와 기능
# 사용: python3 -I verify_11.py 1.100-raw.otf 1.001.otf SourceHanSerifKR-VF.otf
import sys, collections
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
new, old, vfp = sys.argv[1:4]
N, O, VF = TTFont(new), TTFont(old), TTFont(vfp)
cn, co, cv = N.getBestCmap(), O.getBestCmap(), VF.getBestCmap()
print('glyphs', len(N.getGlyphOrder()), 'source', len(VF.getGlyphOrder()))
print('codepoints', len(cn), 'source', len(cv), 'same set', set(cn) == set(cv), 'new vs 1.001', len(set(cn) - set(co)))
def uvs(f):
    for t in f['cmap'].tables:
        if t.format == 14:
            return sum(len(v) for v in t.uvsDict.values())
    return 0
print('UVS', uvs(N), 'source', uvs(VF))
hn, ho = N['hmtx'], O['hmtx']
diff = [(c, ho[co[c]][0], hn[cn[c]][0]) for c in sorted(co) if c in cn and ho[co[c]][0] != hn[cn[c]][0]]
print('advance changes vs 1.001:', len(diff))
for c, a, b in diff:
    print('  ', hex(c), chr(c), a, '->', b)
gs = N.getGlyphSet()
def bb(n):
    p = BoundsPen(gs); gs[n].draw(p); return p.bounds
han = [cn[ord(ch)] for ch in '가나다라마바사아자차카타파하한글명조본문']
hc = sum((bb(n)[1] + bb(n)[3]) / 2 for n in han) / len(han)
print('Hangul centre', round(hc))
for ch in '()[]“”‘’—–-':
    n = cn[ord(ch)]; b = bb(n); bl = bb(n + '.lat')
    print('  ', ch, n, 'default centre', round((b[1] + b[3]) / 2), '.lat centre', round((bl[1] + bl[3]) / 2))
print('Latin baseline (yMin) and cap/x top:')
for ch in 'HMmWnoxЖшж%№':
    if ord(ch) in cn:
        b = bb(cn[ord(ch)]); print('  ', ch, 'yMin', round(b[1]), 'yMax', round(b[3]), 'adv', hn[cn[ord(ch)]][0])
def feats(f, t):
    if t not in f: return []
    return sorted({r.FeatureTag for r in f[t].table.FeatureList.FeatureRecord})
print('GSUB', feats(N, 'GSUB'))
print('GPOS', feats(N, 'GPOS'))
print('tables', sorted(t for t in N.keys() if t != 'GlyphOrder'))
print('OS/2 codepage', hex(N['OS/2'].ulCodePageRange1), 'Korean bit', bool(N['OS/2'].ulCodePageRange1 & (1 << 19)))
