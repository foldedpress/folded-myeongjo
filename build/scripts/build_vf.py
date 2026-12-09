# 가변판 마스터 셋(W100, W400, W900)을 CFF2 가변 글꼴 하나로 묶는다
# 사용: python3 -I build_vf.py <마스터 폴더> <파일 이름 꼴(예: {}-raw.otf)> <출력 OTF>
# 축: wght 100~900, 기본 400. 디자인 좌표는 세로획 굵기(V)라서 사이 굵기는 마스터를 1차식으로 섞으면 그대로 나온다.
import sys, os, time
from fontTools.designspaceLib import DesignSpaceDocument, AxisDescriptor, SourceDescriptor, InstanceDescriptor
from fontTools import varLib
from fontTools.ttLib import TTFont

MDIR, PAT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
# 사용자 굵기 -> 세로획 굵기. 250~900은 본명조 가변판(cal.json), 100은 늘려 뽑은 37, 100~250은 그 사이를 곧게 잇는다
MAP = [(100, 37.0), (250, 53.0), (300, 61.17), (400, 71.06), (500, 83.96), (600, 96.86), (700, 115.78), (800, 127.39), (900, 139.0)]
MASTERS = [('W100', 37.0), ('W400', 71.06), ('W900', 139.0)]
NAMES = [(100, 'Thin'), (200, 'ExtraLight'), (300, 'Light'), (400, 'Regular'), (500, 'Medium'),
         (600, 'SemiBold'), (700, 'Bold'), (800, 'ExtraBold'), (900, 'Heavy')]

doc = DesignSpaceDocument()
ax = AxisDescriptor()
ax.tag, ax.name, ax.minimum, ax.default, ax.maximum = 'wght', 'Weight', 100, 400, 900
ax.map = MAP
doc.addAxis(ax)
for name, v in MASTERS:
    s = SourceDescriptor()
    s.path = os.path.join(MDIR, PAT.format(name)); s.name = name
    s.familyName, s.styleName = 'Folded Myeongjo', name
    s.location = {'Weight': v}
    doc.addSource(s)
for w, nm in NAMES:
    i = InstanceDescriptor()
    i.familyName, i.styleName = 'Folded Myeongjo', nm
    i.location = {'Weight': dict(MAP).get(w) if w in dict(MAP) else None}
    i.userLocation = {'Weight': w}
    i.designLocation = {}
    doc.addInstance(i)
t = time.time()
vf, _, _ = varLib.build(doc, exclude=['STAT'])
print('built', round(time.time() - t), 's', flush=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vf_gpos_compact import compact_singlepos
print('singlepos compacted', compact_singlepos(vf), flush=True)   # 수천 개로 쪼개진 SinglePos 서브테이블을 다시 묶음
vf.save(OUT)
print('saved', OUT, os.path.getsize(OUT))
