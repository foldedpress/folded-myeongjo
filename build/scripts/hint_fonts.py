# 접힌명조 힌팅 파이프라인
# 빌드 결과(이름 방식 CFF, 힌트 없음)를 본명조처럼 CID 방식 + 묶음별 힌트 사전(FDArray)으로 바꾸고
# otfautohint로 힌트를 넣은 뒤 서브루틴 압축과 WOFF2까지 만든다.
# 사용: python3 -I hint_fonts.py <Regular|Bold> <stage...>   (stage: stems cid hint final)
import sys, os, re, json, random, subprocess, collections, time

STYLE = sys.argv[1]
STAGES = sys.argv[2:] or ['stems', 'cid', 'hint', 'final']
VER = '1.200'
HOME = '/home/claude'
SRC = f'{HOME}/work/build12/{STYLE}-raw.otf'        # build_product.py 결과
WORK = f'{HOME}/work/hint12/{STYLE}'
FDMAP = f'{HOME}/work/hint12/fdmap.json'
OUT_OTF = f'{HOME}/product13/FoldedMyeongjo-{STYLE}.otf'
OUT_WOFF2 = f'{HOME}/product13/FoldedMyeongjo-{STYLE}.woff2'
os.makedirs(WORK, exist_ok=True)
os.makedirs(os.path.dirname(OUT_OTF), exist_ok=True)

FDS = ['Proportional', 'Alphabetic', 'DingbatsDigits', 'Dingbats', 'Generic', 'Kana', 'Jamo', 'Ideographs', 'Hangul']

def our_fd(shfd, cls):
    if cls == 'han': return 'Hangul'
    if cls in ('lat', 'space', 'notdef'): return 'Proportional'
    if cls in ('jcell', 'jover'): return 'Jamo'
    if shfd in ('Alphabetic', 'AlphabeticDigits'): return 'Alphabetic'
    if shfd in ('DingbatsDigits', 'Dingbats', 'Kana', 'Ideographs'): return shfd
    if shfd == 'Hangul': return 'Jamo'
    return 'Generic'

# 정렬 구역: 로마자 묶음은 이 글꼴의 실제 윤곽에서 잰 값(x, H, o, O, b, p, y 등의 위아래 끝)
# 한글, 한자, 기호 묶음은 본명조와 같은 방식으로 글리프 밖에 둔 빈 구역
DUMMY = [-250, -250, 1100, 1100]
DUMMY_DB = [-1100, -1100, 1900, 1900]
ZONES = {
    'Regular': {   # 1.200: 본명조 획 굵기로 다시 잼(latin_bounds.py)
        'Proportional': ([-16, 0, 516, 531, 728, 745, 805, 816], [-271, -260]),
        'Alphabetic': ([18, 34, 517, 533, 715, 730, 779, 793], [-216, -207]),
        'DingbatsDigits': ([28, 34, 517, 517, 715, 715, 776, 776], None),
    },
    'Bold': {   # 1.200: 본명조 Bold 획 굵기로 다시 잼(latin_bounds.py)
        'Proportional': ([-19, 0, 536, 552, 741, 759, 819, 830], [-271, -259]),
        'Alphabetic': ([17, 34, 532, 549, 718, 734, 781, 800], [-202, -193]),
        'DingbatsDigits': ([32, 34, 532, 532, 718, 718, 806, 806], None),
    },
}
NO_SNAPV = {'Hangul'}          # 본명조 Hangul 사전처럼 세로 StemSnap은 두지 않는다
SAMPLE = {'Hangul': 2500, 'Ideographs': 2000}

def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)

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

def pick(hist, n_max=3, min_w=20, max_w=10000):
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

# 곡선뿐이라 곧은 획이 안 잡히는 묶음(가나 등)은 가까운 묶음 값을 빌린다
FALLBACK = {'Kana': 'Ideographs', 'DingbatsDigits': 'Alphabetic', 'Generic': 'Ideographs',
            'Dingbats': 'Ideographs', 'Jamo': 'Hangul', 'Alphabetic': 'Proportional'}

def stage_stems():
    m, groups = load_groups()
    res = {}; cap = None
    for fd in ['Hangul'] + [x for x in FDS if x != 'Hangul']:
        names = sorted(groups[fd])
        if fd in SAMPLE:
            random.seed(11); names = sorted(random.sample(names, SAMPLE[fd]))
        gl = f'{WORK}/glyphs_{fd}.txt'
        open(gl, 'w').write(','.join(names))
        pre = f'{WORK}/stem_{fd}'
        subprocess.run(['otfstemhist', SRC, '--glyphs-file', gl, '-o', pre], check=True,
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
        log(fd, res[fd])
    res['_cap'] = cap
    json.dump(res, open(f'{WORK}/stems.json', 'w'), indent=1)

def privates():
    st = json.load(open(f'{WORK}/stems.json'))
    out = {}
    for fd in FDS:
        p = {'LanguageGroup': 1}
        if fd in ZONES[STYLE]:
            bv, ob = ZONES[STYLE][fd]
            p['BlueValues'] = bv
            if ob: p['OtherBlues'] = ob
        else:
            p['BlueValues'] = DUMMY_DB if fd == 'Dingbats' else DUMMY
        H, V = st[fd]['H'], st[fd]['V']
        if H:
            p['StdHW'] = H[0]; p['StemSnapH'] = sorted(H)
        if V:
            p['StdVW'] = V[0]
            if fd not in NO_SNAPV: p['StemSnapV'] = sorted(V)
        out[fd] = p
    return out

def stage_cid():
    from fontTools.ttLib import TTFont, newTable
    from fontTools.cffLib import (CFFFontSet, TopDictIndex, TopDict, CharStrings, GlobalSubrsIndex,
                                  PrivateDict, FDArrayIndex, FontDict, FDSelect)
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    m, _ = load_groups()
    privs = privates()
    json.dump(privs, open(f'{WORK}/privates.json', 'w'), indent=1)
    A = TTFont(SRC)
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
        for k, v in privs[fd].items(): setattr(p, k, v)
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
        cs[nn] = pen.getCharString(private=fda[fdi].Private, globalSubrs=gs)
    top.FDSelect = sel; top.FDArray = fda; top.CharStrings = cs
    fs.topDictIndex.append(top)
    log('FD counts', dict(cnt))
    B = TTFont(SRC)
    B.setGlyphOrder(new)
    B['CFF '] = newTable('CFF '); B['CFF '].cff = fs
    B['head'].fontRevision = float(VER)
    for r in B['name'].names:
        if r.nameID in (3, 5):
            r.string = r.toUnicode().replace('1.000', VER)
    B.save(f'{WORK}/cid.otf')
    log('cid saved', os.path.getsize(f'{WORK}/cid.otf'))

def stage_hint():
    t = time.time()
    r = subprocess.run(['otfautohint', f'{WORK}/cid.otf', '-o', f'{WORK}/hinted.otf',
                        '--log', f'{WORK}/autohint.log'], capture_output=True, text=True)
    log('otfautohint rc', r.returncode, round(time.time() - t), 's', r.stderr[-800:])

def stage_final():
    from fontTools.ttLib import TTFont
    import cffsubr
    t = time.time()
    f = TTFont(f'{WORK}/hinted.otf')
    cffsubr.subroutinize(f)
    f.save(OUT_OTF)
    log('subroutinized', os.path.getsize(OUT_OTF), round(time.time() - t), 's')
    w = TTFont(OUT_OTF); w.flavor = 'woff2'; w.save(OUT_WOFF2)
    log('woff2', os.path.getsize(OUT_WOFF2))

for s in STAGES:
    log('stage', s); globals()['stage_' + s]()
log('done', STYLE, STAGES)
