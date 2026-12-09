# 가변판에서 뽑은 고정 굵기 글꼴의 정렬 구역(BlueValues, OtherBlues)을 그 글꼴 윤곽에서 다시 재서 넣는다
# fontTools 인스턴서는 CFF2 힌트 사전의 BlueValues 변화량을 앞 값과의 차이로 보지 않고 그대로 더해서,
# 둘째 값부터 몇 단위씩 어긋난다(예: Thin의 기준선 구역이 [-14, -2]로 나와 0이 빠진다)
# 사용: python3 -I fix_static_blues.py <OTF...>
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen

FDS = ['Proportional', 'Alphabetic', 'DingbatsDigits', 'Dingbats', 'Generic', 'Kana', 'Jamo', 'Ideographs', 'Hangul']


def zones(f):
    gs = f.getGlyphSet(); cm = f.getBestCmap()

    def b(ch):
        p = BoundsPen(gs); gs[cm[ord(ch)]].draw(p); return [round(v) for v in p.bounds]
    P = [min(b('O')[1], b('o')[1]), 0, b('x')[3], b('o')[3], b('H')[3], b('O')[3], b('l')[3], b('f')[3]]
    Po = [b('y')[1], b('p')[1]]
    A = [min(b('ｏ')[1], b('Ｏ')[1]), b('ｘ')[1], b('ｘ')[3], b('ｏ')[3], b('Ｈ')[3], b('Ｏ')[3], b('ｂ')[3], b('ｆ')[3]]
    Ao = [b('ｙ')[1], b('ｐ')[1]]
    D = [b('Ⅳ')[1], b('Ⅰ')[1], b('ⅴ')[3], b('ⅴ')[3], b('Ⅰ')[3], b('Ⅰ')[3], b('ⅰ')[3], b('ⅰ')[3]]
    return {'Proportional': (P, Po), 'Alphabetic': (A, Ao), 'DingbatsDigits': (D, None)}


for path in sys.argv[1:]:
    f = TTFont(path)
    top = f['CFF '].cff.topDictIndex[0]
    z = zones(f)
    out = []
    ps = f['CFF '].cff.fontNames[0]
    assert len(top.FDArray) == len(FDS)
    for fd, key in zip(top.FDArray, FDS):          # 묶음 순서는 hint_vf.py의 FDS와 같다
        fd.FontName = f'{ps}-{key}'
        for k in ('StdHW', 'StdVW'):
            v = getattr(fd.Private, k, None)
            if isinstance(v, float):
                setattr(fd.Private, k, round(v))
        if key not in z:
            continue
        bv, ob = z[key]
        for k in ('StdHW', 'StdVW', 'BlueScale', 'BlueShift', 'BlueFuzz'):
            v = getattr(fd.Private, k, None)
            if isinstance(v, float) and k in ('StdHW', 'StdVW'):
                setattr(fd.Private, k, round(v))
        before = list(fd.Private.BlueValues)
        fd.Private.BlueValues = bv
        if ob:
            fd.Private.OtherBlues = ob
        out.append((key, before, bv))
    f.save(path)
    print(path.split('/')[-1], out, flush=True)
