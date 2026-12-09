# 가변판 마스터의 kern에서 모든 마스터가 0인 쌍을 빼고 GPOS, GDEF, BASE를 다시 짠다
# 사용: python3 -I prune_kern_masters.py <마스터 폴더> W100 W400 W900
import sys, re, os, time
from fontTools.ttLib import TTFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

D, names = sys.argv[1], sys.argv[2:]
PAIR = re.compile(r'^pos (\S+) (\S+) (-?\d+);$')


def split(fea):
    i = fea.index('feature kern {'); j = fea.index('} kern;', i) + len('} kern;')
    return fea[:i], fea[i:j], fea[j:]


feas = {n: open(os.path.join(D, f'gpos_{n}.fea')).read() for n in names}
vals = {}
for n, fea in feas.items():
    _, k, _ = split(fea)
    for line in k.splitlines():
        m = PAIR.match(line.strip())
        if m:
            vals.setdefault((m.group(1), m.group(2)), []).append(int(m.group(3)))
keep = {p for p, v in vals.items() if any(v)}
print('pairs', len(vals), 'kept', len(keep), flush=True)
for n, fea in feas.items():
    a, k, b = split(fea)
    lines = []
    for line in k.splitlines():
        m = PAIR.match(line.strip())
        if m and (m.group(1), m.group(2)) not in keep:
            continue
        lines.append(line)
    fea2 = a + '\n'.join(lines) + b
    open(os.path.join(D, f'gpos_{n}_pruned.fea'), 'w').write(fea2)
    t = time.time()
    f = TTFont(os.path.join(D, f'{n}-raw.otf'))
    for tag in ('GPOS', 'GDEF', 'BASE'):
        if tag in f:
            del f[tag]
    addOpenTypeFeaturesFromString(f, fea2, tables={'GPOS', 'GDEF', 'BASE'})
    f.save(os.path.join(D, f'{n}-pruned.otf'))
    print(n, 'saved', round(time.time() - t), 's', flush=True)
