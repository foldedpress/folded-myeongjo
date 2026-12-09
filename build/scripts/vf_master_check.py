# 가변판 마스터 검사: 윤곽 명령 순서가 같은지, 400 마스터가 1.200 Regular와 같은지,
# 100과 900에서 윤곽 방향이 뒤집히거나 속공간이 닫히는 글자가 있는지 본다
# 사용: python3 -I vf_master_check.py <W100> <W400> <W900> <1.200 Regular raw> <결과 json>
import sys, json
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.areaPen import AreaPen

paths = sys.argv[1:4]; ref_path, out = sys.argv[4], sys.argv[5]
fonts = [TTFont(p) for p in paths]; ref = TTFont(ref_path)
gss = [f.getGlyphSet() for f in fonts]; gref = ref.getGlyphSet()
order = fonts[0].getGlyphOrder()
assert all(f.getGlyphOrder() == order for f in fonts)


def contours(rec):
    out, cur = [], []
    for op, args in rec:
        cur.append((op, args))
        if op in ('closePath', 'endPath'):
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def area(con):
    p = AreaPen()
    for op, args in con:
        getattr(p, op)(*args)
    return p.value


res = {'incompatible': [], 'ref_maxdiff': {}, 'flip': {'W100': [], 'W900': []}, 'collapse': {'W100': [], 'W900': []}}
maxd_all = 0
for g in order:
    recs = []
    for gs in gss:
        p = RecordingPen(); gs[g].draw(p); recs.append(p.value)
    sig = [[op for op, _ in r] for r in recs]
    if sig[1] != sig[0] or sig[2] != sig[0]:
        res['incompatible'].append(g); continue
    # 400 마스터와 1.200 Regular: 점 좌표 차이 (구조가 같을 때만)
    pr = RecordingPen(); gref[g].draw(pr)
    pts_a = [pt for _, a in recs[1] for pt in a]; pts_r = [pt for _, a in pr.value for pt in a]
    if len(pts_a) == len(pts_r) and pts_a:
        d = max(max(abs(x1 - x2), abs(y1 - y2)) for (x1, y1), (x2, y2) in zip(pts_a, pts_r))
        if d > 1:
            res['ref_maxdiff'][g] = d
        maxd_all = max(maxd_all, d)
    # 윤곽마다 넓이 부호와 크기
    cs = [contours(r) for r in recs]
    for k, name in ((0, 'W100'), (2, 'W900')):
        for ci, (cm, c4) in enumerate(zip(cs[k], cs[1])):
            a4, am = area(c4), area(cm)
            if abs(a4) < 1:
                continue
            if a4 * am < 0:
                res['flip'][name].append((g, ci, round(a4), round(am)))
            elif abs(am) < 0.15 * abs(a4) and abs(a4) > 400:
                res['collapse'][name].append((g, ci, round(a4), round(am)))
res['ref_maxdiff_all'] = maxd_all
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=0)
print('glyphs', len(order), 'incompatible', len(res['incompatible']), res['incompatible'][:10])
print('W400 vs 1.200 Regular: max point diff', maxd_all, 'glyphs >1 unit', len(res['ref_maxdiff']), list(res['ref_maxdiff'].items())[:8])
for name in ('W100', 'W900'):
    print(name, 'flipped contours', len(res['flip'][name]), 'glyphs', len({x[0] for x in res['flip'][name]}), res['flip'][name][:6])
    print(name, 'collapsed contours', len(res['collapse'][name]), 'glyphs', len({x[0] for x in res['collapse'][name]}), res['collapse'][name][:6])
