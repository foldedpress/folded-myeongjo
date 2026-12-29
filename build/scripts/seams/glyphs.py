"""CFF, CFF2 글리프 프로그램을 '윤곽마다 선분 목록'으로 읽고 다시 쓴다. 힌트는 그대로 두고, 선분마다 그때 켜져 있던 hintmask를 달아 둔다.
점은 마스터마다의 좌표를 이어 붙인 튜플이다. 고정 굵기는 (x,y), 가변판은 (x400,y400,x100,y100,x900,y900)."""
from fontTools.cffLib.specializer import programToCommands, generalizeCommands, specializeCommands, commandsToProgram
STEM = ('hstem', 'hstemhm', 'vstem', 'vstemhm')


class Con(list):
    """윤곽 하나. m: 시작점(이동 명령)에 걸린 마스크"""
    __slots__ = ('m',)

    def __init__(self, it=(), m=None):
        super().__init__(it); self.m = m

    def __reduce__(self):
        return (Con, (list(self), self.m))


class Seg:
    __slots__ = ('p', 'm')

    def __init__(self, p, m=None):
        self.p = tuple(p); self.m = m

    line = property(lambda s: len(s.p) == 2)

    def __repr__(self):
        return ('L' if self.line else 'C') + str(self.p)


class Glyph:
    __slots__ = ('pre', 'implied', 'contours', 'k', 'vsindex')

    def copy(s):
        """윤곽만 새로 베낀 것(선분은 바꾸지 않고 갈아 끼우므로 같이 써도 된다)"""
        g = Glyph(); g.pre = s.pre; g.implied = s.implied; g.k = s.k; g.vsindex = s.vsindex
        g.contours = [Con(c, getattr(c, 'm', None)) for c in s.contours]
        return g


def val(a, k):
    """프로그램의 수 하나 → 마스터마다의 값"""
    if isinstance(a, list):                       # [기본, 차이1, 차이2, 1]
        return (a[0],) + tuple(a[0] + d for d in a[1:k])
    return (a,) * k


def add(p, dx, dy, k):
    a, b = val(dx, k), val(dy, k)
    q = list(p)
    for i in range(k):
        q[2*i] += a[i]; q[2*i+1] += b[i]
    return tuple(q)


def read(program, k=1, regions=None):
    g = Glyph(); g.k = k; g.pre = []; g.implied = False; g.contours = []; g.vsindex = None
    cmds = programToCommands(program, regions) if k > 1 else programToCommands(program)
    cur = (0,) * (2*k); mask = None; con = None; start = None; seen = False; want = False; pend = []
    def close():
        nonlocal con
        if con is not None:
            if cur != start:
                con.append(Seg((cur, start), mask))
            if con:
                g.contours.append(con)
        con = None
    for op, args in generalize(cmds):
        if op in STEM:
            g.pre.append((op, args))
        elif op == 'vsindex':
            g.vsindex = args[0]
        elif op in ('hintmask', 'cntrmask'):
            want = op
            if pend:                                # 세로 힌트가 마스크 앞에 그냥 놓인 꼴
                g.pre.append(('vstemhm', pend)); g.implied = True; pend = []
        elif op == '':
            if want:
                assert isinstance(args[0], bytes)
                if want == 'cntrmask':
                    g.pre.append(('cntrmask', args[0]))
                else:
                    mask = args[0]
                want = False
            elif not seen and len(args) % 2 == 1 and len(args) == 1:
                g.pre.append(('', args))           # 폭
            else:
                pend = args
            seen = True
        elif op == 'rmoveto':
            close(); cur = add(cur, args[0], args[1], k); start = cur; con = Con((), mask)
        elif op == 'rlineto':
            n = add(cur, args[0], args[1], k); con.append(Seg((cur, n), mask)); cur = n
        elif op == 'rrcurveto':
            a = add(cur, args[0], args[1], k); b = add(a, args[2], args[3], k); c = add(b, args[4], args[5], k)
            con.append(Seg((cur, a, b, c), mask)); cur = c
        elif op == 'endchar':
            assert not args, args
            close()
        else:
            raise ValueError(op)
    close()
    return g


def generalize(cmds):
    return generalizeCommands(cmds)


def num(a, b, i, k):
    """b-a의 i축을 프로그램의 수로"""
    d = [b[2*j+i] - a[2*j+i] for j in range(k)]
    d = [int(v) if v == int(v) else v for v in d]
    if k == 1 or all(v == d[0] for v in d):
        return d[0]
    return d[:1] + [v - d[0] for v in d[1:]] + [1]


def write(g, cff2=False, maxstack=None):
    k = g.k; out = []
    masks = any(s.m is not None for c in g.contours for s in c)
    if g.vsindex is not None:
        out.append(('vsindex', [g.vsindex]))
    cntr = []
    for op, a in g.pre:
        if op == 'cntrmask':
            cntr.append(a)
        else:
            out.append((op, a))
    for m in cntr:
        out += [('cntrmask', []), ('', [m])]
    cur = (0,) * (2*k); mask = None
    def setmask(m):
        nonlocal mask
        if m is not None and m != mask:
            out.extend([('hintmask', []), ('', [m])]); mask = m
    for c in g.contours:
        setmask(getattr(c, 'm', None) if getattr(c, 'm', None) is not None else c[0].m)
        s = c[0].p[0]; out.append(('rmoveto', [num(cur, s, 0, k), num(cur, s, 1, k)])); cur = s
        for i, q in enumerate(c):
            if i == len(c)-1 and q.line:
                break                                # 닫는 곧은 변은 쓰지 않아도 닫힌다
            setmask(q.m)
            if q.line:
                out.append(('rlineto', [num(cur, q.p[1], 0, k), num(cur, q.p[1], 1, k)]))
            else:
                a = []
                for u, v in zip(q.p, q.p[1:]):
                    a += [num(u, v, 0, k), num(u, v, 1, k)]
                out.append(('rrcurveto', a))
            cur = q.p[-1]
    if not cff2:
        out.append(('endchar', []))
    ms = maxstack or (513 if cff2 else 48)
    out = specializeCommands(out, generalizeFirst=False, preserveTopology=True, maxstack=ms)
    prog = commandsToProgram(out)
    return prog


def xy(p, j=0):
    return p[2*j], p[2*j+1]


def plain(g, j=0):
    """geo.py가 읽는 꼴로"""
    return [[tuple(xy(p, j) for p in s.p) for s in c] for c in g.contours]
