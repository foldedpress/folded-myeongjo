# 우리 글리프마다 본명조 원본의 FD 이름과 우리 변환 갈래(han, fw, lat)를 붙인다
import sys, json, collections
from fontTools.ttLib import TTFont
ours_path, sh_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
A = TTFont(ours_path); S = TTFont(sh_path)
sTop = S['CFF '].cff.topDictIndex[0]
sOrder = S.getGlyphOrder(); sGid = {n: i for i, n in enumerate(sOrder)}
sCmap = S.getBestCmap(); sHmtx = S['hmtx']
fdNames = [fd.FontName.split('-')[-1] for fd in sTop.FDArray]
aCmap = A.getBestCmap(); rev = {}
for c, n in aCmap.items(): rev.setdefault(n, c)
def info(c):
    sg = sCmap.get(c)
    if sg is None: return None, None
    fd = fdNames[sTop.FDSelect[sGid[sg]]]
    adv = sHmtx[sg][0]
    if 0xAC00 <= c <= 0xD7A3: cls = 'han'
    elif (0x4E00 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF) or adv >= 900: cls = 'fw'
    else: cls = 'lat'
    return fd, cls
res = {}
for n in A.getGlyphOrder():
    base = n.split('.')[0] if n != '.notdef' else n
    c = rev.get(n) if n in rev else rev.get(base)
    if n == '.notdef': res[n] = ['Proportional', 'lat']; continue
    fd, cls = info(c) if c is not None else (None, None)
    res[n] = [fd, cls]
missing = [n for n, v in res.items() if v[0] is None]
cnt = collections.Counter(tuple(v) for v in res.values())
for k, v in sorted(cnt.items(), key=lambda kv: -kv[1]): print(k, v)
print('missing', len(missing), missing[:10])
json.dump(res, open(out, 'w'))
