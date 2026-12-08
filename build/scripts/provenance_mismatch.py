# 구조가 어긋난 글리프에서 본명조 쪽에만 있는 선분이 무엇이고 길이가 얼마인지 본다
import sys, collections, difflib, math
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
names, vf = sys.argv[1], sys.argv[2]
N = TTFont(names); V = TTFont(vf)
ngs = N.getGlyphSet(); vcm = V.getBestCmap()
cm = N.getBestCmap(); rev = {}
for c, n in sorted(cm.items()): rev.setdefault(n, c)
def rec(gs, g):
    p = RecordingPen(); gs[g].draw(p); return p.value
def endpt(v, i):
    return v[i][1][-1] if v[i][1] else None
stats = collections.Counter(); lens = []; other = []
locs = [{'wght': w} for w in (250, 400, 700, 900)]
vsets = [V.getGlyphSet(location=l) for l in locs]
for nm in N.getGlyphOrder():
    c = rev.get(nm.split('.')[0]) if nm != '.notdef' else None
    if c is None or c not in vcm: continue
    a = rec(ngs, nm); b = rec(vsets[1], vcm[c])
    sa = [(o, len(x)) for o, x in a]; sb = [(o, len(x)) for o, x in b]
    if sa == sb: continue
    ops = [op for op in difflib.SequenceMatcher(None, sa, sb, autojunk=False).get_opcodes() if op[0] != 'equal']
    if len(ops) == 1 and ops[0][0] == 'insert' and ops[0][4] - ops[0][3] == 1:
        j = ops[0][3]; kind = sb[j][0]
        # 그 선분의 길이를 네 굵기에서 잰다
        L = []
        for vs in vsets:
            bb = rec(vs, vcm[c]); p0 = endpt(bb, j - 1); p1 = endpt(bb, j)
            L.append(round(math.dist(p0, p1), 1) if p0 and p1 else None)
        stats[kind] += 1; lens.append((nm, kind, L))
    else:
        other.append((nm, ops[:2]))
print('one extra segment in source:', dict(stats), 'other patterns:', len(other), other[:5])
mx = max(max(x for x in L if x is not None) for _, _, L in lens) if lens else None
print('extra segment length across wght 250/400/700/900, max =', mx)
print(sorted(lens, key=lambda t: -max(x or 0 for x in t[2]))[:6])
