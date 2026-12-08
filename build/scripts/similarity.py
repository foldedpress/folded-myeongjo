# 한글 2,350자를 글꼴마다 그려 잉크 상자에 맞춰 64x64로 정규화한 뒤 모양 겹침(IoU)을 잰다
# 사용: python3 -I similarity.py out.json label=path[@wght] ...
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

out = sys.argv[1]
fonts = []
for arg in sys.argv[2:]:
    label, spec = arg.split('=', 1)
    path, _, w = spec.partition('@')
    fonts.append((label, path, int(w) if w else None))

chars = [chr(c) for c in range(0xAC00, 0xD7A4) if len(chr(c).encode('euc_kr')) == 2]
assert len(chars) == 2350, len(chars)
N = 64

def masks(path, wght):
    f = ImageFont.truetype(path, 256, layout_engine=ImageFont.Layout.BASIC)
    if wght:
        f.set_variation_by_axes([wght])
    res = np.zeros((len(chars), N * N), dtype=bool); ok = np.zeros(len(chars), dtype=bool)
    for i, ch in enumerate(chars):
        im = Image.new('L', (400, 400), 255)
        ImageDraw.Draw(im).text((60, 40), ch, font=f, fill=0)
        bb = ImageOps.invert(im).getbbox()
        if not bb: continue
        g = im.crop(bb).resize((N, N), Image.BILINEAR)
        res[i] = (np.asarray(g) < 128).ravel(); ok[i] = True
    return res, ok

M = {}; OK = {}
for label, path, w in fonts:
    M[label], OK[label] = masks(path, w)
    print(label, 'rendered', int(OK[label].sum()), flush=True)

labels = [l for l, _, _ in fonts]
def iou(a, b):
    inter = (M[a] & M[b]).sum(1); uni = (M[a] | M[b]).sum(1)
    v = inter / np.maximum(uni, 1)
    return np.where(OK[a] & OK[b], v, np.nan)
pairs = {}
for i, a in enumerate(labels):
    for b in labels[i + 1:]:
        v = iou(a, b); pairs[f'{a}|{b}'] = v
        print(f'{a:6s} {b:6s} mean {np.nanmean(v):.3f}  median {np.nanmedian(v):.3f}')

ours, base = labels[0], labels[1]
report = {'mean': {k: round(float(np.nanmean(v)), 3) for k, v in pairs.items()}, 'excess': {}}
for x in labels[2:]:
    d = iou(ours, x) - iou(base, x)
    top = np.argsort(-np.nan_to_num(d, nan=-9))[:3]
    report['excess'][x] = {'max': round(float(np.nanmax(d)), 3), 'n_over_0.05': int(np.nansum(d > 0.05)),
                           'n_over_0.10': int(np.nansum(d > 0.10)),
                           'top': [(chars[i], round(float(d[i]), 3)) for i in top]}
    print('excess vs', x, report['excess'][x])
json.dump(report, open(out, 'w'), ensure_ascii=False, indent=1)
