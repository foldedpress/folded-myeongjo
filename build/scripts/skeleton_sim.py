# 굵기 차이를 걷어내고 획이 지나가는 길(골격)만 견준다
# 한글 2,350자를 잉크 상자에 맞춰 128x128로 그린 뒤 골격을 뽑고, 두 골격 사이 평균 거리(픽셀)를 잰다
# 사용: python3 -I skeleton_sim.py out.json label=path[@wght] ...   (첫째가 접힌명조, 둘째가 본명조)
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from skimage.morphology import skeletonize
from scipy.ndimage import distance_transform_edt

out = sys.argv[1]
fonts = []
for arg in sys.argv[2:]:
    label, spec = arg.split('=', 1)
    path, _, w = spec.partition('@')
    fonts.append((label, path, int(w) if w else None))
chars = [chr(c) for c in range(0xAC00, 0xD7A4) if len(chr(c).encode('euc_kr')) == 2]
N = 128

def skels(path, wght):
    f = ImageFont.truetype(path, 320, layout_engine=ImageFont.Layout.BASIC)
    if wght: f.set_variation_by_axes([wght])
    S, D = [], []
    for ch in chars:
        im = Image.new('L', (480, 480), 255)
        ImageDraw.Draw(im).text((70, 50), ch, font=f, fill=0)
        bb = ImageOps.invert(im).getbbox()
        g = np.asarray(im.crop(bb).resize((N, N), Image.BILINEAR)) < 128
        sk = skeletonize(g)
        S.append(sk); D.append(distance_transform_edt(~sk))
    return S, D

SK = {}
for label, path, w in fonts:
    SK[label] = skels(path, w); print(label, 'done', flush=True)
labels = [l for l, _, _ in fonts]

def dist(a, b):
    Sa, Da = SK[a]; Sb, Db = SK[b]
    return np.array([(Db[i][Sa[i]].mean() + Da[i][Sb[i]].mean()) / 2 for i in range(len(chars))])

res = {'mean_px': {}, 'closer': {}}
for i, a in enumerate(labels):
    for b in labels[i + 1:]:
        d = dist(a, b); res['mean_px'][f'{a}|{b}'] = round(float(d.mean()), 2)
        print(f'{a:6s} {b:6s} 골격 평균 거리 {d.mean():.2f}px  중앙값 {np.median(d):.2f}px')
ours, base = labels[0], labels[1]
for x in labels[2:]:
    gain = dist(base, x) - dist(ours, x)          # 양수면 접힌명조가 본명조보다 x에 더 가깝다
    top = np.argsort(-gain)[:3]
    res['closer'][x] = {'mean_gain_px': round(float(gain.mean()), 3), 'max_gain_px': round(float(gain.max()), 2),
                        'n_gain_over_1px': int((gain > 1).sum()), 'top': [(chars[i], round(float(gain[i]), 2)) for i in top]}
    print('closer to', x, res['closer'][x])
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
