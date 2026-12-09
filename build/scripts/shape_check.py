# 문장부호 높이 규칙 점검: HarfBuzz로 짜서 괄호, 따옴표, 줄표가 한글 높이(기본)인지 로마자 높이(.lat)인지 본다
# 사용: python3 -I shape_check.py font.otf [이름 방식 빌드 결과.otf]
# CID 방식 배포본은 글리프 이름이 cid 번호라서, 같은 순서의 빌드 결과에서 이름을 빌려 온다
import sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
path = sys.argv[1]
names = TTFont(sys.argv[2] if len(sys.argv) > 2 else path).getGlyphOrder()
face = hb.Face(open(path, 'rb').read()); font = hb.Font(face)
MARK = {'parenleft', 'parenright', 'bracketleft', 'bracketright', 'quotedblleft', 'quotedblright', 'uni02BB',
        'quoteright', 'emdash', 'figuredash', 'hyphen'}
def shape(text, calt=True, lang=None):
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    if lang: buf.language = lang
    hb.shape(font, buf, {'calt': calt, 'kern': calt})
    out = []
    for info in buf.glyph_infos:
        n = names[info.codepoint]
        base = n[:-4] if n.endswith('.lat') else n
        if base in MARK:
            out.append('L' if n.endswith('.lat') else 'H')
    return ''.join(out)
CASES = [
    ('“본문”(2026)은 [주석]과', 'HHHHHH'),
    ('(2026년)', 'HH'), ('(그림 3)', 'HH'), ('(漢字)', 'HH'), ('(1987, 1994, 2003)', 'HH'),
    ('(Latin)', 'LL'), ('(Figure 3)', 'LL'), ('(p. 23)', 'LL'), ('(see)', 'LL'), ('(ABC)', 'LL'),
    ('“Folded Press”', 'LL'), ('“접힌명조 2.0”', 'HH'), ('‘흙’ 자', 'HH'), ('don’t', 'L'),
    ('e-mail', 'L'), ('서울-부산', 'H'), ('A-1', 'H'), ('2026-12-09', 'HH'), ('Covid-19', 'L'),
    ('부산 — 서울', 'H'), ('word—word', 'L'), ('(a [b] c)', 'LLLL'),
    ('(국판 148 × 210mm)', 'HH'), ('(Source Han Serif KR)', 'LL'),
    ('“The Folded Press”라고 했다.', 'LL'),
]
bad = 0
for t, want in CASES:
    on, off = shape(t, True), shape(t, False)
    ko, en = shape(t, True, 'ko'), shape(t, True, 'en')
    ok = on == want == ko == en
    bad += not ok
    print(('ok ' if ok else 'BAD'), f'{t!r:28} calt on {on:6} want {want:6} | calt off {off}')
print('failures', bad)
# 언어 지정(한국어, 영어)과 상관없이 같은 글리프와 같은 폭이 나오는지
def adv(text, lang):
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    if lang: buf.language = lang
    hb.shape(font, buf, {})
    return sum(p.x_advance for p in buf.glyph_positions), [i.codepoint for i in buf.glyph_infos]
T = '밤이 깊어지자 “인쇄소” 골목의 셔터(2026년)가 하나씩 — 내려갔다. Folded Press 1,024… 0123456789 e-mail (see p. 3)'
res = {l: adv(T, l) for l in (None, 'ko', 'en', 'ja')}
print('same glyphs and width across languages', len({(w, tuple(g)) for w, g in res.values()}) == 1, {str(l): w for l, (w, g) in res.items()})
