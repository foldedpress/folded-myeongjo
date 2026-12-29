"""끊어진 이음매. 접힌명조의 가장 가는 굵기(100)는 본명조가 그려 둔 가장 가는 굵기(250)보다 더 가늘게 늘인 것이라, 250에서는 겹쳐 있던
획 끝이 몇 단위씩 벌어진 데가 있다(반, 영, 역의 가로획, 록과 장의 꺾인 모서리). 가변판에서 같은 변을 250에서 다시 재어, 거기서 붙어 있던
(3.2단위 안에 있던 것까지) 획 끝만 이음매로 본다. 250에서도 그보다 떨어져 있으면 원래 떨어진 획이고, 부리나 꺾임 돌기처럼 뾰족한 데가 이웃 획에 스치던 것도 이음매가 아니다."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import LineString, Point
from solid import solid
from axis import at, norm

FAR = 10.4      # 이음매로 볼 틈의 한도
THIN = 250      # 본명조의 가장 가는 굵기
JOIN = 3.2      # 250에서 이만큼 안에 있던 획 끝은 붙어 있던 것으로 친다(close_seams의 gapmax와 같다)


def probe(cs, S, x, lo, hi, far=13):
    """변 x의 [lo,hi](비율)에서 바깥쪽 검은 데까지 거리. 이미 묻혀 있으면 0, 멀면 None. patch가 읽는 꼴로"""
    (ax, ay), (bx, by) = cs[x[0]][x[1]]; L = math.hypot(bx-ax, by-ay)
    if L < 3: return None
    ux, uy = (bx-ax)/L, (by-ay)/L; nx, ny = uy, -ux; g = []
    for t in (max(.3, lo*L), min(L-.3, hi*L)):
        px, py = ax+ux*t, ay+uy*t
        if S.covers(Point(px+nx*.06, py+ny*.06)): g.append(0); continue
        r = LineString([(px+nx*.02, py+ny*.02), (px+nx*far, py+ny*far)]).intersection(S)
        if r.is_empty: return None
        g.append(max(0, r.distance(Point(px, py))-.02))
    return dict(a=x, L=L, lo=lo*L, hi=hi*L, g=tuple(g), max=max(g))


def blunt(c, k, least=12, side=.6):
    """윤곽 c의 변 k가 획을 뭉툭하게 자른 끝인지: 길이가 least 이상이고 양옆 선이 둘 다 획 쪽으로 곧게 물러난다"""
    from ends import tang
    (ax, ay), (bx, by) = c[k]; L = math.hypot(bx-ax, by-ay)
    if L < least: return False
    nx, ny = (by-ay)/L, (ax-bx)/L; p, q = tang(c[k-1], True), tang(c[(k+1) % len(c)], False)
    return min(p[0]*nx+p[1]*ny, -q[0]*nx-q[1]*ny) >= side


def torn(g, t, t0):
    """가변판 글자 g에서, 자리 t(100 쪽)에서 벌어진 획 끝 가운데 자리 t0(250)에서는 붙어 있던(JOIN 안) 변들 [(처음 점, 끝 점)]. 좌표는 자리 t의 것"""
    from ends import ends
    a = at(g, t); E = [e for e in ends(a, solid(a), FAR, 0, loose=True) if blunt(a[e['a'][0]], e['a'][1])]
    if not E: return []
    b = at(g, t0); B = solid(b); o = []
    for e in E:
        q = probe(b, B, e['a'], e['lo']/e['L'], e['hi']/e['L'])
        if q and q['max'] <= JOIN: o.append(tuple(a[e['a'][0]][e['a'][1]]))
    return o


def known(J, ax, ay, ux, uy, lo, hi):
    """변 위의 구간 [lo,hi]가 끊어진 이음매 J 가운데 하나에 놓이는지"""
    for (px, py), (qx, qy) in J:
        p = (px-ax)*ux+(py-ay)*uy; q = (qx-ax)*ux+(qy-ay)*uy
        if q-p < 3 or min(q, hi)-max(p, lo) < .6*(hi-lo): continue
        if abs((px-ax)*uy-(py-ay)*ux) < .9 and abs((qx-ax)*uy-(qy-ay)*ux) < .9: return True
    return False
