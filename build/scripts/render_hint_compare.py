# 힌트 전후를 프리타입으로 작은 크기에 그려 견준다 (회색조, 흑백)
# 사용: python3 -I render_hint_compare.py old.otf new.otf out.png
import sys
from PIL import Image, ImageDraw, ImageFont

old, new, out = sys.argv[1:4]
TEXT = '본문을 짜는 일은 글줄의 리듬을 고르는 일이다. 「漢字」 (Type) 2026'
SIZES = [12, 13, 14, 16]
PAD, GAP = 10, 6
rows = []   # (label, image)

def line(path, size, mono):
    f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)
    w = int(f.getlength(TEXT)) + 4; h = int(size * 1.6)
    im = Image.new('L', (w, h), 255); d = ImageDraw.Draw(im)
    d.fontmode = '1' if mono else 'L'
    d.text((2, int(size * 0.25)), TEXT, font=f, fill=0)
    return im

for mono in (False, True):
    for s in SIZES:
        rows.append((f'{s}px {"흑백" if mono else "회색조"} 1.000', line(old, s, mono)))
        rows.append((f'{s}px {"흑백" if mono else "회색조"} 1.001', line(new, s, mono)))

SCALE = 3
lab = ImageFont.truetype(new, 30, layout_engine=ImageFont.Layout.BASIC)
labw = 330
W = labw + max(im.width for _, im in rows) * SCALE + PAD * 2
H = sum(im.height * SCALE + GAP + 10 for _, im in rows) + PAD * 2
canvas = Image.new('L', (W, H), 255); d = ImageDraw.Draw(canvas)
y = PAD
for k, (label, im) in enumerate(rows):
    if k and k % 2 == 0:
        d.line([(PAD, y), (W - PAD, y)], fill=0, width=2); y += 10
    big = im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST)
    d.text((PAD, y + big.height // 2 - 18), label, font=lab, fill=0)
    canvas.paste(big, (labw, y))
    y += big.height + GAP
canvas = canvas.crop((0, 0, W, y + PAD))
canvas.save(out)
print(out, canvas.size)
