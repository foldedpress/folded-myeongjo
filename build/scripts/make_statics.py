# 가변판에서 굵기 아홉(100~900)의 고정 굵기 OTF를 뽑는다
# 사용: python3 -I make_statics.py <가변판 OTF> <출력 폴더> <판 번호> [굵기...]
# CFF2를 CFF(CID 방식, 아홉 묶음)로 되돌리고 힌트는 가변판에서 그 굵기로 계산된 값을 쓴다
import sys, os, time
from fontTools.ttLib import TTFont
import functools
from fontTools.varLib import instancer
from fontTools.cffLib.CFF2ToCFF import convertCFF2ToCFF
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cff_round_abs import round_font
instancer.instantiateCFF2 = functools.partial(instancer.instantiateCFF2, round=lambda v: v)

VF, OUT, VER = sys.argv[1], sys.argv[2], sys.argv[3]
ONLY = [int(x) for x in sys.argv[4:]]
NAMES = [(100, 'Thin'), (200, 'ExtraLight'), (300, 'Light'), (400, 'Regular'), (500, 'Medium'),
         (600, 'SemiBold'), (700, 'Bold'), (800, 'ExtraBold'), (900, 'Heavy')]
FAM, FAM_KO, PS = 'Folded Myeongjo', '접힌명조', 'FoldedMyeongjo'
KEEP = {0, 7, 8, 9, 11, 12, 13, 14}


def names(f, w, style):
    name = f['name']
    old = {r.nameID: r.toUnicode() for r in name.names if r.platformID == 3 and r.langID == 0x409 and r.nameID in KEEP}
    name.names = []
    ribbi = style in ('Regular', 'Bold')
    def setn(i, s, lang=0x409):
        name.setName(s, i, 3, 1, lang)
        if lang == 0x409:
            name.setName(s, i, 1, 0, 0)
    for k, v in old.items():
        setn(k, v)
    fam1 = FAM if ribbi else f'{FAM} {style}'
    sub1 = style if ribbi else 'Regular'
    setn(1, fam1); setn(2, sub1); setn(3, f'{VER};FLDP;{PS}-{style}'); setn(4, f'{FAM} {style}')
    setn(5, f'Version {VER}'); setn(6, f'{PS}-{style}')
    setn(1, FAM_KO if ribbi else f'{FAM_KO} {style}', 0x412); setn(4, f'{FAM_KO} {style}', 0x412)
    if not ribbi:
        setn(16, FAM); setn(17, style); setn(16, FAM_KO, 0x412); setn(17, style, 0x412)
    os2 = f['OS/2']
    os2.usWeightClass = w
    sel = os2.fsSelection & ~0b1100001
    os2.fsSelection = sel | (0b100000 if style == 'Bold' else 0b1000000)
    f['head'].macStyle = 1 if style == 'Bold' else 0
    f['head'].fontRevision = float(VER)


for w, style in NAMES:
    if ONLY and w not in ONLY:
        continue
    t = time.time()
    vf = TTFont(VF)
    # 인스턴서가 상대 이동값을 하나씩 반올림하지 않게 한 뒤(점이 밀림), 절대 좌표에서 반올림하고 CFF로 되돌린다
    st = instancer.instantiateVariableFont(vf, {'wght': w}, downgradeCFF2=False)
    round_font(st)
    convertCFF2ToCFF(st)
    for tag in ('STAT', 'fvar', 'avar', 'HVAR', 'VVAR', 'MVAR'):
        if tag in st:
            del st[tag]
    names(st, w, style)
    top = st['CFF '].cff.topDictIndex[0]
    top.FullName = f'{FAM} {style}'; top.FamilyName = FAM; top.Weight = style; top.version = VER
    st['CFF '].cff.fontNames = [f'{PS}-{style}']
    import cffsubr
    cffsubr.subroutinize(st)
    path = os.path.join(OUT, f'{PS}-{style}.otf')
    st.save(path)
    ros = getattr(st['CFF '].cff.topDictIndex[0], 'ROS', None)
    print(w, style, os.path.getsize(path), 'ROS', ros, 'FDs', len(getattr(top, 'FDArray', []) or []), round(time.time() - t), 's', flush=True)
