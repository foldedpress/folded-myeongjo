# 마스터 글꼴끼리 글리프마다 윤곽 명령 순서가 같은지 본다(가변판으로 묶을 수 있는지)
# 사용: python3 -I compat_check.py <기본 마스터> <다른 마스터> ...
import sys, collections
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
fonts = [TTFont(p) for p in sys.argv[1:]]
gss = [f.getGlyphSet() for f in fonts]
order = fonts[0].getGlyphOrder()
assert all(f.getGlyphOrder() == order for f in fonts), 'glyph order differs'
bad = []
kinds = collections.Counter()
for g in order:
    recs = []
    for gs in gss:
        p = RecordingPen(); gs[g].draw(p); recs.append(p.value)
    sig = [[op for op, _ in r] for r in recs]
    if any(s != sig[0] for s in sig[1:]):
        bad.append(g)
        a, b = sig[0], next(s for s in sig[1:] if s != sig[0])
        kinds[(len(a) - len(b), a.count('closePath') - b.count('closePath'), a.count('lineTo') - b.count('lineTo'), a.count('curveTo') - b.count('curveTo'))] += 1
print('glyphs', len(order), 'incompatible', len(bad))
print('examples', bad[:30])
print('kinds (dlen, dclose, dline, dcurve)', kinds.most_common(12))
