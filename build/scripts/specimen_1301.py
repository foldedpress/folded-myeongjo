"""견본집 PDF를 1.301로 고친다. 크롬으로 다시 뽑지 않고 1.300 견본집 안의 글자 윤곽만 새 글꼴 것으로 바꾼다.

    python specimen_1301.py <1.300 견본집.pdf> <1.301 글꼴 폴더(static/ 포함)> <나갈.pdf>

크롬(Skia)이 뽑은 PDF에는 글꼴이 글자 하나하나의 윤곽(Type 3)으로 들어 있고 이름이 글리프 번호(/g43C8)라서,
같은 번호의 새 윤곽을 넣으면 짜임은 그대로고 획 사이의 흰 줄만 사라진다. 판 번호, 날짜, 8쪽의 판 기록도 함께 고친다."""
import collections, math, os, re, sys, zlib
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seams'))
STATIC = {400: 'Regular', 700: 'Bold'}
NOTE = ('1.301 (2026. 12. 30.) 크게 쓰면 획 사이로 비치던 흰 줄과 맥에서 겹친 획이 뚫려 보이던 것을 고침. '
        '1.300 굵기를 100부터 900까지 넓힘. 1.200 획 굵기를 본명조로 되돌림. 1.100 문장부호를 처음부터 한글 높이로 그리고 '
        '본명조 글자를 모두 넣음. 1.001 화면 힌트와 CID 구조. 1.000 첫 판.')
NOTE_WIDTH = 562        # 8쪽 오른쪽 칸에 들어가는 글줄 너비(px)


# ---- PDF를 물건 단위로 읽고 쓰기(크롬이 뽑은 꼴만)
def read(p):
    b = open(p, 'rb').read(); O = {}; i = 0; order = []
    for m in re.finditer(rb'(?m)^(\d+) 0 obj\n', b):
        if m.start() < i: continue
        n = int(m.group(1)); s = m.end(); j = b.find(b'stream\n', s); e = b.find(b'\nendobj', s)
        if 0 <= j < e and b[s:j].rstrip().endswith(b'>>'):
            d = b[s:j].rstrip(); k = j + 7; L = int(re.search(rb'/Length (\d+)', d).group(1)); O[n] = [d, b[k:k + L]]; i = b.find(b'endobj', k + L)
        else: O[n] = [b[s:e], None]; i = e
        order.append(n)
    return O, order, b[:b.find(b'1 0 obj')], b[b.rfind(b'trailer'):b.rfind(b'startxref')]


def write(p, O, order, head, trailer):
    out = bytearray(head); off = {}; N = max(order) + 1
    for n in order:
        off[n] = len(out); d, s = O[n]; out += b'%d 0 obj\n' % n + d + (b' stream\n' + s + b'\nendstream' if s is not None else b'') + b'\nendobj\n'
    x = len(out); out += b'xref\n0 %d\n0000000000 65535 f \n' % N + b''.join(b'%010d 00000 n \n' % off[n] if n in off else b'0000000000 65535 f \n' for n in range(1, N))
    out += re.sub(rb'/Size \d+', b'/Size %d' % N, trailer) + b'startxref\n%d\n%%%%EOF\n' % x; open(p, 'wb').write(out)


def data(o): return zlib.decompress(o[1]) if b'/FlateDecode' in o[0] else o[1]
def setdata(o, s): z = zlib.compress(s, 9) if b'/FlateDecode' in o[0] else s; o[0] = re.sub(rb'/Length \d+', b'/Length %d' % len(z), o[0]); o[1] = z
def ref(d, k): m = re.search(rb'/' + k + rb'\s+(\d+) 0 R', d); return int(m.group(1)) if m else None


def cmap(o):
    t = data(o).decode('latin1'); M = {}
    for blk in re.findall(r'beginbfchar(.*?)endbfchar', t, re.S):
        for a, u in re.findall(r'<(\w+)>\s*<(\w+)>', blk): M[int(a, 16)] = bytes.fromhex(u).decode('utf-16-be')
    for blk in re.findall(r'beginbfrange(.*?)endbfrange', t, re.S):
        for a, z, u in re.findall(r'<(\w+)>\s*<(\w+)>\s*<(\w+)>', blk):
            for i in range(int(a, 16), int(z, 16) + 1): M[i] = chr(int(u, 16) + i - int(a, 16))
    return M


def page(O, order, k):
    """k쪽의 (물건 번호, 내용 번호, 내용, 글꼴 이름표)"""
    n = [n for n in order if re.search(rb'/Type /Page\b', O[n][0])][k - 1]; c = ref(O[n][0], b'Contents')
    return n, c, data(O[c]).decode('latin1'), {int(a): int(b) for a, b in re.findall(rb'/F(\d+) (\d+) 0 R', O[n][0])}


def lines(O, order, k):
    """글줄마다 (처음, 끝, 글, 앉힌 곳, 처음 글꼴). 글꼴은 글줄 밖에서도 이어지므로 q, Q까지 따라간다"""
    n, c, t, fm = page(O, order, k); CM = {}; out = []; cur = None; st = []; pos = 0; on = False
    for l in t.split('\n'):
        e = pos + len(l) + 1
        if l == 'q': st.append(cur)
        elif l == 'Q' and st: cur = st.pop()
        elif l == 'BT': on = True; a0 = pos; s = ''; tm = ''; f0 = cur
        elif l == 'ET' and on: on = False; out.append((a0, e, s, tm, f0))
        elif on:
            q = re.match(r'/F(\d+) \S+ Tf', l); r = re.search(r'([-\d. ]+) Tm', l)
            if q: cur = int(q.group(1))
            if r: tm = r.group(1)
            for h in re.findall(r'<([0-9A-Fa-f]+)>', l):
                if cur not in CM: CM[cur] = cmap(O[ref(O[fm[cur]][0], b'ToUnicode')])
                s += ''.join(CM[cur].get(b, '?') for b in bytes.fromhex(h))
        pos = e
    return out


# ---- 윤곽
def num(x):
    x = round(x, 5); s = str(int(x)) if x == int(x) else ('%.5f' % x).rstrip('0').rstrip('.')
    s = s[1:] if s.startswith('0.') else '-' + s[2:] if s.startswith('-0.') else s; return '0' if s in ('-0', '') else s


def outline(fonts, C, w, gid, first=None):
    """w: ('VF', 굵기)나 ('', 굵기). first: 원래 있던 d1 줄(글자 테두리)"""
    from close_seams import load, openfont
    from axis import at, norm
    vf, W = w; p = os.path.join(fonts, 'FoldedMyeongjo[wght].otf' if vf else 'static/FoldedMyeongjo-%s.otf' % STATIC[W]); f, *_, go = openfont(p); g = load(p, go[gid]); o = []; xs = []; ys = []
    for c in at(g, norm(f, W) if vf else 0):
        if not c: continue
        R = lambda q: (round(q[0], 1), -round(q[1], 1)); o.append('%s %s m' % tuple(map(num, R(c[0][0])))); xs.append(R(c[0][0])[0]); ys.append(R(c[0][0])[1])
        for s in c:
            q = [R(z) for z in s[1:]]; xs += [z[0] for z in q]; ys += [z[1] for z in q]; o.append(' '.join(num(v) for z in q for v in z) + (' l' if len(s) == 2 else ' c'))
        o.append('h')
    v = [float(x) for x in first.split()[:-1]] if first else [f['hmtx'].metrics[go[gid]][0], 0, *([1e9, 1e9, -1e9, -1e9] if xs else [0] * 4)]
    if xs: v[2:] = [math.floor(min(v[2], *xs)), math.floor(min(v[3], *ys)), math.ceil(max(v[4], *xs)), math.ceil(max(v[5], *ys))]
    C['글자'] += 1; return (' '.join(map(num, v)) + ' d1\n' + '\n'.join(o) + ('\nf\n' if o else '\n')).encode()


def redraw(O, order, fonts, C):
    done = set()
    for n in list(order):
        d, s = O[n]
        if s is not None or b'/Subtype /Type3' not in d: continue
        fd = O[ref(d, b'FontDescriptor')][0]; nm = re.search(rb'/FontName /\w+\+(\S+)', fd).group(1).decode(); W = int(re.search(rb'/FontWeight (\d+)', fd).group(1))
        if not nm.startswith('FoldedMyeongjo'): continue
        for g, r in re.findall(rb'/g(\w+) (\d+) 0 R', re.search(rb'/CharProcs\s*(<<.*?>>)', d, re.S).group(1)):
            g, r = int(g, 16), int(r)
            if g == 0 or r in done: continue
            done.add(r); t = data(O[r]).decode().split('\n', 1)[0]; assert t.endswith('d1'), t; setdata(O[r], outline(fonts, C, ('VF' if 'VF' in nm else '', W), g, t[:-3] + ' d1'))


# ---- 글
def swap(O, order, k, old, new):
    """k쪽에서 old를 같은 길이의 new로. 그 글꼴에 이미 들어 있는 숫자만 쓴다"""
    n, c, t, fm = page(O, order, k); hit = 0
    for a, b, s, tm, f0 in reversed(lines(O, order, k)):
        if old not in s: continue
        i = s.index(old); seg = t[a:b]; pos = [(m.start(1), m.end(1)) for m in re.finditer(r'<([0-9A-Fa-f]{2})> Tj', seg)]; assert len(pos) == len(s)
        for j, (u, v) in reversed(list(enumerate(zip(old, new)))):
            if u == v: continue
            x, y = pos[i + j]; cur = int((re.findall(r'/F(\d+) \S+ Tf', seg[:x]) or [f0])[-1]); code = next(q for q, ch in cmap(O[ref(O[fm[cur]][0], b'ToUnicode')]).items() if ch == v); seg = seg[:x] + '%02X' % code + seg[y:]
        t = t[:a] + seg + t[b:]; hit += 1
    if hit: setdata(O[c], t.encode('latin1'))
    return hit


def note(O, order, fonts, C, px=13.3299999):
    """8쪽의 판 기록을 새로 짠다. 1.301 Regular의 글자를 담은 글꼴 하나를 더한다"""
    import uharfbuzz as hb
    from close_seams import openfont
    reg = os.path.join(fonts, 'static/FoldedMyeongjo-Regular.otf'); f, *_, go = openfont(reg); font = hb.Font(hb.Face(hb.Blob.from_file_path(reg)))
    def shape(s):
        b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(font, b, {}); assert all(p.x_offset == p.y_offset == 0 for p in b.glyph_positions)
        return [(i.codepoint, s[i.cluster], p.x_advance) for i, p in zip(b.glyph_infos, b.glyph_positions)]
    wide = lambda s: sum(q[2] for q in shape(s)) * px / 1000; L = ['']
    keep = re.sub(r'(\d{4})\. (\d+)\. (\d+)\.', '\\1.\u00a0\\2.\u00a0\\3.', NOTE); keep = re.sub(r'(\b1\.\d{3}) ', '\\1\u00a0', keep)       # 날짜, 판 번호와 바로 뒷말은 줄에서 갈리지 않게
    for w in keep.split(' '):
        w = w.replace('\u00a0', ' '); s = (L[-1] + ' ' + w).strip()
        if wide(s) <= NOTE_WIDTH: L[-1] = s
        else: L.append(w)
    T = [shape(s) for s in L]; code = {}; uni = {}; print('판 기록', [(s, round(wide(s))) for s in L])
    for g, ch in sorted({(g, ch) for l in T for g, ch, _ in l}): uni[code.setdefault(g, len(code) + 1)] = ch
    def new(d, s=None):
        n = max(O) + 1; O[n] = [b'<</Filter /FlateDecode\n/Length 0>>', b''] if s is not None else [d, None]; order.append(n)
        if s is not None: setdata(O[n], s)
        return n
    assert len(code) <= 100; inv = {c: g for g, c in code.items()}; pr = {g: new(b'', outline(fonts, C, ('', 400), g)) for g in code}
    tu = new(b'', ('/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CIDSystemInfo\n<</Registry (Adobe)\n/Ordering (UCS)\n/Supplement 0\n>> def\n/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n1 begincodespacerange\n<00> <FF>\nendcodespacerange\n%d beginbfchar\n%s\nendbfchar\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend' % (len(uni), '\n'.join('<%02X> <%s>' % (c, u.encode('utf-16-be').hex().upper()) for c, u in sorted(uni.items())))).encode())
    like = next(O[n][0] for n in order if b'/Subtype /Type3' in O[n][0] and b'+FoldedMyeongjo-Regular' in O[ref(O[n][0], b'FontDescriptor')][0]); hm = f['hmtx'].metrics
    fn = new(('<</Type /Font\n/Subtype /Type3\n/FontMatrix [.00100000005 0 0 -.00100000005 0 0]\n/FirstChar 1\n/LastChar %d\n/FontBBox [-76 271 997 -891]\n/CIDToGIDMap /Identity\n/ToUnicode %d 0 R\n/FontDescriptor %d 0 R\n/Widths [%s]\n/Encoding <</Type /Encoding\n/Differences [1 %s]>>\n/CharProcs <<%s>>>>' % (len(code), tu, ref(like, b'FontDescriptor'), ' '.join(str(hm[go[inv[c]]][0]) for c in sorted(inv)), ' '.join('/g%X' % inv[c] for c in sorted(inv)), '\n'.join('/g%X %d 0 R' % x for x in pr.items()))).encode())
    n, c, t, fm = page(O, order, 8); O[n][0] = O[n][0].replace(b'/Font <<', b'/Font <</F%d %d 0 R\n' % (fn, fn), 1)
    H = [q for q in lines(O, order, 8) if any(k in q[2] for k in ('넓힌 가변판', '본명조로 되돌림', '처음부터 한글 높이로 그리고'))]; assert len(H) == len(T) == 3, (len(H), len(T))
    for (a, b, s, tm, f0), l in reversed(list(zip(H, T))):
        last = re.findall(r'/F\d+ \S+ Tf', t[a:b])[-1]; o = 'BT\n/F%d %s Tf\n%s Tm\n' % (fn, px, tm); dx = 0       # 뒤에 이어지는 글줄이 같은 글꼴을 물려받게 마지막 글꼴을 되돌려 놓는다
        for g, ch, adv in l: o += ('%s 0 Td ' % num(dx) if dx else '') + '<%02X> Tj\n' % code[g]; dx = adv * px / 1000
        t = t[:a] + o + last + '\nET\n' + t[b:]
    setdata(O[c], t.encode('latin1'))


def main():
    src, fonts, dst = sys.argv[1:4]; O, order, head, trailer = read(src); C = collections.Counter(); redraw(O, order, fonts, C)
    assert swap(O, order, 1, '1.300, 2026. 12. 10.', '1.301, 2026. 12. 30.') == 1
    for k in range(1, 9): assert swap(O, order, k, '접힌명조 1.300', '접힌명조 1.301') == 1, k
    assert swap(O, order, 8, '1.300', '1.301') == 2; note(O, order, fonts, C)
    now = datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S').encode(); O[1][0] = re.sub(rb'/(CreationDate|ModDate) \([^)]*\)', lambda m: b"/%s (D:%s+00'00')" % (m.group(1), now), O[1][0])
    write(dst, O, order, head, trailer); print(dict(C), os.path.getsize(src), '→', os.path.getsize(dst))


if __name__ == '__main__': main()
