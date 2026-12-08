import sys, os, json, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fontTools.ttLib import TTFont
import geom

vf = TTFont(sys.argv[1])
cmap = vf.getBestCmap()
print('axes', [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in vf['fvar'].axes])
print('instances', [(vf['name'].getDebugName(i.subfamilyNameID), i.coordinates) for i in vf['fvar'].instances])
print('tables', sorted(vf.keys()))

def gname(ch):
    return cmap[ord(ch)]

weights = [250, 300, 350, 400, 450, 500, 550, 600, 650, 700, 800, 900]
cal = {'w': weights, 'V': [], 'H': []}
for w in weights:
    gs = vf.getGlyphSet(location={'wght': w})
    # vertical stem: rightmost contour of 이 and 니
    vs = []
    for ch in '이니디':
        val = geom.record(gs[gname(ch)])
        cs = geom.contours_of(val)
        bb = [geom.bounds(c) for c in cs]
        i = max(range(len(cs)), key=lambda k: bb[k][0])
        b = bb[i]
        polys = geom.flatten(cs[i])
        xs = geom.hcross(polys, (b[1] + b[3]) / 2)
        vs.append(xs[-1] - xs[0] if len(xs) == 2 else xs[1] - xs[0])
    hs = []
    for ch in '으그느':
        val = geom.record(gs[gname(ch)])
        cs = geom.contours_of(val)
        bb = [geom.bounds(c) for c in cs]
        i = min(range(len(cs)), key=lambda k: bb[k][1])
        b = bb[i]
        polys = geom.flatten(cs[i])
        ys = geom.vcross(polys, (b[0] + b[2]) / 2)
        hs.append(ys[-1] - ys[0] if len(ys) == 2 else ys[1] - ys[0])
    cal['V'].append(round(st.mean(vs), 2))
    cal['H'].append(round(st.mean(hs), 2))
    print(w, 'V', [round(v, 1) for v in vs], 'H', [round(h, 1) for h in hs],
          'adv 가', gs[gname('가')].width, 'adv a', gs[gname('a')].width, 'adv H', gs[gname('H')].width)

gs = vf.getGlyphSet(location={'wght': 400})
centers = []
for c in range(0xAC00, 0xD7A4, 7):
    b = geom.bounds(geom.record(gs[cmap[c]]))
    centers.append((b[1] + b[3]) / 2)
cal['cy'] = round(st.median(centers), 1)
print('hangul face center y (median)', cal['cy'])

for ch in '()[]“”‘’.,:;!?「」『』〈〉《》—–…·−~ 0123456789':
    if ord(ch) not in cmap:
        print(repr(ch), 'missing')
        continue
    g = gs[cmap[ord(ch)]]
    b = geom.bounds(geom.record(g))
    if b:
        print(repr(ch), cmap[ord(ch)], 'adv', g.width, 'lsb', round(b[0]), 'rsb', round(g.width - b[2]), 'y', round(b[1]), round(b[3]))
    else:
        print(repr(ch), cmap[ord(ch)], 'adv', g.width, '(empty)')
os2 = vf['OS/2']; hh = vf['hhea']
print('OS/2 typo', os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap, 'win', os2.usWinAscent, os2.usWinDescent,
      'hhea', hh.ascent, hh.descent, hh.lineGap, 'xh', os2.sxHeight, 'cap', os2.sCapHeight)
print('GSUB', sorted({r.FeatureTag for r in vf['GSUB'].table.FeatureList.FeatureRecord}))
json.dump(cal, open('/home/claude/work/cal.json', 'w'))
