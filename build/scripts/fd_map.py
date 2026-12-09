# 우리 글리프마다 본명조 원본의 FD 이름과 우리 변환 갈래를 붙인다
# 1.100부터 글리프 순서가 본명조 KR과 같아서(뒤에 '.lat' 대체 글리프만 붙음) 순번으로 원본 FD를 찾는다
import sys, json, collections
from fontTools.ttLib import TTFont
ours_path, sh_path, cls_path, out = sys.argv[1:5]
A = TTFont(ours_path); S = TTFont(sh_path)
sTop = S['CFF '].cff.topDictIndex[0]
fdNames = [fd.FontName.split('-')[-1] for fd in sTop.FDArray]
nS = len(S.getGlyphOrder())
cls = json.load(open(cls_path))
order = A.getGlyphOrder()
idx = {n: i for i, n in enumerate(order)}
res = {}
for i, n in enumerate(order):
    j = idx[n[:-4]] if n.endswith('.lat') else i
    res[n] = [fdNames[sTop.FDSelect[j]] if j < nS else None, cls[n]]
cnt = collections.Counter(tuple(v) for v in res.values())
for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])[:30]: print(k, v)
print('missing', [n for n, v in res.items() if v[0] is None][:10])
json.dump(res, open(out, 'w'))
