# 접힌명조 가변판 파이프라인: 마스터(W100, W400, W900)를 CID 방식으로 바꾸고 하나로 묶어 힌트를 넣는다
# 사용: python3 -I hint_vf.py <stage...>   (stage: stems cid vf hint final)
#   stems: 마스터마다 묶음(FD)별 획 굵기를 otfstemhist로 잰다
#   cid:   마스터마다 본명조처럼 아홉 묶음 CID 글꼴로 바꾼다. 윤곽 명령은 줄이지 않는다(마스터끼리 구조가 같아야 함)
#   vf:    build_vf.py로 세 마스터를 CFF2 가변판 하나로 묶는다
#   hint:  otfautohint로 가변판에 힌트를 넣는다(마스터끼리 맞는 힌트)
#   final: 이름 표를 정리하고 서브루틴으로 압축한 뒤 WOFF2를 만든다
import sys, os, re, json, random, subprocess, collections, time

STAGES = sys.argv[1:] or ['stems', 'cid', 'vf', 'hint', 'final']
VER = '1.300'
HOME = '/home/claude'
MASTERS = ['W100', 'W400', 'W900']
SRC = HOME + '/work/vf/masters/{}-pruned.otf'      # build_product.py FM_VF=1 결과에서 kern 0쌍을 뺀 것
WORK = HOME + '/work/vf/hint'
FDMAP = HOME + '/work/hint12/fdmap.json'             # 글리프 이름이 1.200 빌드와 같다
OUT = HOME + '/product14'
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)

FDS = ['Proportional', 'Alphabetic', 'DingbatsDigits', 'Dingbats', 'Generic', 'Kana', 'Jamo', 'Ideographs', 'Hangul']
DUMMY = [-250, -250, 1100, 1100]
DUMMY_DB = [-1100, -1100, 1900, 1900]
NO_SNAPV = {'Hangul'}
SAMPLE = {'Hangul': 2500, 'Ideographs': 2000}
FALLBACK = {'Kana': 'Ideographs', 'DingbatsDigits': 'Alphabetic', 'Generic': 'Ideographs',
            'Dingbats': 'Ideographs', 'Jamo': 'Hangul', 'Alphabetic': 'Proportional'}


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def our_fd(shfd, cls):
    if cls == 'han': return 'Hangul'
    if cls in ('lat', 'space', 'notdef'): return 'Proportional'
    if cls in ('jcell', 'jover'): return 'Jamo'
    if shfd in ('Alphabetic', 'AlphabeticDigits'): return 'Alphabetic'
    if shfd in ('DingbatsDigits', 'Dingbats', 'Kana', 'Ideographs'): return shfd
    if shfd == 'Hangul': return 'Jamo'
    return 'Generic'


def load_groups():
    m = json.load(open(FDMAP))
    groups = collections.defaultdict(list)
    for n, (shfd, cls) in m.items():
        groups[our_fd(shfd, cls)].append(n)
    return m, groups


def parse_hist(path):
    h = collections.Counter()
    for line in open(path):
        mt = re.match(r'^\s*(\d+)\s+(-?\d+)\s+\[', line)
        if mt: h[int(mt.group(2))] += int(mt.group(1))
    return h


def pick(hist, n_max=3, min_w=16, max_w=10000):
    hist = {w: c for w, c in hist.items() if min_w <= w <= max_w}
    if not hist: return []
    score = {w: sum(hist.get(w + d, 0) for d in (-2, -1, 0, 1, 2)) for w in hist}
    order = sorted(score, key=lambda w: (-score[w], -hist[w]))
    top = score[order[0]]; acc = []
    for w in order:
        if score[w] < 0.12 * top: break
        mode = max(range(w - 2, w + 3), key=lambda x: hist.get(x, 0))
        if all(abs(mode - a) > max(5, 0.12 * a) for a in acc):
            acc.append(mode)
        if len(acc) == n_max: break
    return acc


def zones(path):
    """1.200의 ZONES와 같은 글자로 잰 정렬 구역(로마자, 전각 로마자, 로마 숫자)"""
    from fontTools.ttLib import TTFont
    from fontTools.pens.boundsPen import BoundsPen
    f = TTFont(path); gs = f.getGlyphSet(); cm = f.getBestCmap()

    def b(ch):
        g = cm[ord(ch)] if len(ch) == 1 else ch
        p = BoundsPen(gs); gs[g].draw(p); return [round(v) for v in p.bounds]
    P = [min(b('O')[1], b('o')[1]), 0, b('x')[3], b('o')[3], b('H')[3], b('O')[3], b('l')[3], b('f')[3]]
    Po = [b('y')[1], b('p')[1]]
    A = [min(b('ｏ')[1], b('Ｏ')[1]), b('ｘ')[1], b('ｘ')[3], b('ｏ')[3], b('Ｈ')[3], b('Ｏ')[3], b('ｂ')[3], b('ｆ')[3]]
    Ao = [b('ｙ')[1], b('ｐ')[1]]
    D = [b('uni2163')[1], b('uni2160')[1], b('uni2174')[3], b('uni2174')[3], b('uni2160')[3], b('uni2160')[3], b('uni2170')[3], b('uni2170')[3]]
    return {'Proportional': (P, Po), 'Alphabetic': (A, Ao), 'DingbatsDigits': (D, None)}


def stage_stems():
    m, groups = load_groups()
    for M in MASTERS:
        wd = f'{WORK}/{M}'; os.makedirs(wd, exist_ok=True)
        res = {}; cap = None
        for fd in ['Hangul'] + [x for x in FDS if x != 'Hangul']:
            names = sorted(groups[fd])
            if fd in SAMPLE:
                random.seed(11); names = sorted(random.sample(names, SAMPLE[fd]))
            gl = f'{wd}/glyphs_{fd}.txt'
            open(gl, 'w').write(','.join(names))
            pre = f'{wd}/stem_{fd}'
            subprocess.run(['otfstemhist', SRC.format(M), '--glyphs-file', gl, '-o', pre], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            hh = parse_hist(pre + '.hstm.txt') if os.path.exists(pre + '.hstm.txt') else {}
            vh = parse_hist(pre + '.vstm.txt') if os.path.exists(pre + '.vstm.txt') else {}
            kw = {'max_w': cap} if cap else {}
            H = pick(hh, **kw); V = pick(vh, **kw)
            if fd == 'Hangul': cap = round(1.8 * V[0])
            res[fd] = {'H': H, 'V': V, 'n': len(groups[fd]), 'sampled': len(names)}
        for fd in FDS:
            for ax in ('H', 'V'):
                if not res[fd][ax]:
                    res[fd][ax] = res[FALLBACK[fd]][ax]; res[fd][ax + '_from'] = FALLBACK[fd]
        res['_zones'] = zones(SRC.format(M))
        json.dump(res, open(f'{wd}/stems.json', 'w'), indent=1)
        log(M, {fd: (res[fd]['H'], res[fd]['V']) for fd in FDS})


def privates_all():
    """마스터마다 같은 키, 같은 개수의 값을 갖는 힌트 사전(가변판에서 값이 섞이도록)"""
    st = {M: json.load(open(f'{WORK}/{M}/stems.json')) for M in MASTERS}
    out = {M: {} for M in MASTERS}
    for fd in FDS:
        nH = min(len(st[M][fd]['H']) for M in MASTERS)
        nV = min(len(st[M][fd]['V']) for M in MASTERS)
        for M in MASTERS:
            p = {'LanguageGroup': 1}
            z = st[M]['_zones'].get(fd)
            if z:
                p['BlueValues'] = z[0]
                if z[1]: p['OtherBlues'] = z[1]
            else:
                p['BlueValues'] = DUMMY_DB if fd == 'Dingbats' else DUMMY
            # 가변판에서는 대표 획 굵기(StdHW, StdVW)만 둔다. StemSnap 목록은 마스터마다 고른 획이 달라
            # 오름차순으로 섞으면 서로 다른 획끼리 짝이 지어진다
            H, V = st[M][fd]['H'], st[M][fd]['V']
            if H: p['StdHW'] = H[0]
            if V: p['StdVW'] = V[0]
            out[M][fd] = p
    # StemSnap 값은 마스터마다 오름차순이어야 하고 순서가 섞이면 안 된다
    for fd in FDS:
        for k in ('StemSnapH', 'StemSnapV'):
            ks = [out[M][fd].get(k) for M in MASTERS]
            if any(x is None for x in ks):
                for M in MASTERS: out[M][fd].pop(k, None)
    return out


def stage_cid():
    from fontTools.ttLib import TTFont, newTable
    from fontTools.cffLib import (CFFFontSet, TopDictIndex, TopDict, CharStrings, GlobalSubrsIndex,
                                  PrivateDict, FDArrayIndex, FontDict, FDSelect)
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    m, _ = load_groups()
    privs = privates_all()
    for M in MASTERS:
        wd = f'{WORK}/{M}'
        json.dump(privs[M], open(f'{wd}/privates.json', 'w'), indent=1)
        A = TTFont(SRC.format(M))
        old = A.getGlyphOrder(); n = len(old)
        new = ['.notdef'] + ['cid%05d' % i for i in range(1, n)]
        aCFF = A['CFF '].cff; aTop = aCFF.topDictIndex[0]; aCS = aTop.CharStrings
        hm = A['hmtx'].metrics; ps = aCFF.fontNames[0]
        fs = CFFFontSet(); fs.major, fs.minor = 1, 0; fs.fontNames = [ps]
        fs.topDictIndex = TopDictIndex()
        gs = GlobalSubrsIndex(); fs.GlobalSubrs = gs
        fda = FDArrayIndex(); fda.strings = None; fda.GlobalSubrs = gs
        for fd in FDS:
            d = FontDict(); d.FontName = f'{ps}-{fd}'
            p = PrivateDict()
            for k, v in privs[M][fd].items(): setattr(p, k, v)
            d.Private = p; fda.append(d)
        top = TopDict(); top.GlobalSubrs = gs
        top.ROS = ('Adobe', 'Identity', 0)
        top.version = VER
        for k in ('Notice', 'FullName', 'FamilyName', 'Weight', 'FontBBox'):
            setattr(top, k, getattr(aTop, k))
        top.CIDFontVersion = float(VER); top.CIDCount = n
        top.charset = new
        sel = FDSelect(format=3)
        cs = CharStrings(None, new, gs, None, sel, fda)
        cnt = collections.Counter()
        for on, nn in zip(old, new):
            fdi = FDS.index(our_fd(*m[on])); sel.append(fdi); cnt[FDS[fdi]] += 1
            pen = T2CharStringPen(hm[on][0], None)
            aCS[on].draw(pen)
            cs[nn] = pen.getCharString(private=fda[fdi].Private, globalSubrs=gs, optimize=False)
        top.FDSelect = sel; top.FDArray = fda; top.CharStrings = cs
        fs.topDictIndex.append(top)
        B = TTFont(SRC.format(M))
        B.setGlyphOrder(new)
        B['CFF '] = newTable('CFF '); B['CFF '].cff = fs
        B.save(f'{wd}/cid.otf')
        log(M, 'cid saved', os.path.getsize(f'{wd}/cid.otf'), dict(cnt))


def stage_vf():
    t = time.time()
    r = subprocess.run(['python3', '-I', f'{HOME}/scripts/build_vf.py', WORK, '{}/cid.otf', f'{WORK}/vf-cid.otf'],
                       capture_output=True, text=True)
    log('build_vf rc', r.returncode, round(time.time() - t), 's', (r.stdout + r.stderr)[-1500:])


def stage_hint():
    t = time.time()
    r = subprocess.run(['python3', '-I', f'{HOME}/scripts/otfautohint_vf.py', f'{WORK}/vf-cid.otf', '-o', f'{WORK}/vf-hinted.otf', '-p', '2',
                        '--log', f'{WORK}/autohint.log'], capture_output=True, text=True)
    log('otfautohint rc', r.returncode, round(time.time() - t), 's', r.stderr[-800:])


def stage_final():
    from fontTools.ttLib import TTFont
    import cffsubr
    t = time.time()
    f = TTFont(f'{WORK}/vf-hinted.otf')
    cffsubr.subroutinize(f)
    path = f'{OUT}/FoldedMyeongjo[wght].otf'
    f.save(path)
    log('subroutinized', os.path.getsize(path), round(time.time() - t), 's')
    w = TTFont(path); w.flavor = 'woff2'; w.save(f'{OUT}/FoldedMyeongjo[wght].woff2')
    log('woff2', os.path.getsize(f'{OUT}/FoldedMyeongjo[wght].woff2'))


for s in STAGES:
    log('stage', s); globals()['stage_' + s]()
log('done', STAGES)
