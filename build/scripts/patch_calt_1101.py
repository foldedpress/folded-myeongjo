# 접힌명조 1.101: 닫는 따옴표의 문맥 대체(calt) 규칙만 고치고 판 번호를 올린다. 윤곽과 힌트(CFF)는 건드리지 않는다.
# 사용: python3 -I patch_calt_1101.py <1.100 폴더> <출력 폴더>
#
# 1.100에서 닫는 따옴표는 앞 50자 안에 여는 따옴표가 없으면 '바로 앞이 로마자이면 내린다'로 떨어졌다.
# 웹 브라우저는 한 문단을 한글 부분과 로마자 부분으로 나눠 짜므로, 한글 바로 뒤의 여는 따옴표는 한글 부분에 남고
# 닫는 따옴표만 로마자 부분에 들어가 이 규칙에 걸렸다. 그래서 여는 쪽은 한글 높이, 닫는 쪽은 로마자 높이로 짝이 어긋났다.
# 1.101은 이 마지막 규칙을 '앞에 글자가 50개 넘게 있을 때'로 좁힌다. 여는 따옴표가 50자 밖에 있는 긴 로마자 인용에서만
# 걸리고, 글자가 끊긴 부분 바로 뒤에서는 걸리지 않는다. 로마자 단어 안의 아포스트로피(don’t)는 따로 늘 내린다.
# 괄호는 브라우저가 여는 괄호와 닫는 괄호를 같은 부분에 넣으므로 바꾸지 않는다.
import sys, pathlib, copy
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

SRC, OUT = map(pathlib.Path, sys.argv[1:3])
OUT.mkdir(parents=True, exist_ok=True)
SPAN = 50
OLD, NEW = '1.100', '1.101'


GID = {}


def cov(glyphs):
    c = ot.Coverage(); c.glyphs = sorted(glyphs, key=GID.__getitem__); return c


def rule(bt, inp, la, lower):
    st = ot.ChainContextSubst()
    st.Format = 3
    st.BacktrackGlyphCount = len(bt); st.BacktrackCoverage = [cov(g) for g in bt]
    st.InputGlyphCount = len(inp); st.InputCoverage = [cov(g) for g in inp]
    st.LookAheadGlyphCount = len(la); st.LookAheadCoverage = [cov(g) for g in la]
    r = ot.SubstLookupRecord(); r.SequenceIndex = 0; r.LookupListIndex = lower
    st.SubstLookupRecord = [r]; st.SubstCount = 1
    return st


for style in ('Regular', 'Bold'):
    cmap = TTFont(SRC / f'FoldedMyeongjo-{style}.otf', lazy=True).getBestCmap()
    f = TTFont(SRC / f'FoldedMyeongjo-{style}.otf', lazy=True)
    order = f.getGlyphOrder()
    GID.clear(); GID.update({g: i for i, g in enumerate(order)})
    G = f['GSUB'].table
    calt = sorted({i for r in G.FeatureList.FeatureRecord if r.FeatureTag == 'calt' for i in r.Feature.LookupListIndex})
    assert len(calt) == 1, calt
    L = G.LookupList.Lookup[calt[0]]
    S = L.SubTable
    assert L.LookupType == 6 and len(S) == 208, (L.LookupType, len(S))
    gl = lambda c: set(c.glyphs)
    q_open, q_close = cmap[0x201C], cmap[0x201D]
    # 103: 여는 따옴표 + 뒤에 로마자나 숫자 / 204, 205: 닫는 따옴표의 마지막 규칙 / 206, 207: 줄표
    assert q_open in gl(S[103].InputCoverage[0]) and not S[103].BacktrackCoverage
    for i in (204, 205):
        assert q_close in gl(S[i].InputCoverage[0]) and S[i].SubstLookupRecord, i
    assert len(S[204].BacktrackCoverage) == 1 and len(S[205].BacktrackCoverage) == 2
    assert q_close in gl(S[153].InputCoverage[0]) and len(S[153].BacktrackCoverage) == SPAN and S[153].SubstLookupRecord
    assert q_close in gl(S[203].InputCoverage[0]) and len(S[203].BacktrackCoverage) == SPAN and not S[203].SubstLookupRecord
    lower = S[204].SubstLookupRecord[0].LookupListIndex
    CLSQ = gl(S[204].InputCoverage[0])
    LATD = gl(S[204].BacktrackCoverage[0])
    AFT = gl(S[205].BacktrackCoverage[0])
    LET = gl(S[0].LookAheadCoverage[0])
    assert LET < LATD and len(LATD - LET) >= 10
    ANY = list(order)
    # 따옴표 짝 찾기(104~203)는 여는 따옴표만 멈춤표로 본다. 1.100은 닫는 따옴표와 아포스트로피에서도 멈춰서
    # ‘don’t’처럼 사이에 아포스트로피가 있으면 짝을 못 찾고 마지막 규칙에 기댔다
    lowmap = G.LookupList.Lookup[lower].SubTable[0]
    lowmap = getattr(lowmap, 'ExtSubTable', lowmap).mapping
    OPNQ = gl(S[103].InputCoverage[0])
    OPNQ_ALL = OPNQ | {lowmap[g] for g in OPNQ if g in lowmap}
    NBQ = gl(S[105].BacktrackCoverage[0])
    NBQ2 = set(order) - OPNQ_ALL
    assert NBQ < NBQ2 and len(NBQ2 - NBQ) >= 2
    n_fill = 0
    for st in S[104:204]:
        new = []
        for c in st.BacktrackCoverage:
            if gl(c) == NBQ:
                new.append(cov(NBQ2)); n_fill += 1
            else:
                new.append(c)
        st.BacktrackCoverage = new
    assert n_fill == 2 * sum(range(SPAN)), n_fill
    apos = rule([LET], [{cmap[0x2019]}], [LET], lower)
    fb1 = rule([LATD] + [ANY] * (SPAN - 1), [CLSQ], [], lower)
    fb2 = rule([AFT, LATD] + [ANY] * (SPAN - 2), [CLSQ], [], lower)
    L.SubTable = S[:104] + [apos] + S[104:204] + [fb1, fb2] + S[206:]
    L.SubTableCount = len(L.SubTable)

    f['head'].fontRevision = float(NEW)
    for r in f['name'].names:
        s = r.toUnicode()
        if OLD in s and r.nameID in (3, 5):
            r.string = s.replace(OLD, NEW)
    out = OUT / f'FoldedMyeongjo-{style}.otf'
    f.save(out)
    w = TTFont(out); w.flavor = 'woff2'; w.save(OUT / f'FoldedMyeongjo-{style}.woff2')
    print(style, 'calt subtables', len(L.SubTable), 'lower', lower, out.stat().st_size, (OUT / f'FoldedMyeongjo-{style}.woff2').stat().st_size)
