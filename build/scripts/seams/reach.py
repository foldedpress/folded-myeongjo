"""가변판: 획 끝이 굽은 획이나 비스듬한 획과 마주 보는 부분에 남은 틈. 획 끝의 변을 상대 획 안으로 늘인다(혀).
틈이 있는 마스터에서만 늘이고 나머지 마스터에서는 접어 둔다. 사이 굵기에서만 벌어지는 틈은, 겹쳐 있는 쪽 마스터의 검은 데 안에
깊이 숨겨 둔 혀가 굵기를 옮길 때 자라면서 닫는다. 살피는 굵기들(axis.stops)에서 남은 틈이 가장 적은 것을 고른다."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ends import *
from axis import at
from geo import area2
from glyphs import Seg, xy
from tongue import lerp, MID, ragged
from seams import seams
from solid import solid, thick, width
from torn import FAR, known, probe

DEEP = (1.2, 1.7, 2.4, 3.5, 5, 7, 9, 12, 16, 21, 28)


def sprout(g, x, lo, hi, D):
    """변 x의 [lo,hi]에 다는 혀. D[j]: 마스터 j에서 늘인 두 끝 (P,Q). 없으면 접어 둔다"""
    A = g.contours[x[0]][x[1]]; res = []
    for j in range(g.k):
        p, q = xy(A.p[0], j), xy(A.p[1], j); on = lambda t: (R(p[0]+(q[0]-p[0])*t), R(p[1]+(q[1]-p[1])*t))
        M = p if lo == 0 else on(lo); N = q if hi == 1 else on(hi); P, Q = D.get(j) or (M, N); res.append((M, P, Q, N))
    cat = lambda i: tuple(v for r in res for v in r[i]); o = []; cur = A.p[0]
    for z in ([] if lo == 0 else [cat(0)]) + [cat(1), cat(2)] + ([] if hi == 1 else [cat(3)]) + [A.p[1]]:
        if z != cur: o.append(Seg((cur, z), A.m)); cur = z
    return o


class State:
    """굵기마다의 꼴"""
    def __init__(s, g, TS, T, nick, J, first=None, wedge=0):
        s.wedge = wedge; s.g = g; s.TS = TS; s.T = T; s.nick = nick; s.J = J; s.first = first or {}; s.S = {}; s.C = {}; s.X = {}
    def solid(s, t):
        if t not in s.S: s.S[t] = solid(at(s.g, t))
        return s.S[t]
    def closed(s, t, r=3.6):
        """폭 7단위(2r) 안쪽의 틈과 갈래를 메운 꼴. 혀가 이 밖으로 나가면 혹이다"""
        if (t, r) not in s.C: s.C[t, r] = s.solid(t).buffer(r, join_style='mitre').buffer(-r-.02, join_style='mitre').buffer(.03)
        return s.C[t, r]
    def grown(s, t):
        """처음 모양보다 이미 늘어난 부분"""
        if t not in s.X: s.X[t] = s.solid(t).difference(s.first[t]) if t in s.first else Polygon()
        return s.X[t]
    def gaps(s, t, only=None, cs=None, S=None, more=0):
        return ends(cs or at(s.g, t), S if S is not None else s.solid(t), s.T+more, s.nick if t == -1 else 0, only=only, torn=s.J.get(t, ()), wedge=s.wedge if s.TS.get(t, 0) >= 1 else 0)
    def pairs(s, t):
        """곧은 변끼리의 남은 틈을 ends와 같은 꼴로. 두 변 가운데 어느 쪽을 늘여도 되므로 짝(b)을 함께 준다"""
        cs = at(s.g, t); o = []
        for z in seams(cs, T=s.T):
            if max(z['g']) <= -.05: continue
            two = []
            for u, v in (('a', 'b'), ('b', 'a')):
                (ax, ay), (bx, by) = cs[z[u][0]][z[u][1]]; (cx, cy), (dx, dy) = cs[z[v][0]][z[v][1]]; L = math.hypot(bx-ax, by-ay); ux, uy = (bx-ax)/L, (by-ay)/L; p, q = (dx-ax)*ux+(dy-ay)*uy, (cx-ax)*ux+(cy-ay)*uy
                two.append(dict(a=z[u], L=L, lo=0 if p <= 1.6 else p, hi=L if q >= L-1.6 else q, max=max(z['g']), kind=z['kind'], mid=z['mid']))
            two[0]['b'] = two[1]; o.append(two[0])
        return o


def local(cs, b, r=6):
    """네모 b 둘레의 곧은 변들"""
    o = set()
    for i, c in enumerate(cs):
        for k, s in enumerate(c):
            if len(s) == 2 and min(s[0][0], s[1][0]) < b[2]+r and max(s[0][0], s[1][0]) > b[0]-r and min(s[0][1], s[1][1]) < b[3]+r and max(s[0][1], s[1][1]) > b[1]-r: o.add((i, k))
    return o


def inward(r, old, w):
    """혀 때문에 변이 안으로 파이는 깊이(반올림 탓의 0.5단위쯤은 늘 있다). 혀가 뒤집히면 99"""
    p, q = lerp(old.p[0], w), lerp(old.p[1], w); L = math.hypot(q[0]-p[0], q[1]-p[1])
    if L < 1: return 0
    ux, uy = (q[0]-p[0])/L, (q[1]-p[1])/L; d = [(x-p[0])*uy-(y-p[1])*ux for x, y in r]
    return 99 if area2(r) < -.6 and max(d) > .8 else max(0, -min(d))


def ahead(S, p, q, lo, hi, far):
    """변 pq의 [lo,hi](비율)에서 곧장 나아가 상대 획에 닿기까지의 흰 부분"""
    L = math.hypot(q[0]-p[0], q[1]-p[1])
    if L*(hi-lo) < 2: return Polygon()
    ux, uy = (q[0]-p[0])/L, (q[1]-p[1])/L
    return front(S, lambda t, d: (p[0]+ux*t+uy*d, p[1]+uy*t-ux*d), lo*L, hi*L, far).buffer(.3)


def slide(c, k, j):
    """앞서 단 혀가 이 마스터에서는 접혀 있어 획 끝이 두 토막으로 나뉜 것을, 접힌 토막의 너비를 0으로 줄여 한 토막으로 만든다. 이 마스터의 꼴은 그대로다"""
    n = len(c); x = c[k]; p, q = xy(x.p[0], j), xy(x.p[1], j); L = math.hypot(q[0]-p[0], q[1]-p[1]); done = False
    if n < 7 or L < 1: return False
    put = lambda s, i, v: setattr(s, 'p', tuple(z[:2*j]+v+z[2*j+2:] if u == i % len(s.p) else z for u, z in enumerate(s.p)))
    for d in (-1, 1):
        a, b, e = (c[(k+d*u) % n] for u in (1, 2, 3))                # 접힌 혀: 길이 0, 짧은 토막, 길이 0
        if any(len(s.p) != 2 for s in (a, b, e)) or any(xy(s.p[0], j) != xy(s.p[1], j) for s in (a, e)): continue
        M, N = (xy(b.p[0], j), xy(b.p[1], j)) if d < 0 else (xy(b.p[1], j), xy(b.p[0], j)); w = math.hypot(M[0]-N[0], M[1]-N[1])
        if not 0 < w <= 8 or abs((M[0]-p[0])*(q[1]-p[1])-(M[1]-p[1])*(q[0]-p[0]))/L > .8 or ((M[0]-N[0])*(q[0]-p[0])+(M[1]-N[1])*(q[1]-p[1]))*d <= 0: continue
        for s, i in ((b, -1), (a, 0), (a, -1), (x, 0)) if d < 0 else ((b, 0), (a, -1), (a, 0), (x, -1)): put(s, i, tuple(M))
        done = True
    return done


def reach(g, TS, T=3.2, nick=0, J={}, left=None, most=5.6, first=None, cap=6.4, wedge=0, lump=4.6):
    """남은 획 끝 틈마다 혀를 단다. 단 수를 돌려준다. T: 메울 틈, nick: 가장 가는 굵기(자리 -1)에서 메울 홈, J: 끊어진 이음매 {자리: 변들}(torn.py), most: 한 번에 늘일 두께, first: 굵기마다의 처음 꼴, cap: 처음 꼴보다 늘어날 두께, wedge: 이름 붙은 굵기에서 메울 쐐기 틈, lump: 다른 굵기에서 획 끝이 길어져도 되는 길이"""
    if g.k == 1: return 0
    st = State(g, TS, T, nick, J, first, wedge); n = 0; dead = set(); G = {t: st.gaps(t)+st.pairs(t) for t in TS}; key = lambda t, e: (t, tuple(R(v/2) for v in e['mid'])); W = tuple(dict.fromkeys(tuple(TS)+MID)); MS = ((0, 0), (1, -1), (2, 1))
    val = lambda q: sum(1 if z['max'] <= T or z['kind'] in ('홈', '쐐기') or z.get('torn') else .5 for z in q)
    imp = TS.get; touch = lambda a, only: sum(max(z['g']) > -.05 for z in seams(a, T=T, only=only))      # 이웃 변과 맞닿기만 한 변
    tot = lambda G: sum(imp(t)*val(G[t]) for t in TS)
    for w, j in ((-1, 1), (0, 0), (1, 2)):                           # 획 끝이 앞서 단 혀 때문에 나뉘어 있으면 먼저 하나로
        for e in G.get(w, ()):
            keep = [list(c) for c in g.contours]; i, k = e['a']; c = g.contours[i]; c[:] = [Seg(s.p, s.m) for s in c]
            if not slide(c, k, j): c[:] = keep[i]; continue
            s2 = State(g, TS, T, nick, J, first, wedge); G2 = {t: s2.gaps(t)+s2.pairs(t) for t in TS}
            if tot(G2) > tot(G)+.05: c[:] = keep[i]; continue
            st = s2; G = G2
    while n < 60:
        L = [(t, e) for t in TS for e in G[t] if key(t, e) not in dead]
        if not L: break
        t, e = max(L, key=lambda q: (q[0] in (-1, 0, 1), imp(q[0]) >= 1, q[1]['L'])); m = 1 if t < 0 else 2; best = None
        for e in (e, e['b']) if 'b' in e else (e,):
            x = e['a']; old = g.contours[x[0]][x[1]]; near = {}; base = {}; rim = nick+.4 if nick else T+.4
            if J.get(-1):                                            # 끊어진 이음매면 100 쪽에서 그만큼 더 늘일 수 있게
                (ax, ay), (bx, by) = at(g, -1)[x[0]][x[1]]; l = math.hypot(bx-ax, by-ay)
                if l > 3 and known(J[-1], ax, ay, (bx-ax)/l, (by-ay)/l, 0, l): rim = FAR+.4
            wall = lambda w: max(rim, wedge+.4) if w == -1 else max(T, wedge)+.4; fade = lambda w, z: max(z, -w*rim)      # 100에서 늘인 두께는 400까지 고르게 줄어든다
            for w in TS:
                a = at(g, w); s = a[x[0]][x[1]]; near[w] = (min(p[0] for p in s), min(p[1] for p in s), max(p[0] for p in s), max(p[1] for p in s)); base[w] = imp(w)*(val(st.gaps(w, local(a, near[w]), more=1.2))+touch(a, {x}))
            for lo, hi in dict.fromkeys(((0, 1), (e['lo']/e['L'], e['hi']/e['L']))):      # 되도록 획 끝 전체를, 안 되면 드러난 부분만 늘인다
                full = lo == 0 and hi == 1; E = {}; rag = {}
                for j, w in MS:
                    q = probe(at(g, w), st.solid(w), x, lo, hi)
                    if q and w == t: q['max'] = max(q['max'], e['max'])      # 틈은 가운데가 가장 넓을 수도 있다
                    if q and q['max'] <= wall(w): E[j] = q
                for w in TS:
                    p, q = lerp(old.p[0], w), lerp(old.p[1], w); on = lambda t: (p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t); rag[w] = imp(w)*ragged(st.solid(w), on(lo), on(hi), T)
                cs = [j for j in ((0, m) if t not in (-1, 0, 1) else ({0: 0, -1: 1, 1: 2}[t],)) if j in E]; side = {}
                for j, w in MS:                                      # 다른 마스터에도 틈이 있으면 거기서도 닫는다
                    if j in E and j not in cs and any(x in (q['a'], q.get('b', q)['a']) for q in (G[w] if w in G else ())):
                        q = patch(at(g, w), st.solid(w), E[j])
                        if q: side[j] = q[1], q[2]
                for c in cs:
                    w0 = (0, -1, 1)[c]; a0 = at(g, w0)
                    for d in DEEP:
                        q = patch(a0, st.solid(w0), E[c], (d,))
                        if not q: continue
                        segs = sprout(g, x, lo, hi, {**side, c: (q[1], q[2])})
                        if len(segs) < 2: continue
                        bad = False; b = 0; P = {}
                        for w in W:
                            r = [lerp(old.p[0], w)]+[lerp(s.p[1], w) for s in segs]
                            if inward(r, old, w) > .8: bad = True; break
                            if area2(r) < .5: continue
                            r = Polygon(r)
                            if not r.is_valid: r = r.buffer(0)
                            P[w] = r; v = r.difference(st.solid(w))
                            if v.area < 1: continue
                            if thick(v, wall(w) if w in (-1, 0, 1) else fade(w, most)): bad = True; break
                            if w not in (-1, 0, 1) and not st.grown(w).is_empty and thick(v.union(st.grown(w).intersection(r.buffer(cap))), fade(w, cap)): bad = True; break
                            v = v.difference(st.closed(w, max(3.6, round(.7-w*E[1]['max']/2, 1)) if 1 in E else 3.6))
                            if v.area > 1.5 and w < 0 and rim > FAR: v = v.difference(ahead(st.solid(w), lerp(old.p[0], w), lerp(old.p[1], w), lo, hi, FAR+1))      # 끊어진 이음매는 획 끝 바로 앞까지
                            if v.area > 1.5: b = max(b, width(v))
                            if b > (lump if full else 1.6): bad = True; break
                        if bad: continue
                        g.contours[x[0]][x[1]:x[1]+1] = segs; cost = 0; i = 0 if lo == 0 else 1
                        for w in TS:
                            a = at(g, w); S = st.solid(w).union(P[w]) if w in P else st.solid(w); cost += imp(w)*(val(st.gaps(w, local(a, near[w]), a, S, 1.2))+ragged(S, lerp(segs[i].p[1], w), lerp(segs[i+1].p[1], w), T, 1.2))-base[w]-rag[w]
                            cost += imp(w)*touch(a, {(x[0], x[1]+u) for u in range(len(segs))})
                        g.contours[x[0]][x[1]:x[1]+len(segs)] = [old]; r = (round(cost, 1), round(max(1.2, b/3 if full else b), 1), d)
                        if cost < 0 and (best is None or r < best[0]): best = r, segs, x
                    if best and best[0][0] <= -sum(base.values())-sum(rag.values()): break
                if best and best[0][0] <= -sum(base.values()): break
        if best is None:
            dead.add(key(t, e))
            if left is not None: left.append((t, e))
            continue
        x = best[2]; g.contours[x[0]][x[1]:x[1]+1] = best[1]; n += 1; st = State(g, TS, T, nick, J, first, wedge); G = {w: st.gaps(w)+st.pairs(w) for w in TS}
    return n
