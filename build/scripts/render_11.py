# 1.100 점검 그림: 바뀐 점(문장부호 높이, 로마자 기준선, 새로 들어온 글자)과 옛한글, 세로쓰기
# 사용: python3 -I render_11.py <1.100 Regular otf 경로(/home/claude 기준)> <바뀐 점 png> <옛한글 세로쓰기 png>
import sys, html, threading, http.server, functools, socketserver
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright
ROOT = '/home/claude'
NEW, OUT1, OUT2 = sys.argv[1], sys.argv[2], sys.argv[3]
OLD = 'product/FoldedMyeongjo-Regular.otf'
SHS = 'dl/SourceHanSerifKR-Regular.otf'
ASC, DSC, HC = 1.151, 0.286, 0.374
co = TTFont(f'{ROOT}/{OLD}').getBestCmap(); cn = TTFont(f'{ROOT}/{NEW}').getBestCmap()
newhan = [c for c in sorted(cn) if 0x4E00 <= c <= 0x9FFF and c not in co]
picks = ''.join(chr(c) for c in newhan[::400][:6])

def guide(S, LH, at):   # at: 'hc' Hangul centre or 'base' baseline
    y = (LH - (ASC + DSC) * S) / 2 + ASC * S - (HC * S if at == 'hc' else 0)
    return (f"background:repeating-linear-gradient(to bottom,transparent 0,transparent {y:.1f}px,#e2231a {y:.1f}px,"
            f"#e2231a {y + 1.2:.1f}px,transparent {y + 1.2:.1f}px,transparent {LH}px)")

def row(label, fam, text, S=54, LH=84, ffs='', at='hc', extra=''):
    st = f"font-family:{fam};font-size:{S}px;line-height:{LH}px;white-space:nowrap;{guide(S, LH, at) if at else ''};{extra}"
    if ffs:
        st += f";font-feature-settings:{ffs};font-kerning:none"
    return (f'<div class="row"><div class="lab">{html.escape(label)}</div>'
            f'<div style="{st}">{text}</div></div>')

css = f'''@font-face{{font-family:SHS;src:url(/{SHS})}}
@font-face{{font-family:OLD;src:url(/{OLD})}}
@font-face{{font-family:NEW;src:url(/{NEW})}}
body{{margin:0;background:#fff;color:#000;width:1080px}}
h2{{font:600 30px/1.3 NEW;margin:0;padding:44px 40px 6px}}
.sub{{font:22px/1.5 NEW;color:#555;padding:0 40px 18px}}
.row{{padding:14px 40px 18px;border-top:1px solid #000}}
.lab{{font:20px/1.4 NEW;color:#444;margin-bottom:6px}}
.end{{border-top:1px solid #000;height:30px}}'''
P = html.escape('“본문”(2026년)은 [주석]과') + '<br>' + html.escape('서울-부산 — e-mail (Figure 3)')
L = html.escape('Mmm, Www 100% Жш №5')
N = html.escape(f'⋯ 〜 {picks}')
page1 = f'''<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<h2>괄호, 따옴표, 줄표, 붙임표</h2><div class="sub">빨간 선은 한글 글자 몸의 가운데입니다.</div>
{row('1.001, 문맥 대체 꺼짐 (워드 기본값)', 'OLD', P, ffs='"calt" 0, "kern" 0')}
{row('1.001, 문맥 대체 켜짐 (웹 브라우저 기본값)', 'OLD', P)}
{row('1.100, 문맥 대체 꺼짐', 'NEW', P, ffs='"calt" 0, "kern" 0')}
{row('1.100, 문맥 대체 켜짐', 'NEW', P)}
<div class="end"></div>
<h2>로마자 기준선</h2><div class="sub">빨간 선은 기준선입니다. 1.001에서는 M, m, W, %, Ж, ш, № 같은 넓은 글자 18자가 떠 있었습니다.</div>
{row('1.001', 'OLD', L, at='base')}
{row('1.100', 'NEW', L, at='base')}
<div class="end"></div>
<h2>새로 들어온 글자</h2><div class="sub">1.001에 없던 글자는 다른 글꼴(고딕)로 대신 나옵니다.</div>
{row('1.001', "OLD,'Noto Sans CJK KR'", N, at='', extra='color:#000')}
{row('1.100', "NEW,'Noto Sans CJK KR'", N, at='')}
<div class="end"></div>
</body></html>'''
OLDH = '나랏〮 말〯ᄊᆞ미〮 듀ᇰ귁〮에〮 달아〮'
OLDH2 = 'ᄒᆞᆫ글 ᄀᆞᄅᆞᆷ ᄫᅵ'
VT = html.escape('접힌명조 「세로쓰기」(책등) — 2027. 漢字 ABC')
def vcol(label, fam):
    return (f'<div class="vc"><div class="lab">{html.escape(label)}</div>'
            f'<div style="font-family:{fam};font-size:46px;line-height:1.6;writing-mode:vertical-rl;height:760px">{VT}</div></div>')
page2 = f'''<!doctype html><html><head><meta charset="utf-8"><style>{css}
.vrow{{display:flex;gap:60px;padding:14px 40px 24px;border-top:1px solid #000}}
.vc .lab{{margin-bottom:12px}}</style></head><body>
<h2>옛한글</h2><div class="sub">첫소리, 가운뎃소리, 끝소리 자모를 이어 쓴 글과 방점</div>
{row('본명조', 'SHS', html.escape(OLDH), S=50, LH=90, at='')}
{row('1.100', 'NEW', html.escape(OLDH), S=50, LH=90, at='')}
{row('본명조', 'SHS', html.escape(OLDH2), S=50, LH=90, at='')}
{row('1.100', 'NEW', html.escape(OLDH2), S=50, LH=90, at='')}
<div class="end"></div>
<h2>세로쓰기</h2><div class="sub">writing-mode: vertical-rl, 46px</div>
<div class="vrow">{vcol('본명조', 'SHS')}{vcol('1.100', 'NEW')}{vcol('1.001', "OLD,'Noto Sans CJK KR'")}</div>
<div class="end"></div>
</body></html>'''
open(f'{ROOT}/work/concept/p1.html', 'w', encoding='utf-8').write(page1)
open(f'{ROOT}/work/concept/p2.html', 'w', encoding='utf-8').write(page2)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT))
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch()
    for src, out, fams in (('p1', OUT1, ('OLD', 'NEW')), ('p2', OUT2, ('SHS', 'NEW', 'OLD'))):
        pg = b.new_page(viewport={'width': 1080, 'height': 800}, device_scale_factor=2)
        pg.goto(f'http://127.0.0.1:{port}/work/concept/{src}.html')
        pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(600)
        for fam in fams:
            if not pg.evaluate(f'document.fonts.check("40px {fam}", "가")'):
                raise SystemExit(f'font not loaded: {fam}')
        pg.screenshot(path=out, full_page=True)
    b.close()
srv.shutdown()
print('new hanja sample', picks)
