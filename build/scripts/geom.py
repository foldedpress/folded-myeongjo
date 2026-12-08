"""Outline helpers: flatten, scanlines, transforms on RecordingPen data."""
from fontTools.pens.basePen import BasePen
from fontTools.pens.recordingPen import RecordingPen


class FlattenPen(BasePen):
    def __init__(self, steps=8):
        super().__init__(None)
        self.contours = []
        self.cur = None
        self.steps = steps

    def _moveTo(self, p):
        self.cur = [p]
        self.contours.append(self.cur)

    def _lineTo(self, p):
        self.cur.append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self._getCurrentPoint()
        n = self.steps
        for i in range(1, n + 1):
            t = i / n
            mt = 1 - t
            a, b, c, d = mt ** 3, 3 * mt * mt * t, 3 * mt * t * t, t ** 3
            self.cur.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                             a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))

    def _qCurveToOne(self, p1, p2):
        p0 = self._getCurrentPoint()
        n = self.steps
        for i in range(1, n + 1):
            t = i / n
            mt = 1 - t
            self.cur.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                             mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))

    def _closePath(self):
        pass

    def _endPath(self):
        pass


def record(glyph):
    rp = RecordingPen()
    glyph.draw(rp)
    return rp.value


def replay(value, pen):
    for op, args in value:
        getattr(pen, op)(*args)


def flatten(value, steps=8):
    fp = FlattenPen(steps)
    replay(value, fp)
    return fp.contours


def contours_of(value):
    out, cur = [], []
    for op, args in value:
        cur.append((op, args))
        if op in ('closePath', 'endPath'):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def bounds(value):
    xs, ys = [], []
    for poly in flatten(value, 6):
        for x, y in poly:
            xs.append(x)
            ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def hcross(polys, y):
    xs = []
    for poly in polys:
        n = len(poly)
        for i in range(n):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return sorted(xs)


def vcross(polys, x):
    ys = []
    for poly in polys:
        n = len(poly)
        for i in range(n):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
            if (x1 <= x < x2) or (x2 <= x < x1):
                ys.append(y1 + (x - x1) * (y2 - y1) / (x2 - x1))
    return sorted(ys)


def mapxy(value, fn):
    out = []
    for op, args in value:
        out.append((op, tuple(fn(p) for p in args)))
    return out


def combine(vx, vy):
    """x from vx, y from vy; same structure required."""
    if len(vx) != len(vy):
        return None
    out = []
    for (ox, ax), (oy, ay) in zip(vx, vy):
        if ox != oy or len(ax) != len(ay):
            return None
        out.append((ox, tuple((px[0], py[1]) for px, py in zip(ax, ay))))
    return out


def profiles(value, ys):
    polys = flatten(value, 8)
    left, right = [], []
    for y in ys:
        xs = hcross(polys, y)
        if xs:
            left.append(xs[0])
            right.append(xs[-1])
        else:
            left.append(None)
            right.append(None)
    return left, right
