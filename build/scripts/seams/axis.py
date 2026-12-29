"""가변판의 굵기 자리. 마스터 순서는 기본(400), 가장 가는 쪽(100), 가장 굵은 쪽(900)"""
from glyphs import plain


def norm(f, w):
    """굵기 w를 가변판 안의 자리(-1~1)로. avar까지 거친다"""
    from fontTools.varLib.models import piecewiseLinearMap
    if 'fvar' not in f: return 0
    x = f['fvar'].axes[0]; t = (w - x.defaultValue) / ((x.maxValue - x.defaultValue) if w >= x.defaultValue else (x.defaultValue - x.minValue))
    return piecewiseLinearMap(t, f['avar'].segments['wght']) if 'avar' in f and f['avar'].segments.get('wght') else t


def stops(f):
    """가변판에서 틈이 없어야 할 굵기들 {자리: 무게}. 100부터 900까지 50마다 보되, 400을 가장 무겁게, 이름 없는 굵기(150, 250…)를 가볍게 친다"""
    return {norm(f, w): 1.6 if w == 400 else 1 if w % 100 == 0 else .5 for w in range(100, 901, 50)}


def at(g, t):
    """자리 t의 윤곽"""
    if g.k == 1 or t == 0: return plain(g, 0)
    j, t = (1, -t) if t < 0 else (2, t)
    if t == 1: return plain(g, j)
    A, B = plain(g, 0), plain(g, j)
    return [[tuple((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(s, r)) for s, r in zip(c, d)] for c, d in zip(A, B)]
