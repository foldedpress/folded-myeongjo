"""고치기 전 글꼴과 고친 글꼴을 견준다.   python check.py 전.otf 후.otf [일꾼 수] [굵기값들, 가변판만: 100,400,900,250,650]
글자마다: 너비, 모양(더해진 데와 빠진 데의 두께), 남은 실금(곧은 변끼리, 획 끝과 굽은 획). 글꼴 전체: 표, 이름, 글자 순서, FD 묶음"""
import os, sys, time, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from close_seams import openfont, load, gapmax, nickmax, breaks, root, THIN
from seams import seams
from solid import solid, differ
from ends import ends, patch
from glyphs import plain
from join import far
from axis import norm, at
from fontTools.ttLib import TTFont


def same(a, b): return a.k == b.k and len(a.contours) == len(b.contours) and all(len(c) == len(d) and all(s.p == t.p for s, t in zip(c, d)) for c, d in zip(a.contours, b.contours))


def visible(z): return max(z['g']) > -.05      # 겹치지 않은 변(틈 0 이상). 1단위쯤 얕게 겹친 변은 따로 센다


def tips(cs, S, fd, thin, J=()):
    """획 끝과 마주 본 획 사이의 틈. J: 끊어진 이음매(torn.py). 가장 가는 굵기의 홈은 메울 수 있는 것만 센다(나머지는 획이 갈라지는 본래 모양)"""
    E = ends(cs, S, gapmax(fd), nickmax(fd) if thin else 0, torn=J)
    return [(e['kind'], round(e['L']), (round(e['min'], 1), round(e['max'], 1)), tuple(round(v) for v in e['mid'])) for e in E if e['kind'] == '실금' or patch(cs, S, e)]


def job(a):
    p, q, part, n, W = a; f, vf, top, reg, order = openfont(p); r = []; C = collections.Counter(); wt = f['OS/2'].usWeightClass; mate = p if vf else root(p) if wt < THIN else None
    for i in range(part, len(order), n):
        gn = order[i]; A = load(p, gn); B = load(q, gn)
        if not A.contours:
            if B.contours: r.append((gn, 0, '없던 윤곽'))
            continue
        ch = not same(A, B); C['바뀐 글자'] += ch
        fd = top.FDSelect[i]; J = breaks(openfont(mate)[0], load(mate, gn), fd, W if vf else (wt,)) if mate else {}
        for w in W:
            t = norm(f, w); jt = J.get(t, ()) if vf else next(iter(J.values()), ()); a1 = at(A, t); s0 = seams(a1); b1 = at(B, t) if ch else a1; s1 = seams(b1) if ch else s0
            for k, s in (('전', s0), ('후', s1)):
                v = [z for z in s if visible(z)]
                if v: C[w, k, '실금 있는 글자'] += 1; C[w, k, '실금'] += len(v)
                if len(s) > len(v): C[w, k, '얕게 겹친 곳'] += len(s) - len(v)
            S0 = solid(a1); S1 = solid(b1) if ch else S0; d = differ(S0, S1) if ch else (0, 0, 0, 0); thin = (w if vf else wt) == 100
            e0 = tips(a1, S0, fd, thin, jt); e1 = tips(b1, S1, fd, thin, jt) if ch else e0
            for k, s in (('전', e0), ('후', e1)):
                if s: C[w, k, '획 끝 틈 있는 글자'] += 1; C[w, k, '획 끝 틈'] += len(s)
            r.append((gn, w, tuple(round(x, 2) for x in d), [(z['kind'], round(z['bare']), tuple(round(x, 1) for x in z['g']), tuple(round(x) for x in z['mid'])) for z in s1 if visible(z)], [(round(z['bare']), tuple(round(x, 1) for x in z['g']), tuple(round(x) for x in z['mid'])) for z in s0 if visible(z)], e1, e0))
    return r, C


def main(p, q, workers=6, W=(400,)):
    from multiprocessing import get_context
    t = time.time(); a, b = TTFont(p, lazy=True), TTFont(q, lazy=True); msg = []
    ta, tb = set(a.keys()), set(b.keys())
    if ta != tb: msg.append(('표가 다름', ta ^ tb))
    for x in sorted(ta & tb - {'GlyphOrder'}):
        if a.reader[x] != b.reader[x]: msg.append(('표 내용이 다름', x))
    if a.getGlyphOrder() != b.getGlyphOrder(): msg.append('글자 순서가 다름')
    if a.getBestCmap() != b.getBestCmap(): msg.append('cmap이 다름')
    h0, h1, v0, v1 = a['hmtx'].metrics, b['hmtx'].metrics, a['vmtx'].metrics, b['vmtx'].metrics
    msg.append(('너비가 다른 글자', sum(h0[n][0] != h1[n][0] for n in h0), '높이가 다른 글자', sum(v0[n][0] != v1[n][0] for n in v0), '왼쪽 여백이 다른 글자', sum(h0[n][1] != h1[n][1] for n in h0), '위 여백', sum(v0[n][1] != v1[n][1] for n in v0)))
    N = lambda f: [(r.platformID, r.langID, r.nameID, r.toUnicode()) for r in f['name'].names]
    msg.append(('바뀐 이름', [(x[2], x[3], y[3]) for x, y in zip(N(a), N(b)) if x != y][:4], len(N(a)) == len(N(b))))
    for x in ('hhea', 'vhea', 'head', 'OS/2', 'maxp'):
        u, v = vars(a[x]), vars(b[x]); d = {k: (u[k], v[k]) for k in u if k in v and isinstance(u[k], (int, float)) and u[k] != v[k]}
        if d: msg.append((x, d))
    T0, T1 = openfont(p)[2], openfont(q)[2]
    msg.append(('ROS', getattr(T0, 'ROS', None) == getattr(T1, 'ROS', None), 'FDSelect 같음', list(T0.FDSelect.gidArray) == list(T1.FDSelect.gidArray), 'FD', len(T0.FDArray), len(T1.FDArray)))
    pr = lambda T: [{k: v for k, v in d.Private.rawDict.items() if k != 'Subrs'} for d in T.FDArray]
    msg.append(('힌트 값(Private) 같음', pr(T0) == pr(T1)))
    R = []; C = collections.Counter(); n = workers * 4
    with get_context('spawn').Pool(workers) as pool:
        for r, c in pool.imap_unordered(job, [(p, q, i, n, W) for i in range(n)]): R += r; C.update(c)
    return msg, R, C, time.time() - t


if __name__ == '__main__':
    import pickle
    p, q = sys.argv[1:3]; k = int(sys.argv[3]) if len(sys.argv) > 3 else 6; W = tuple(int(x) for x in sys.argv[4].split(',')) if len(sys.argv) > 4 else (400,)
    msg, R, C, t = main(p, q, k, W); inv = {}
    for c, n in TTFont(p, lazy=True).getBestCmap().items(): inv.setdefault(n, chr(c))
    nm = lambda n: inv.get(n, n)
    print('==', os.path.basename(q), round(t), '초')
    for m in msg: print('  ', m)
    print('  ', {str(x): v for x, v in sorted(C.items(), key=str)})
    D = [r for r in R if len(r) > 3]
    print('   더해진 데 두께 최대', [(nm(r[0]), r[1], r[2]) for r in sorted(D, key=lambda r: -r[2][0])[:5]]); print('   빠진 데 두께 최대', [(nm(r[0]), r[1], r[2]) for r in sorted(D, key=lambda r: -r[2][2])[:5]])
    print('   빠진 데가 1.3보다 두꺼운 글자', len({r[0] for r in D if r[2][2] > 1.3}), '더해진 데가 3.4보다 두꺼운 글자', len({r[0] for r in D if r[2][0] > 3.4})); print('   남은 실금', [(nm(r[0]), r[1], r[3]) for r in D if r[3]][:12]); print('   남은 획 끝 틈', len({r[0] for r in D if r[5]}), [(nm(r[0]), r[1], r[5][0][:3]) for r in D if r[5]][:12])
    out = os.environ.get('OUT')
    if out: pickle.dump((msg, R, C), open(out, 'wb'))
