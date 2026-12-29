"""접힌명조의 실금을 메운다.

    python close_seams.py 들어온글꼴.otf 나갈글꼴.otf 1.301 [일꾼 수]

실금: 획을 조각으로 나누어 그린 글자에서 조각과 조각이 맞닿기만 하고 겹치지 않은 부분. 크게 찍으면 흰 줄로 보인다.
 1. 맞닿은 두 변을 지우고 두 조각을 한 윤곽으로 잇는다(join.py). 가변판은 세 마스터에서 모두 맞닿은 변만 잇는다.
 2. 고정 굵기는 겹친 조각까지 한 덩어리로 합친다(merge.py). 획 끝이 굽은 획이나 비스듬한 획에 거의 닿은 채 벌어진 틈은
    획 끝을 상대 획 안까지 늘여 다시 합친다(ends.py, fill.py). 가장 가는 굵기는 획이 꺾이는 안쪽의 작은 홈까지 메운다.
    쉼, 윔, 웽의 세로획 끝이 받침에 한쪽만 닿거나 닿을 듯 다가선 채 다른 쪽이 길게 벌어진 가는 쐐기 틈은 맨 끝에 메운다.
    100과 200은 본명조의 가장 가는 굵기(250)보다 가늘게 늘이느라 끊어진 이음매를 가변판에서 찾아 함께 메운다(torn.py, 끝이 둥근 획은 tips.py).
    그래서 두 굵기를 고칠 때는 static 폴더의 바로 위에 같은 판의 FoldedMyeongjo[wght].otf가 있어야 한다.
 3. 가변판은 굵기에 따라 붙었다 겹쳤다 하는 변을 골라, 한쪽을 이웃 조각 안으로 몇 단위 밀어 넣는다(tongue.py).
    마스터에서는 멀쩡한데 200, 300, 500처럼 사이 굵기에서 벌어지는 틈도 같은 방법으로 닫는다(between.py).
    끝으로 남은 틈과 끊어진 이음매를 찾아 획 끝을 늘인다(reach.py). 틈은 100부터 900까지 50마다 살핀다.
    쐐기 틈은 이름 붙은 굵기에 있을 때만 메우고, 그 때문에 이름 붙은 다른 굵기에 새 틈이 벌어지면 되돌린다.
너비, 이름, CID 묶음, 피처, 코드 페이지는 건드리지 않는다. 힌트는 선분마다 원래 마스크를 물려준다."""
import os, sys, time, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fontTools.ttLib import TTFont
from fontTools.cffLib.transforms import desubroutinizeCharString
from shapely.geometry import Polygon
from glyphs import read, write, plain
from join import mend, masters
from merge import merge, STAT
from tongue import lick
from between import tuck
from ends import ends
from fill import fill
from reach import reach
from torn import torn, THIN
from tips import tips, push
from axis import at, norm, stops as weights
from seams import seams
from solid import solid


def gapmax(fd):
    """메울 틈의 너비. 로마자와 숫자(0~2)는 글자 사이 간격을 건드리지 않게 좁게 잡는다"""
    return 1.6 if fd <= 2 else 3.2


def nickmax(fd):
    """가장 가는 굵기(100)에서 메울 획 끝 홈의 너비. ㄱ, ㅈ, ㅋ의 가로획 끝이나 ㅁ의 세로획 끝이 이웃 획에 덜 묻혀 안쪽 모서리가 세모로 팬다"""
    return 0 if fd <= 2 else 5.2


def wedgemax(fd):
    """메울 쐐기 틈의 너비. 쉼, 윔의 세로획 끝처럼 상대 획에 한쪽만 닿거나 닿을 듯 다가서고 다른 쪽이 길게 벌어진 틈"""
    return 0 if fd <= 2 else 8


def breaks(f, g, fd, W):
    """가변판 글자 g의 끊어진 이음매 {자리: 변들}. W 가운데 본명조의 가장 가는 굵기(250)보다 가는 굵기마다(torn.py)"""
    return {norm(f, w): torn(g, norm(f, w), norm(f, THIN)) if fd > 2 else [] for w in W if w < THIN}


def beaks(f, g, fd, w):
    """가변판 글자 g의 끊어진 이음매 가운데 끝이 둥근 것들. 굵기 w의 좌표로(tips.py)"""
    return tips(g, norm(f, w), norm(f, THIN)) if fd > 2 and w < THIN else []


def bare(cs, T):
    """맞닿기만 하고 겹치지 않은 변의 수"""
    return sum(max(z['g']) > -.05 for z in seams(cs, T=T))


def specks(S, wide=6):
    """획 사이에 갇힌 작은 흰 구멍의 수"""
    return sum(Polygon(r).area >= 1 and Polygon(r).buffer(-wide/2).is_empty for p in getattr(S, 'geoms', [S]) if p.geom_type == 'Polygon' for r in p.interiors)


def wedges(g, fd, stops, J, first):
    """가변판 글자의 쐐기 틈을 메운다. 먼저 어느 굵기에서도 다른 틈이 새로 벌어지지 않는 길을 찾는다. 없으면 획 끝이 조금 더 길어지는 것을 받아들이고,
    이름 없는 굵기 한두 곳에서만 틈이 새로 벌어지는 길을 찾는다. 그래도 없거나 틈이 덜 메워져 작은 흰 구멍으로 갇히면 손대지 않고 둔다"""
    if fd <= 2: return 0
    T = gapmax(fd); named = [i >= 1 for i in stops.values()]
    wide = lambda q: [sum(e['kind'] == '쐐기' for e in ends(at(q, w), None, T, wedge=wedgemax(fd))) for w in stops]
    gaps = lambda q: [len(ends(at(q, w), None, T))+bare(at(q, w), T) for w in stops]
    only = lambda r: sum(k for k, n in zip(r, named) if n); every = lambda r: sum(k if n else k/2 for k, n in zip(r, named))
    W = wide(g); G = None
    if not only(W): return 0
    for lump in (4.6, 5.6):
        h = g.copy(); k = reach(h, stops, T, nickmax(fd) if -1 in J else 0, J, first=first, cap=9.6, wedge=wedgemax(fd), lump=lump)
        if not k: continue
        V = wide(h); G = G or gaps(g); more = [n for x, y, n in zip(G, gaps(h), named) if y > x]
        if only(V) >= only(W) or any(more): continue
        if lump == 4.6 and (every(V) >= every(W) or more) or len(more) > 2: continue
        if any(specks(solid(at(h, w))) > specks(solid(at(g, w))) for w in stops): continue
        g.contours = h.contours; return k
    return 0


def cure(g, fd, stops={}, J={}, K=None):
    """글자 하나를 고친다. (이은 곳, 합쳤는지, 늘인 곳). stops: 가변판에서 틈이 없어야 할 굵기들(axis.stops),
    J: 끊어진 이음매 {자리: 변들}(breaks), K: 그 가운데 끝이 둥근 것들을 돌려주는 함수(beaks). 250보다 가는 굵기에만 있다"""
    T = gapmax(fd); nick = nickmax(fd) if -1 in J else 0
    if g.k == 1:
        m = mend(g, T); u = merge(g)
        for _ in range(4):                       # 합치고 나서 드러난 가는 홈까지
            if u is None: raise ValueError('합치기 못 함')
            r = mend(g, T); m += r
            if not r: break
            u = merge(g) or u
        t = fill(g, T, nick, *J.values())        # 굽은 획과 마주 보는 획 끝, 끊어진 이음매
        if t and bare(plain(g), T): m += mend(g, T); merge(g)      # 늘인 획 끝 옆에 드러난 짧은 홈
        k = push(g, K, 0)                        # 둥근 획 끝
        if k: merge(g); t += k+fill(g, T, nick, *J.values())
        k = fill(g, T, nick, *J.values(), wedge=wedgemax(fd)); t += k      # 한쪽만 닿은 쐐기 틈
        if k and bare(plain(g), T): m += mend(g, T); merge(g)
        return m, int(bool(u or t)), t
    P = masters(g); m = mend(g, T); t = 0; first = {w: solid(at(g, w)) for w in stops}
    for _ in range(4):
        z = lick(g, P, T, TS=stops); t += z
        if not z: break
    if stops:
        t += tuck(g, P, stops, T)                # 사이 굵기에서만 벌어지는 틈
        t += reach(g, stops, T, nick, J, first=first)      # 굽은 획과 마주 보는 획 끝, 끊어진 이음매
        k = push(g, K)                           # 둥근 획 끝
        if k: t += k+reach(g, stops, T, nick, J, first=first)
        t += wedges(g, fd, stops, J, first)      # 한쪽만 닿은 쐐기 틈
    return m, 0, t


_f = {}
def openfont(path):
    if path not in _f:
        f = TTFont(path, lazy=True); vf = 'CFF2' in f; top = f['CFF2' if vf else 'CFF '].cff.topDictIndex[0]
        reg = None
        if vf:
            vs = top.VarStore.otVarStore; reg = lambda i: len(vs.VarData[i].VarRegionIndex)
        _f[path] = f, vf, top, reg, f.getGlyphOrder()
    return _f[path]


def load(path, n):
    f, vf, top, reg, order = openfont(path); c = top.CharStrings[n]; desubroutinizeCharString(c)
    return read(c.program, 3 if vf else 1, reg)


LIGHT = 100, 150, 200      # 본명조의 가장 가는 굵기보다 가는, 살필 굵기


def root(path):
    """고정 굵기 글꼴과 같은 판의 가변판(static 폴더의 바로 위)"""
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(path))), 'FoldedMyeongjo[wght].otf')


def box(g):
    from fontTools.misc.bezierTools import calcCubicBounds
    xs = []; ys = []
    for c in plain(g):
        for s in c:
            if len(s) == 2: b = (min(s[0][0], s[1][0]), min(s[0][1], s[1][1]), max(s[0][0], s[1][0]), max(s[0][1], s[1][1]))
            else: b = calcCubicBounds(*s)
            xs += [b[0], b[2]]; ys += [b[1], b[3]]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def job(a):
    path, part, n = a; f, vf, top, reg, order = openfont(path); out = {}; C = collections.Counter(); bad = []
    for k in STAT: STAT[k] = 0
    stops = weights(f) if vf else {}; wt = f['OS/2'].usWeightClass; mate = path if vf else root(path) if wt < THIN else None
    for i in range(part, len(order), n):
        gn = order[i]; g = load(path, gn)
        if not g.contours: continue
        b0 = box(g)
        fd = top.FDSelect[i]
        try:
            v = load(mate, gn) if mate else None; mf = openfont(mate)[0] if mate else None
            m, u, t = cure(g, fd, stops, breaks(mf, v, fd, LIGHT if vf else (wt,)) if mate else {}, (lambda: beaks(mf, v, fd, 100 if vf else wt)) if mate else None)
        except Exception as e: bad.append((gn, repr(e)[:90])); continue
        if m or u or t:
            C['고친 글자'] += 1; C['이은 곳'] += m; C['합친 글자'] += u; C['밀어 넣은 곳'] += t
            out[gn] = write(g, cff2=vf), b0, box(g)
    C.update(STAT)
    return out, C, bad


def main(src, dst, ver, workers=6):
    from multiprocessing import get_context
    import cffsubr
    t = time.time(); O = {}; C = collections.Counter(); B = []; n = workers * 4
    with get_context('spawn').Pool(workers) as p:
        for o, c, b in p.imap_unordered(job, [(src, i, n) for i in range(n)]): O.update(o); C.update(c); B += b
    print(os.path.basename(dst), round(time.time() - t), '초', dict(C), '못 한 글자', B, flush=True)
    if B: sys.exit(1)
    f = TTFont(src); vf = 'CFF2' in f; top = f['CFF2' if vf else 'CFF '].cff.topDictIndex[0]; cs = top.CharStrings
    h = f['hmtx'].metrics; v = f['vmtx'].metrics; vo = f['VORG'] if 'VORG' in f else None; moved = 0
    for gn, (prog, b0, b1) in O.items():
        c = cs[gn]; c.program = prog; c.bytecode = None
        dx, dy = round(b1[0]) - round(b0[0]), round(b1[3]) - round(b0[3])      # 왼쪽 여백과 위 여백은 윤곽을 따라간다
        if dx or dy:
            moved += 1; h[gn] = h[gn][0], h[gn][1] + dx; v[gn] = v[gn][0], v[gn][1] - dy
    for r in f['name'].names:
        if r.nameID in (3, 5): r.string = r.toUnicode().replace(OLD, ver)
    f['head'].fontRevision = float(ver)
    if not vf: top.version = ver
    cffsubr.subroutinize(f); f.save(dst)
    if vf and dst.endswith('.otf'):
        w = TTFont(dst); w.flavor = 'woff2'; w.save(dst[:-4] + '.woff2')
    print(os.path.basename(dst), '저장', round(time.time() - t), '초, 여백이 달라진 글자', moved, '크기', os.path.getsize(src), '→', os.path.getsize(dst), flush=True)


OLD = '1.300'
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 6)
