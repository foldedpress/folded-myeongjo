import sys
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
chars = sys.argv[1]
for path in sys.argv[2:]:
    f = TTFont(path); gs = f.getGlyphSet(); cm = f.getBestCmap()
    row = []
    for ch in chars:
        g = cm.get(ord(ch))
        if not g: row.append(f'{ch}:-'); continue
        p = BoundsPen(gs); gs[g].draw(p)
        b = p.bounds
        row.append(f'{ch}:{round(b[1])},{round(b[3])}' if b else f'{ch}:none')
    print(path.split('/')[-1]); print('  ' + '  '.join(row))
