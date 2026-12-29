"""가변판: 마스터에서는 멀쩡한데(떨어져 있거나 겹쳐 있거나) 사이 굵기에서 가는 틈이 벌어지는 부분.
겹쳐 있는 쪽 마스터의 검은 데 안에 혀를 숨겨 두면, 굵기를 옮길 때 혀가 자라면서 틈이 일찍 닫힌다.
살피는 굵기들(axis.stops)에서 가는 틈이 남지 않게 혀의 길이를 고른다. 마스터의 보이는 모양은 그대로다."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from join import *
from seams import seams, prep
from solid import solid, thick
from axis import at
from tongue import frame, fit, rd, Body, bulge

DEEP = (2.5, 3.5, 5, 7, 9, 12, 16, 21, 28, 36)
show = lambda z: max(z['g']) > -.05


def sew(g, P, A, F, c, lo, hi, h):
    """A 변의 [lo,hi](비율)에 마스터 c에서만 깊이 h인 혀를 단다"""
    k = g.k; res = []
    for j in range(k):
        f = F[j]; p0, q0 = xy(A.p[0], j), xy(A.p[1], j); L = math.hypot(q0[0]-p0[0], q0[1]-p0[1])
        on = lambda t: (rd(p0[0]+(q0[0]-p0[0])*t), rd(p0[1]+(q0[1]-p0[1])*t))
        M = p0 if lo == 0 else on(lo); N = q0 if hi == 1 else on(hi)
        if j != c: res.append((M, M, N, N)); continue
        if f is None: return None
        got = fit(P[j], f, lo*L, hi*L, h)
        if got is None: return None
        res.append((M, tuple(map(rd, got[0])), tuple(map(rd, got[1])), N))
    cat = lambda i: tuple(v for r in res for v in r[i]); o = []; cur = A.p[0]
    for z in ([] if lo == 0 else [cat(0)]) + [cat(1), cat(2)] + ([] if hi == 1 else [cat(3)]) + [A.p[1]]:
        if z != cur: o.append(Seg((cur, z), A.m)); cur = z
    return o


def look(g, TS, T):
    """굵기마다 보이는 틈"""
    return {t: [z for z in seams(at(g, t), T=T) if show(z)] for t in TS}


def tuck(g, P, TS, T=3.2, left=None):
    """남은 틈에 혀를 단다. 단 수를 돌려준다"""
    if g.k == 1: return 0
    n = 0; S = look(g, TS, T); base = None; dead = set(); many = lambda S: sum(TS[t]*len(v) for t, v in S.items())
    while True:
        C = [(t, z) for t in TS for z in S[t] if (tuple(round(v) for v in z['mid']), t) not in dead]
        if not C: break
        if base is None: base = {t: solid(at(g, t)) for t in TS}
        t, z = max(C, key=lambda q: (TS[q[0]] >= 1, q[1]['bare'])); x, y = z['a'], z['b']; A, B = g.contours[x[0]][x[1]], g.contours[y[0]][y[1]]
        m = 1 if t < 0 else 2; best = None; total = many(S); body = Body(g.copy())
        for X, U, V in ((x, A, B), (y, B, A)):
            F = [frame(U, V, j) for j in range(g.k)]
            ends = [j for j in ((0, m) if t not in (0, -1, 1) else (0, 1, 2)) if F[j] is not None]
            if not ends: continue
            c = min(ends, key=lambda j: min(F[j]['gap'](F[j]['lo']), F[j]['gap'](F[j]['hi'])))
            # 틈이 놓인 구간을 그 굵기의 변 위 비율로
            a0 = at(g, t)[X[0]][X[1]]; b0 = at(g, t)[(y if X == x else x)[0]][(y if X == x else x)[1]]; L = math.hypot(a0[1][0]-a0[0][0], a0[1][1]-a0[0][1]); ux, uy = (a0[1][0]-a0[0][0])/L, (a0[1][1]-a0[0][1])/L
            s = (b0[1][0]-a0[0][0])*ux+(b0[1][1]-a0[0][1])*uy; r = (b0[0][0]-a0[0][0])*ux+(b0[0][1]-a0[0][1])*uy
            lo = 0 if s <= 1.6 else s/L; hi = 1 if r >= L-1.6 else r/L
            if hi-lo < .02: continue
            for h in DEEP:
                q = sew(g, P, U, F, c, lo, hi, h)
                if not q or len(q) < 2: continue
                b = max(1.2, round(bulge(U, q, body), 1))
                if b > 4 or (best and b >= best[0][0]): continue
                old = g.contours[X[0]][X[1]:X[1]+1]; g.contours[X[0]][X[1]:X[1]+1] = q
                S2 = look(g, TS, T); cost = many(S2)
                if cost < total and (best is None or (b, cost) < best[0]):
                    ok = True
                    for w in TS:
                        e = solid(at(g, w)); add = e.difference(base[w])
                        if thick(add, .8 if w in (-1, 0, 1) else 3.4) or thick(base[w].difference(e), .8): ok = False; break
                    if ok: best = ((b, cost), X, q, S2)
                g.contours[X[0]][X[1]:X[1]+len(q)] = old
                if best and best[0][0] <= 1.2: break
        if best is None:
            dead.add((tuple(round(v) for v in z['mid']), t))
            if left is not None: left.append((t, z))
            continue
        _, X, q, S = best; g.contours[X[0]][X[1]:X[1]+1] = q; n += 1
    return n
