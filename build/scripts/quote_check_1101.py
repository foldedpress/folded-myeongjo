# 따옴표, 괄호, 붙임표가 내려오는지(↓) 한글 높이인지(·)를 HarfBuzz로 본다. '|'는 웹 브라우저처럼 따로 짠 부분
# 사용: python3 -I quote_check_1101.py <OTF> [<OTF> ...]
import sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
def setup(path):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    tt = TTFont(path, lazy=True); order = tt.getGlyphOrder(); G = tt['GSUB'].table
    calt = sorted({i for r in G.FeatureList.FeatureRecord if r.FeatureTag == 'calt' for i in r.Feature.LookupListIndex})
    sub = G.LookupList.Lookup[calt[0]].SubTable[1]
    low = G.LookupList.Lookup[sub.SubstLookupRecord[0].LookupListIndex].SubTable[0]
    return font, {order.index(v) for v in getattr(low, 'ExtSubTable', low).mapping.values()}
def marks(font, lowered, segs):
    out = ''
    for seg in segs:
        buf = hb.Buffer(); buf.add_codepoints([ord(c) for c in seg]); buf.guess_segment_properties()
        hb.shape(font, buf, {})
        out += ''.join(seg[i.cluster] + ('↓' if i.codepoint in lowered else '·') for i in buf.glyph_infos if seg[i.cluster] in '()“”‘’-') + ' | '
    return out
LONG = 'A long English quotation that runs well past fifty characters, yes it does.'
CASES = [
 ('그는 “Letterpress”라고', ['그는 “Letterpress”라고']),
 ('브라우저: 그는 “|Letterpress”|라고', ['그는 “', 'Letterpress”', '라고']),
 ('긴 인용', ['“' + LONG + '”']),
 ('브라우저: 한글 뒤 긴 인용', ['그는 “', LONG + '”', '라고']),
 ('브라우저: It’s don’t', ['It’s don’t']),
 ('그는 ‘don’t’라고', ['그는 ‘don’t’라고']),
 ('브라우저: 그는 ‘|don’t’|라고', ['그는 ‘', 'don’t’', '라고']),
 ('그는 “1987”이라고', ['그는 “1987”이라고']),
 ('“한글” ‘뜻’', ['“한글” ‘뜻’']),
 ('“a” and “b”', ['“a” and “b”']),
 ('단어(Latin) e-mail', ['단어(Latin) e-mail']),
 ('브라우저: 단어(|Latin|) e-mail', ['단어(', 'Latin', ')', ' e-mail']),
 ('dogs’ toys', ['dogs’ toys']),
 ('“Folded Press의 책”', ['“Folded Press의 책”']),
]
for path in sys.argv[1:]:
    font, lowered = setup(path)
    print('=====', path)
    for name, segs in CASES:
        print(f'{name:34s}', marks(font, lowered, segs))
