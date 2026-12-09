# 고정 굵기 판 검수: 글자 수, cmap, calt, 이름, 정렬 구역, 힌트, 가변판과 윤곽 비교
# 사용: python3 -I verify_statics.py <가변판> <기준 cmap OTF> <고정 굵기 OTF...>
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

VF, REF = sys.argv[1], sys.argv[2]
vf = TTFont(VF); ref = TTFont(REF, lazy=True)
ref_cmap = ref.getBestCmap()
for path in sys.argv[3:]:
    f = TTFont(path)
    w = f['OS/2'].usWeightClass
    cm = f.getBestCmap()
    G = f['GSUB'].table
    calt = sorted({i for r in G.FeatureList.FeatureRecord if r.FeatureTag == 'calt' for i in r.Feature.LookupListIndex})
    top = f['CFF '].cff.topDictIndex[0]
    p0 = top.FDArray[0].Private.BlueValues
    gs = f.getGlyphSet(); gv = vf.getGlyphSet(location={'wght': w})
    order = f.getGlyphOrder()
    maxd, hinted = 0, 0
    for i, g in enumerate(order):
        if i % 7:      # 일곱 개에 하나만 견준다
            continue
        a, b = RecordingPen(), RecordingPen(); gs[g].draw(a); gv[g].draw(b)
        A = [pt for _, x in a.value for pt in x]; B = [pt for _, x in b.value for pt in x]
        if len(A) == len(B) and A:
            maxd = max(maxd, max(max(abs(x1 - x2), abs(y1 - y2)) for (x1, y1), (x2, y2) in zip(A, B)))
        cs = top.CharStrings[g]; cs.decompile()
        hinted += any(isinstance(x, str) and 'stem' in x for x in cs.program)
    print(path.split('/')[-1], 'w', w, 'glyphs', len(order), 'cmap==1.200', cm == ref_cmap,
          'calt', [len(G.LookupList.Lookup[i].SubTable) for i in calt], 'name', f['name'].getDebugName(4),
          'Prop blues', p0[:4], 'hinted', f'{hinted}/{len(order[::7])}', 'max diff vs VF', round(maxd, 1), flush=True)
