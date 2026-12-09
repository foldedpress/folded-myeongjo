# 자주 쓰는 한글 2,350자(KS X 1001)의 먹 면적 비율 중앙값을 잰다. 회색 농도
# 사용: python3 -I gray_value.py <글꼴> ...
import sys, statistics
from fontTools.ttLib import TTFont
from fontTools.pens.areaPen import AreaPen
ks = [c for c in range(0xAC00, 0xD7A4) if len(chr(c).encode('euc_kr', 'ignore')) == 2]
for path in sys.argv[1:]:
    f = TTFont(path); cm = f.getBestCmap(); gs = f.getGlyphSet(); hm = f['hmtx']
    v = []
    for c in ks:
        p = AreaPen(gs); gs[cm[c]].draw(p); v.append(abs(p.value) / (hm[cm[c]][0] * 1000))
    print(f'{statistics.median(v) * 100:.1f}', path)
