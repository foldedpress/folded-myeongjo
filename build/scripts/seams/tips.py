"""끝이 둥근 획의 끊어진 이음매. 예와 엑의 부리처럼 끝이 둥글거나 비스듬한 획에는 ends.py가 찾는 곧은 끝이 없다. 그래서 모양만으로 두 획 사이의
가는 틈(양쪽이 트이고 길이가 LONG 이상)을 찾고, 틈에 닿은 윤곽 토막이 250에서는 이웃 획 속에 묻혀 있었으면 거기 달린 점들을 이웃 획 쪽으로 밀어 넣는다.
밀 점이 없거나 밀면 다른 데 모양이 달라지는 획은 그대로 둔다.
250에서도 닿기만 하거나 떨어져 있던 획(愛, 弟의 점)과 틈이 GAP보다 넓은 획(붉, 쏘)은 본명조가 그린 모양이라 그대로 둔다."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shapely
from shapely.ops import linemerge
from solid import solid, thick
from axis import at

GAP = 2.2       # 이만큼 안으로 떨어진 것만
DEEP = .8       # 250에서 이만큼은 묻혀 있어야 붙어 있던 획으로 친다
STEP = 1.5      # 윤곽을 살피는 간격
MORE = 1.2      # 상대 획 안으로 이만큼 더 들어가게
LONG = 8        # 이보다 짧은 틈은 획 모서리끼리 가까운 것이다


def bez(s, u):
    """선분 s의 u에서 점과 바깥쪽 법선"""
    if len(s) == 2:
        (ax, ay), (bx, by) = s; x, y, dx, dy = ax+(bx-ax)*u, ay+(by-ay)*u, bx-ax, by-ay
    else:
        a, b, c, d = s; v = 1-u; k = (v*v*v, 3*v*v*u, 3*v*u*u, u*u*u); q = (3*v*v, 6*v*u, 3*u*u)
        x, y = (sum(m*p[i] for m, p in zip(k, s)) for i in (0, 1)); dx, dy = (q[0]*(b[i]-a[i])+q[1]*(c[i]-b[i])+q[2]*(d[i]-c[i]) for i in (0, 1))
    L = math.hypot(dx, dy) or 1
    return x, y, dy/L, -dx/L


def size(s): return sum(math.hypot(q[0]-p[0], q[1]-p[1]) for p, q in zip(s, s[1:]))


def gaps(S, P, far=GAP):
    """점과 법선 목록 P에서 바깥쪽 검은 데까지 거리. 묻혀 있으면 0, far 안에 없으면 None"""
    o = []
    for x, y, nx, ny in P:
        if shapely.contains_xy(S, x+nx*.06, y+ny*.06): o.append(0.); continue
        r = shapely.intersection(shapely.linestrings([(x+nx*.05, y+ny*.05), (x+nx*far, y+ny*far)]), S)
        o.append(None if r.is_empty else shapely.distance(r, shapely.points(x, y)))
    return o


def slits(S, T=3.2):
    """두 획 사이의 가는 틈들. 너비 T까지 닫아 보고 새로 메워진 데 가운데 양쪽이 트인 것(한쪽만 트인 것은 획이 갈라지는 안쪽 모서리다)"""
    r = T/2; o = []; E = None
    for z in getattr(d := S.buffer(r, quad_segs=6).buffer(-r-.02, quad_segs=6).difference(S), 'geoms', [d]):
        if z.is_empty or z.area < 3: continue
        q = z.minimum_rotated_rectangle.exterior.coords
        if max(math.dist(q[0], q[1]), math.dist(q[1], q[2])) < LONG: continue
        if E is None: E = S.boundary.buffer(.06)
        b = z.boundary.difference(E); e = [x for x in getattr(b, 'geoms', [b]) if x.length > .25]; m = linemerge(e) if len(e) > 1 else e[0] if e else None
        if m is None or len(getattr(m, 'geoms', [m])) != 1: o.append(z)
    return o


def tips(g, t, t0):
    """가변판 글자 g에서 자리 t(100 쪽)에 벌어진 둥근 끝들 [{'P': 살핀 점과 법선, 'N': 밀 점, 'v': 미는 벡터}]. 좌표는 자리 t의 것"""
    a, b = at(g, t), at(g, t0); A, B = solid(a), solid(b); shapely.prepare(A); shapely.prepare(B); E = B.boundary; o = []
    deep = lambda p, d: shapely.contains_xy(B, p[0], p[1]) and E.distance(shapely.points(p[0], p[1])) >= d
    for ca, cb in zip(a, b):
        Q = []                                    # (선분, 점과 법선, 벌어진 너비)
        for k, (s, r) in enumerate(zip(ca, cb)):
            n = max(2, math.ceil(size(s)/STEP))
            for j in range(n):
                u = (j+.5)/n; Q.append([k, bez(s, u), None, bez(r, u)])
        n = len(Q)
        for q in Q:
            if not shapely.contains_xy(B, q[3][0], q[3][1]) or shapely.contains_xy(A, q[1][0]+q[1][2]*.06, q[1][1]+q[1][3]*.06): continue
            if not deep(q[3], DEEP): continue
            z = gaps(A, [q[1]])[0]
            if z: q[2] = z
        ok = [q[2] is not None for q in Q]
        if not any(ok): continue
        i0 = 0 if all(ok) else next(i for i in range(n) if ok[i] and not ok[i-1] and not ok[i-2]) if any(ok[i] and not ok[i-1] and not ok[i-2] for i in range(n)) else 0
        runs = []; cur = []
        for i in range(i0, i0+n):                 # 한 점쯤 빠져도 이어진 것으로 친다
            if ok[i % n]: cur.append(i)
            elif cur and i-cur[-1] >= 2: runs.append(cur); cur = []
        if cur: runs.append(cur)
        m = len(ca)
        for r in runs:
            if len(r) < 3: continue
            P = [Q[i % n][1] for i in r]; G = [Q[i % n][2] for i in r]; nx, ny = sum(p[2] for p in P), sum(p[3] for p in P); L = math.hypot(nx, ny)
            if L < .5*len(P): continue
            nx, ny = nx/L, ny/L; k1, k2 = Q[r[0] % n][0], Q[r[-1] % n][0]; N = []
            k = k1                                # 토막의 앞쪽 점들: 250에서 묻혀 있는 동안만
            for _ in range(m):
                p = ca[k][0]
                if not deep(cb[k][0], .3) or math.hypot(p[0]-P[0][0], p[1]-P[0][1]) > (14 if k != k1 else 1e9): break
                N.append(p); k = (k-1) % m
            k = (k1+1) % m
            while k != (k2+1) % m:                # 토막 안의 점들
                if deep(cb[k][0], .3): N.append(ca[k][0])
                k = (k+1) % m
            for _ in range(m):                    # 토막의 뒤쪽 점들
                p = ca[k][0]
                if not deep(cb[k][0], .3) or math.hypot(p[0]-P[-1][0], p[1]-P[-1][1]) > (14 if k != (k2+1) % m else 1e9): break
                N.append(p); k = (k+1) % m
            N = list(dict.fromkeys(N))
            if not N: continue
            d = max(w/max(.5, p[2]*nx+p[3]*ny) for w, p in zip(G, P))+MORE
            o.append(dict(P=P, N=N, v=(nx*d, ny*d)))
    return o


def shifted(g, N, v, far=.75):
    """점들 N(가변판에서는 100 마스터의 좌표)을 v만큼 옮긴 새 글자. 점에 달린 손잡이도 함께 옮긴다. 옮긴 점이 없으면 None"""
    j = 0 if g.k == 1 else 1; h = g.copy(); n = 0
    hit = lambda p: any(abs(p[2*j]-x) <= far and abs(p[2*j+1]-y) <= far for x, y in N)
    mv = lambda p: p[:2*j]+(p[2*j]+v[0], p[2*j+1]+v[1])+p[2*j+2:]
    for c in h.contours:
        for i, s in enumerate(c):
            a, b = hit(s.p[0]), hit(s.p[-1])
            if not a and not b: continue
            p = list(s.p)
            if a: p[0] = mv(p[0]); n += 1
            if b: p[-1] = mv(p[-1])
            if len(p) == 4:
                if a: p[1] = mv(p[1])
                if b: p[2] = mv(p[2])
            c[i] = type(s)(p, s.m)
    return h if n else None


def push(g, C, t=-1):
    """모양만으로 찾은 가는 틈 가운데 둥근 끝(tips)이 닿아 있는 것을, 그 끝을 상대 획 안으로 밀어 넣어 닫는다. 닫은 곳의 수. C: 둥근 끝을 돌려주는 함수(틈이 있을 때만 부른다)"""
    if not C: return 0
    S = solid(at(g, t)); done = 0
    if not slits(S): return 0
    C = C()
    for _ in range(8):
        best = None; shapely.prepare(S); sl = slits(S)
        for z in sl:
            Z = z.buffer(.35); shapely.prepare(Z)
            for c in C:
                near = [p for p in c['P'] if shapely.contains_xy(Z, p[0], p[1])]
                if len(near) < 3: continue
                for e in (.75, 1, 1.35):
                    v = (c['v'][0]*e, c['v'][1]*e); h = shifted(g, c['N'], v)
                    if h is None: break
                    H = solid(at(h, t)); shapely.prepare(H)
                    if sum(w is None or w > 0 for w in gaps(H, [(x+v[0], y+v[1], a, b) for x, y, a, b in near])) > max(1, .15*len(near)): continue
                    A, B = H.difference(S), S.difference(H)
                    if thick(B, 1.6) or thick(A, 4.6) or len(slits(H)) >= len(sl): continue
                    cost = A.area-A.intersection(z).area+2*B.area
                    if cost < 400 and (best is None or cost < best[0]): best = cost, h, H
                    break
        if best is None: break
        g.contours = best[1].contours; S = best[2]; done += 1
    return done
