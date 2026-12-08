# 접힌명조의 글리프마다 본명조 가변판의 같은 글자와 윤곽 구조(윤곽 수, 점 수, 선과 곡선 순서)가 같은지 본다
# 사용: python3 -I provenance.py ours_1001.otf names_1000.otf source_vf.otf
import sys, collections
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

ours, names, vf = sys.argv[1:4]
O = TTFont(ours); N = TTFont(names); V = TTFont(vf)
oOrder, nOrder = O.getGlyphOrder(), N.getGlyphOrder()
assert len(oOrder) == len(nOrder)
ncm = N.getBestCmap(); rev = {}
for c, n in sorted(ncm.items()): rev.setdefault(n, c)
vcm = V.getBestCmap()
ogs, vgs = O.getGlyphSet(), V.getGlyphSet()

def sig(gs, g):
    p = RecordingPen(); gs[g].draw(p)
    return tuple((op, len(a)) for op, a in p.value)

def kind(c):
    if c is None: return 'notdef'
    if 0xAC00 <= c <= 0xD7A3: return 'hangul'
    if 0x4E00 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF: return 'hanja'
    if c < 0x250: return 'latin'
    return 'symbol'

tot, same, empty = collections.Counter(), collections.Counter(), collections.Counter()
bad = []
for gid, nm in enumerate(nOrder):
    base = nm.split('.')[0]
    c = rev.get(nm, rev.get(base))
    vg = '.notdef' if nm == '.notdef' else vcm.get(c)
    k = kind(c) + ('-alt' if '.' in nm[1:] else '')
    a = sig(ogs, oOrder[gid]); b = sig(vgs, vg) if vg else None
    if not a and not b:
        empty[k] += 1; continue
    tot[k] += 1
    if a == b: same[k] += 1
    else: bad.append((nm, len(a), len(b) if b else None))
for k in sorted(tot):
    print(f'{k:12s} {same[k]:6d} / {tot[k]:6d}')
print('outline glyphs', sum(tot.values()), 'same', sum(same.values()), 'empty glyphs', sum(empty.values()))
print('mismatch', len(bad), bad[:10])
