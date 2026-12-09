# 가변판 마무리: 이름 표, STAT, 판 번호를 정리하고 서브루틴으로 압축한 뒤 WOFF2를 만든다
# 사용: python3 -I finalize_vf.py <힌트 넣은 가변판> <출력 폴더> <판 번호>
# 가변판 글꼴 이름은 본명조 가변판(Source Han Serif KR VF)처럼 고정 굵기 판과 겹치지 않게 'VF'를 붙인다
import sys, os
from fontTools.ttLib import TTFont
from fontTools.otlLib.builder import buildStatTable

SRC, OUT, VER = sys.argv[1], sys.argv[2], sys.argv[3]
NAMES = [(100, 'Thin'), (200, 'ExtraLight'), (300, 'Light'), (400, 'Regular'), (500, 'Medium'),
         (600, 'SemiBold'), (700, 'Bold'), (800, 'ExtraBold'), (900, 'Heavy')]
FAM, FAM_KO, PS = 'Folded Myeongjo VF', '접힌명조 VF', 'FoldedMyeongjoVF'

f = TTFont(SRC)
name = f['name']
keep = {0, 7, 8, 9, 11, 12, 13, 14}           # 저작권, 상표, 제작자, 디자이너, URL, 라이선스
old = {r.nameID: r.toUnicode() for r in name.names if r.platformID == 3 and r.langID == 0x409}
name.names = [r for r in name.names if r.nameID in keep]
for lang in (0x409,):
    pass
def setn(i, s, lang=0x409):
    name.setName(s, i, 3, 1, lang)
    if lang == 0x409:
        name.setName(s, i, 1, 0, 0)
setn(1, FAM); setn(2, 'Regular'); setn(3, f'{VER};FLDP;{PS}'); setn(4, FAM); setn(5, f'Version {VER}')
setn(6, f'{PS}-Regular'); setn(25, PS)
setn(1, FAM_KO, 0x412); setn(4, FAM_KO, 0x412)
for k in keep:
    if k in old and not name.getName(k, 3, 1, 0x409):
        setn(k, old[k])
# fvar 이름: 굵기마다 이름 하나씩
fvar = f['fvar']
ids = {}
for inst in fvar.instances:
    w = inst.coordinates['wght']
    nm = dict(NAMES)[int(w)]
    inst.subfamilyNameID = name.addMultilingualName({'en': nm}, ttFont=f, mac=False)
    inst.postscriptNameID = name.addMultilingualName({'en': f'{PS}-{nm}'}, ttFont=f, mac=False)
fvar.axes[0].axisNameID = name.addMultilingualName({'en': 'Weight', 'ko': '굵기'}, ttFont=f, mac=False)
if 'STAT' in f:
    del f['STAT']
buildStatTable(f, [{'tag': 'wght', 'name': 'Weight', 'values': [
    {'value': w, 'name': nm, **({'flags': 0x2, 'linkedValue': 700} if w == 400 else {})} for w, nm in NAMES]}],
    elidedFallbackName='Regular')
f['head'].fontRevision = float(VER)
f['OS/2'].usWeightClass = 400
f['OS/2'].fsSelection = (f['OS/2'].fsSelection & ~0b100001) | 0b1000000   # REGULAR
f['head'].macStyle = 0
top = f['CFF2'].cff.topDictIndex[0]
import cffsubr
cffsubr.subroutinize(f)
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, f'{PS.replace("VF", "")}[wght].otf')
f.save(path)
print('saved', path, os.path.getsize(path))
w = TTFont(path); w.flavor = 'woff2'; w.save(path.replace('.otf', '.woff2'))
print('woff2', os.path.getsize(path.replace('.otf', '.woff2')))
