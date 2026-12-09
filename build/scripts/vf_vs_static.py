# 가변판을 어떤 굵기에서 뽑은 윤곽과 고정 굵기 판의 윤곽을 글리프마다 견준다
# 사용: python3 -I vf_vs_static.py <가변판> <굵기> <고정 굵기 OTF>
import sys, collections
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
vf, w, sp = TTFont(sys.argv[1]), float(sys.argv[2]), TTFont(sys.argv[3])
gv, gs = vf.getGlyphSet(location={'wght': w}), sp.getGlyphSet()
hist, skipped, worst, adv = collections.Counter(), 0, [], 0
for g in sp.getGlyphOrder():
    a, b = RecordingPen(), RecordingPen(); gv[g].draw(a); gs[g].draw(b)
    A = [pt for _, x in a.value for pt in x]; B = [pt for _, x in b.value for pt in x]
    if len(A) != len(B):
        skipped += 1; continue
    d = max((max(abs(x1 - x2), abs(y1 - y2)) for (x1, y1), (x2, y2) in zip(A, B)), default=0)
    hist[round(d)] += 1
    if d > 2: worst.append((round(d, 1), g))
    if abs(gv[g].width - gs[g].width) > 1: adv += 1
print('wght', w, 'point diff histogram', sorted(hist.items()), 'skipped', skipped, 'advance diffs >1', adv)
print('worst', sorted(worst, reverse=True)[:12])
