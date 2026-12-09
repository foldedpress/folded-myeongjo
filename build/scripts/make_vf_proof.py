# 가변판 굵기 확인용 A4 한 장: 100~900 굵기 줄, 본문 세 굵기, 큰 제목
# 사용: python3 -I make_vf_proof.py <가변판 OTF> <출력 PDF>
import sys, os, base64, html, threading, functools, http.server, socketserver, shutil, tempfile
from playwright.sync_api import sync_playwright

VF, OUT = sys.argv[1], sys.argv[2]
tmp = tempfile.mkdtemp()
shutil.copy(VF, os.path.join(tmp, 'vf.otf'))
shutil.copy('/home/claude/product13/FoldedMyeongjo-Regular.otf', os.path.join(tmp, 'fm.otf'))
W = [(100, 'Thin', 37, 26), (200, 'ExtraLight', 48, 31), (300, 'Light', 61, 39), (400, 'Regular', 71, 44),
     (500, 'Medium', 84, 51), (600, 'SemiBold', 97, 58), (700, 'Bold', 116, 68), (800, 'ExtraBold', 127, 75),
     (900, 'Heavy', 139, 81)]
PA = ('밤이 깊어지자 인쇄소 골목의 셔터가 하나씩 내려갔다. 마지막까지 불이 켜진 곳은 활판을 정리하던 김 씨의 작업장이었다. '
      '그는 납 활자를 한 줄씩 꺼내 손끝으로 쓸어 보고, 닳은 글자만 골라 종이 상자에 담았다. ‘흙’ 자는 비 오는 날 많이 썼고, '
      '‘꿰’ 자는 일 년에 한 번 꺼낼까 말까 했다고. 간판에는 ‘동양활판 Letterpress’라는 글씨가 남아 있었다(1987년).')
rows = ''.join(f'<div class="r"><span class="l">{w}<br>{n}<br><i>{v}/{h}</i></span>'
               f'<span class="t" style="font-weight:{w}">활자를 고르는 손 韓國活字 (Latin) “말” Ag 1987</span></div>' for w, n, v, h in W)
body = ''.join(f'<div class="b"><span class="l">{w} {n}<br>10/17pt</span><p style="font-weight:{w}">{html.escape(PA)}</p></div>'
               for w, n, _, _ in W if w in (300, 400, 500))
page = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:V;src:url(vf.otf) format('opentype');font-weight:100 900}}
@font-face{{font-family:L;src:url(fm.otf) format('opentype')}}
@page{{size:A4;margin:0}}
html,body{{margin:0;background:#fff;color:#000}}
.pg{{width:210mm;height:297mm;box-sizing:border-box;padding:14mm 14mm 12mm;font-family:V;position:relative}}
.hd{{display:flex;justify-content:space-between;font:8pt/1.3 L;border-bottom:.6pt solid #000;padding-bottom:2mm}}
.r{{display:flex;align-items:center;gap:5mm;border-bottom:.3pt solid #999;padding:2.3mm 0}}
.l{{font:6.5pt/1.35 L;width:17mm;flex:none}}
.l i{{font-style:normal;color:#555}}
.t{{font-size:21.5pt;line-height:1.22;white-space:nowrap}}
.b{{display:flex;gap:5mm;margin-top:4mm}}
.b p{{margin:0;font-size:10pt;line-height:17pt;word-break:keep-all}}
.big{{display:flex;justify-content:space-between;align-items:baseline;margin-top:5mm;border-top:.6pt solid #000;padding-top:3mm}}
.big span{{font-size:66pt;line-height:1}}
.ft{{position:absolute;left:14mm;right:14mm;bottom:9mm;font:6.5pt/1.3 L;display:flex;justify-content:space-between}}
</style></head><body><div class="pg">
<div class="hd"><span>접힌명조 가변판 굵기 확인 (시험판, 힌트 포함)</span><span>굵기 / 세로획 / 가로획(1,000단위)</span></div>
{rows}{body}
<div class="big"><span style="font-weight:100">접힌명조</span><span style="font-weight:900">접힌명조</span></div>
<div class="ft"><span>100과 200은 본명조 ExtraLight(250)보다 가늘게 늘려 뽑은 굵기. 400은 1.200 Regular와 같고, 700은 1.200 Bold와 2단위 안팎으로 같다.</span><span>2026. 12. 9.</span></div>
</div></body></html>'''
open(os.path.join(tmp, 'index.html'), 'w', encoding='utf-8').write(page)
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=tmp)
H.log_message = lambda *a: None
srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto(f'http://127.0.0.1:{port}/index.html', wait_until='networkidle'); pg.evaluate('document.fonts.ready')
    print(pg.evaluate("[...document.fonts].map(f=>f.family+' '+f.status)"))
    pg.pdf(path=OUT, width='210mm', height='297mm', print_background=True)
    b.close()
srv.shutdown()
print(OUT, os.path.getsize(OUT))
