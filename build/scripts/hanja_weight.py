# 한자 가로획 굵기와 글자 농도(잉크 면적 비율)를 재서, 한자 쪽 세로 굵기 축(wy)을 얼마로 올릴지 정한다
import sys, json, random
sys.path.insert(0, '/home/claude/scripts')
import geom
from fontTools.ttLib import TTFont
from fontTools.pens.areaPen import AreaPen
from PIL import Image, ImageDraw, ImageFont
import numpy as np

VF = '/home/claude/dl/vf/SourceHanSerifKR-VF.otf'
W, SFW, CYH = 910, 0.91, 379.5
cal = json.load(open('/home/claude/work/cal.json'))
vf = TTFont(VF); cmap = vf.getBestCmap()
cache = {}
def gs(w):
    w = round(w * 2) / 2
    if w not in cache: cache[w] = vf.getGlyphSet(location={'wght': w})
    return cache[w]
def area(val):
    p = AreaPen(); geom.replay(val, p); return abs(p.value)
ks_hangul = [c for c in range(0xAC00, 0xD7A4) if len(chr(c).encode('euc_kr')) == 2]
ks_hanja = [c for c in range(0x4E00, 0xA000) if c in cmap and len(chr(c).encode('euc_kr', 'ignore')) == 2]
random.seed(5); SH = random.sample(ks_hangul, 300); SJ = random.sample(ks_hanja, 300)

def cov_vf(cs, w):
    g = gs(w); out = []
    for c in cs:
        n = cmap[c]; out.append(area(geom.record(g[n])) / (g[n].width * 1000))
    return float(np.mean(out))

def cov_font(path, cs):
    f = TTFont(path); g = f.getGlyphSet(); cm = f.getBestCmap(); out = []
    for c in cs:
        n = cm[c]; out.append(area(geom.record(g[n])) / (g[n].width * 1000))
    return float(np.mean(out))

def cov_fw(cs, wx, wy):
    out = []
    for c in cs:
        n = cmap[c]; vx = geom.record(gs(wx)[n]); vy = geom.record(gs(wy)[n])
        val = geom.combine(vx, vy) or vx
        val = geom.mapxy(val, lambda p: (W / 2 + (p[0] - 500) * SFW, CYH + (p[1] - CYH) * SFW))
        out.append(area(val) / (W * 1000))
    return float(np.mean(out))

def hstroke(path, ch, wght=None, size=1000):
    f = ImageFont.truetype(path, size)
    if wght: f.set_variation_by_axes([wght])
    im = Image.new('L', (1400, 1400), 255); ImageDraw.Draw(im).text((200, 100), ch, font=f, fill=0)
    a = np.asarray(im) < 128; cols = np.where(a.any(0))[0]; x = (cols[0] + cols[-1]) // 2
    col = a[:, x]; runs = []; y = 0
    while y < len(col):
        if col[y]:
            y0 = y
            while y < len(col) and col[y]: y += 1
            runs.append(y - y0)
        else: y += 1
    return runs

res = {}
print('Source Han coverage (Hangul / hanja / ratio)')
for w in (400, 700):
    h, j = cov_vf(SH, w), cov_vf(SJ, w); res[f'sh{w}'] = (h, j, j / h)
    print(f'  wght {w}: {h:.4f} / {j:.4f} / {j/h:.3f}')
for s in ('Regular', 'Bold'):
    p = f'/home/claude/work/hint/{s}-1.000.otf'
    h, j = cov_font(p, SH), cov_font(p, SJ); res[s] = (h, j, j / h)
    print(f'  ours {s}: {h:.4f} / {j:.4f} / {j/h:.3f}')
print('horizontal stroke of 一 (units, center column) across wght')
for w in (250, 400, 500, 600, 700, 800, 900):
    print(f'  {w}: 一 {hstroke(VF, "一", w)}  三 {hstroke(VF, "三", w)}  十 {hstroke(VF, "十", w)}')
for s in ('Regular', 'Bold'):
    print(f'  ours {s}: 一 {hstroke(f"/home/claude/product/FoldedMyeongjo-{s}.otf", "一")}  三 {hstroke(f"/home/claude/product/FoldedMyeongjo-{s}.otf", "三")}')
json.dump(res, open('/home/claude/work/hanja_cov.json', 'w'), indent=1)
