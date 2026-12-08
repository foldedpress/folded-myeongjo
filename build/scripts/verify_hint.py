# 1.000(힌트 없음)과 1.001(힌트)을 견줘 윤곽, 폭, cmap, 조판 표가 같은지와 힌트 적용률을 본다
# 사용: python3 -I verify_hint.py old.otf new.otf
import sys, collections
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

old, new = sys.argv[1], sys.argv[2]
A, B = TTFont(old), TTFont(new)
oa, ob = A.getGlyphOrder(), B.getGlyphOrder()
print('glyphs', len(oa), len(ob))
ca, cb = A.getBestCmap(), B.getBestCmap()
ga = {n: i for i, n in enumerate(oa)}; gb = {n: i for i, n in enumerate(ob)}
print('cmap same by gid', len(ca) == len(cb) and all(ga[ca[c]] == gb[cb[c]] for c in ca))
for tag in ['GSUB', 'GPOS', 'GDEF', 'OS/2', 'hhea', 'hmtx', 'cmap', 'maxp']:
    if tag in A.reader.tables or tag in B.reader.tables:
        print(tag, 'bytes same', A.reader[tag] == B.reader[tag])
gsa, gsb = A.getGlyphSet(), B.getGlyphSet()
bad = []
for i in range(len(oa)):
    p, q = RecordingPen(), RecordingPen()
    gsa[oa[i]].draw(p); gsb[ob[i]].draw(q)
    if p.value != q.value or gsa[oa[i]].width != gsb[ob[i]].width:
        bad.append(oa[i])
print('outline or width mismatches', len(bad), bad[:8])

cff = B['CFF '].cff
cff.desubroutinize()
top = cff.topDictIndex[0]
fdn = [fd.FontName.split('-')[-1] for fd in top.FDArray]
tot, hinted = collections.Counter(), collections.Counter()
for i, n in enumerate(ob):
    cs = top.CharStrings[n]; cs.decompile()
    fd = fdn[top.FDSelect[i]]
    ops = {x for x in cs.program if isinstance(x, str)}
    has_outline = bool(ops & {'rmoveto', 'hmoveto', 'vmoveto'})
    if not has_outline: continue
    tot[fd] += 1
    if ops & {'hstem', 'vstem', 'hstemhm', 'vstemhm'}: hinted[fd] += 1
for fd in fdn:
    print(f'  {fd:15s} {hinted[fd]:6d} / {tot[fd]:6d}')
print('total hinted', sum(hinted.values()), '/', sum(tot.values()))
print('version', B['name'].getDebugName(5), top.version, 'ROS', top.ROS)
