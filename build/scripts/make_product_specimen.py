import os, re, json, html, threading, functools, http.server, socketserver, shutil
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

ROOT = '/home/claude/product14'
SPEC = f'{ROOT}/spec'
os.makedirs(SPEC, exist_ok=True)
shutil.copy('/home/claude/dl/SourceHanSerifKR-Regular.otf', f'{SPEC}/BMJ.otf')
for s in ('Regular', 'Bold'):
    shutil.copy(f'{ROOT}/static/FoldedMyeongjo-{s}.otf', f'{SPEC}/FM-{s}.otf')
shutil.copy(f'{ROOT}/FoldedMyeongjo[wght].otf', f'{SPEC}/FMV.otf')   # 1.300 가변판
B = {r['style']: r for r in json.load(open(f'{ROOT}/build.json'))}
esc = html.escape
VER, DATE = '1.300', '2026. 12. 10.'

PA = ('밤이 깊어지자 인쇄소 골목의 셔터가 하나씩 내려갔다. 마지막까지 불이 켜진 곳은 활판을 정리하던 김 씨의 작업장이었다. '
      '그는 납 활자를 한 줄씩 꺼내 손끝으로 쓸어 보고, 닳은 글자만 골라 종이 상자에 담았다. 뺐다 꽂았다 하기를 수천 번, '
      '상자 모서리는 둥글게 닳아 있었다. 누가 보면 쓸모없는 쇠붙이였을 테지만 그는 글자마다 기억이 따로 있다고 했다. '
      '‘흙’ 자는 비 오는 날 많이 썼고, ‘꿰’ 자는 일 년에 한 번 꺼낼까 말까 했다고.')
BOOK_HTML = [
    esc(PA),
    '상자 옆면에는 연필로 쓴 숫자가 겹겹이 남아 있었다. <span data-note="숫자">1987, 1994, 2003.</span> '
    '새 활자(<span data-note="한자">活字</span>)를 들인 해였다. 마지막 숫자 밑은 비어 있었다. '
    '그는 그 빈칸을 한참 들여다보다가 형광등 줄을 당겼다.',
    '이튿날 아침 골목 어귀에 1톤 트럭이 섰다. 짐칸에는 상자 열두 개와 조판대 하나가 실렸다. '
    '김 씨는 조수석에 앉아 무릎 위의 작은 상자를 두 손으로 감쌌다. 거기에는 ‘흙’ 자와 ‘꿰’ 자가 한 벌씩 들어 있었다. '
    '<b data-note="Bold">그가 끝내 버리지 못한 것은 그 두 글자로 짠 문장들이었다.</b>',
    '트럭이 빠져나간 뒤에도 간판은 한동안 그대로 걸려 있었다. 녹슨 철판 위 ‘동양활판 '
    '<span data-note="로마자">Letterpress</span>’라는 글씨가 오후 햇빛에 잠깐 번쩍였다. 철거반은 세 시가 조금 넘어서 왔다.',
    '그날 저녁 김 씨는 작은 상자를 책상 서랍에 넣었다. 서랍 안에는 1987년에 처음 짠 청첩장 한 장이 들어 있었다. '
    '종이는 누렇게 바랬어도 ‘꿰’ 자를 찍은 부분만은 잉크가 유난히 진했다. 그는 서랍을 닫지 않고 오래 앉아 있었다.',
    '며칠 뒤 그는 동네 문구점에서 공책 한 권을 샀다. 첫 장에 ‘흙’ 자를 크게 쓰고, 그 밑에 그 글자로 짰던 문장을 '
    '기억나는 대로 적어 내려갔다. 비 오는 날의 부고, 개업 전단, 시장 상인회 회칙의 한 구절. 공책이 반쯤 찼을 때 '
    '그는 연필을 내려놓고 창을 열었다.',
    '골목 끝 공터에는 아직 헐리지 않은 담벼락이 남아 있었다. 거기 붙은 낡은 벽보에서 그는 자기가 짠 글자를 알아보았다. '
    '획 끝이 조금 뭉툭한 ‘꿰’ 자였다. 아무도 그 글자가 어디서 왔는지 묻지 않았지만 그는 그 앞에 한참을 서 있었다.',
    '그해 겨울 인쇄소 골목에는 카페 두 곳과 사진관 하나가 새로 문을 열었다. 사진관 유리문에 붙은 영업시간 안내는 '
    '누군가 집에서 뽑아 온 종이였다.',
]
PC_HTML = ('책 한 권에는 한글만 있지 않다. 사람 이름 옆에 한자(漢字)가 붙고, 숫자 1,024와 로마자 Folded Press가 끼어들고, '
           '따옴표가 문장을 여닫는다. <b>이 모든 글자가 한 줄 안에서 같은 무게로 놓이도록</b> 괄호와 따옴표 높이를 '
           '옆 글자에 따라 달라지게 짰다. 활자(活字)를 고르던 손이 하던 일을 이제는 글꼴 안에 넣어 둔다.')
DISPLAY = '리을 이응 짠물 흙빛'
CHK = ['이기히 그스므 가각나낙다닥 리을 짠물',
       '단어(괄호) 『책』은 「글」을 “말”과 ‘뜻’',
       '끝. 쉼표, 정말? 그래! 줄표—여기 말줄임…',
       '(Latin) “Latin” e-mail (Figure 3)']
GLY = ['가나다라마바사아자차카타파하 갉갊갋값 뷁쀍',
       '韓國 活字 文化 書冊 讀書 印刷 出版',
       'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
       'abcdefghijklmnopqrstuvwxyz 0123456789',
       '※ ○ ● □ ■ △ ▲ → ← 〈글〉 《책》 ₩ № ™',
       '나랏\u302E 말\u302F\u110A\u119E미\u302E \u1112\u119E\u11AB글 \u1100\u119E\u1105\u119E\u11B7 ⋯ 〜']
GRIDSRC = ''.join(chr(c) for c in range(0xAC00, 0xD7A4) if len(chr(c).encode('euc_kr')) == 2)[:900]
WF = PA + ' 상자 옆면에는 연필로 쓴 숫자가 겹겹이 남아 있었다. 1987, 1994, 2003. 새 활자(活字)를 들인 해였다.'

untag = lambda s: re.sub(r'<[^>]+>', '', s)
NB = '\u00a0'
def glue(t):
    t = re.sub(r'(?<![가-힣])(새|헌|옛|온|갖|그|이|저|한|두|세|네|몇|첫|각) (?=[가-힣0-9(‘“])', lambda m: m.group(1) + NB, t)
    t = re.sub(r'(열두|열|다섯|여섯|일곱|여덟|아홉|스무|일) (개|장|권|벌|번|년|시|곳|명|줄)', lambda m: m.group(1) + NB + m.group(2), t)
    t = re.sub(r'(\S) 씨', lambda m: m.group(1) + NB + '씨', t)
    return t.replace('’ 자', '’' + NB + '자')
PA = glue(PA)
BOOK_HTML = [esc(PA)] + [glue(t) for t in BOOK_HTML[1:]]
PC_HTML = glue(PC_HTML)

need = set(GRIDSRC + PA + untag(''.join(BOOK_HTML)) + untag(PC_HTML) + DISPLAY + '홍뺐를흙읽값활字Ag' + ''.join(CHK) + ''.join(GLY)
           + WF + '접힌명조FoldedMyeongjo인쇄소골목23')
for s in ('Regular', 'Bold'):
    cm = TTFont(f'{SPEC}/FM-{s}.otf').getBestCmap()
    miss = sorted(c for c in need if not c.isspace() and ord(c) not in cm)
    if miss:
        raise SystemExit(f'{s} missing {"".join(miss)}')
FR = TTFont(f'{SPEC}/FM-Regular.otf')
cmr = FR.getBestCmap()
n_han = sum(0xAC00 <= c <= 0xD7A3 for c in cmr)
n_hj = sum(0x3400 <= c <= 0x4DBF or 0x4E00 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF or 0x20000 <= c <= 0x3FFFF for c in cmr)
n_cp = len(cmr)
n_gl = len(FR.getGlyphOrder())
asc, dsc = FR['hhea'].ascent, -FR['hhea'].descent
R, Bd = B['Regular'], B['Bold']

css = """
@font-face{font-family:'BMJ';src:url('BMJ.otf')}
@font-face{font-family:'FM';src:url('FM-Regular.otf');font-weight:400}
@font-face{font-family:'FM';src:url('FM-Bold.otf');font-weight:700}
@font-face{font-family:'FMV';src:url('FMV.otf');font-weight:100 900}
@page{size:210mm 297mm;margin:0}
*{box-sizing:border-box}
html,body{margin:0;background:#fff;color:#000}
.page{width:210mm;height:297mm;padding:11mm 12mm 14mm;break-after:page;position:relative;overflow:hidden;display:flex;flex-direction:column}
.lab{font:500 7pt/1.4 'Noto Sans CJK KR';word-break:keep-all;display:block}
.lab b{font-weight:700}
.h{font:700 10pt/1.3 'Noto Sans CJK KR';margin:0 0 2.5mm;display:flex;justify-content:space-between;align-items:baseline;flex:0 0 auto}
.h span+span{font-weight:500;font-size:7.5pt}
.s{font-kerning:normal;letter-spacing:0;text-align:left;word-break:keep-all;text-wrap:pretty;hyphens:none;margin:0}
.nw{white-space:nowrap}
.foot{position:absolute;left:12mm;right:12mm;bottom:6mm;display:flex;justify-content:space-between;font:6.5pt/1 'Noto Sans CJK KR';border-top:.75pt solid #000;padding-top:1.6mm}
.row{display:grid;border-left:.75pt solid #000;border-right:.75pt solid #000;border-bottom:.75pt solid #000;flex:0 0 auto;min-height:0}
.top{border-top:.75pt solid #000}
.row>div{padding:2mm 2.6mm;border-right:.75pt solid #000;overflow:hidden;min-width:0;position:relative}
.row>div:last-child{border-right:0}
.grow{flex:1 1 auto}
.cell{display:flex;flex-direction:column}
.stage{flex:1 1 0;position:relative;min-height:0;overflow:hidden;margin-top:2mm}
.fit{display:block;width:max-content;max-width:none}
.stage>.fit{position:absolute;left:0;top:0}
table{border-collapse:collapse;width:100%;font:7.6pt/1.4 'Noto Sans CJK KR';word-break:keep-all}
td,th{border:.75pt solid #000;padding:1.4mm 1.8mm;text-align:left;vertical-align:top}
th{font-weight:700}
.big{font:400 20pt/1.1 'FM';display:block}
.val{font:400 15pt/1.25 'FM';margin-top:1.2mm}
.book{position:relative;width:148mm;height:210mm}
.book .rh,.book .fo{position:absolute;font:400 7.5pt/1 'FM';letter-spacing:.02em}
.book .rh{top:11mm;right:16mm}
.book .fo{bottom:11mm;right:16mm}
#tb{position:absolute;left:15mm;top:20mm;width:122mm;padding:0 5mm;height:calc(17pt * 28);overflow:hidden}
#tb p{font:400 10pt/17pt 'FM';text-indent:1em}
.tick{position:absolute;left:0;right:0;font:500 6pt 'Noto Sans CJK KR';white-space:nowrap}
.tick i{font-style:normal;display:inline-block;width:4.2mm;text-align:right}
.tick.f i{font-weight:700}
.tick em{font-style:normal;margin-left:2.2mm}
.wf{white-space:nowrap;overflow:hidden;display:flex;align-items:baseline;gap:2.4mm}
.wf .lab{flex:0 0 9mm;display:inline}
.wf span.t{font-family:'FM';flex:0 0 auto}
.p7 .lab{font-size:8pt;line-height:1.5}
code{font:400 .86em/1 'DejaVu Sans Mono',monospace;letter-spacing:-0.02em}
"""

foot = lambda n: f"<div class='foot'><span>접힌명조 {VER}  |  접힌프레스  |  SIL OFL 1.1  |  바탕: 본명조 KR 2.003 (Adobe)</span><span>{n}</span></div>"
def size_lab(text, group):
    return f"<span class='lab' data-tt data-size='{group}' data-tpl='{esc(text)}'>{esc(text.replace('{}', ''))}</span>"
lab = lambda inner, extra='': f"<span class='lab' data-tt{extra}>{inner}</span>"
lines = lambda items: ''.join(f'<div>{esc(t)}</div>' for t in items)
P = []

# 1쪽 표지
glyph_cells = lambda w, wname: ''.join(
    f"<div class='cell'>{size_lab(f'{wname}  {k}  {{}}pt', 'p1g')}<div class='stage'><div class='s fit nw' data-fit='wh' data-group='p1g' "
    f"style=\"font:{w} 40pt/1.3 'FM'\">{g}</div></div></div>" for k, g in (('한글', '활'), ('한자', '字'), ('로마자', 'Ag')))
P.append(f"""<section class='page'>
<div class='row top' style='grid-template-columns:1fr'><div style='padding:3.4mm 2.6mm 3.6mm'>
<div class='s fit nw' data-fit='w' data-group='p1t' data-max='260' data-trim='0' style="font:400 96pt/1.02 'FM';letter-spacing:-0.02em">접힌명조</div>
<div class='s nw' data-trim='4' data-ink style="font:400 30pt/1.2 'FM';letter-spacing:-0.005em">Folded Myeongjo</div>
<div class='s nw' data-ink style="font:400 15pt/1.3 'FM';margin-top:3mm">손대지 않고 짜기</div></div></div>
<div class='row' style='grid-template-columns:1fr 1fr'>
<div>{size_lab('Regular  {}pt', 'p1s')}<div class='s fit nw' data-fit='w' data-group='p1s' data-trim='2' style="font:400 26pt/1.3 'FM'">글줄이 흐르는 본문</div></div>
<div>{size_lab('Bold  {}pt', 'p1s')}<div class='s fit nw' data-fit='w' data-group='p1s' data-trim='2' style="font:700 26pt/1.3 'FM'">굵어도 단정한 강조</div></div>
</div>
<div class='row' style='grid-template-columns:repeat(4,1fr)'>
<div>{lab(f'<b>버전</b><br>{VER}, {DATE}')}</div>
<div>{lab(f'<b>글자</b><br>본명조 KR과 같은 {n_cp:,}자. 한글 {n_han:,}, 한자 {n_hj:,}, 옛한글 자모, 로마자, 기호')}</div>
<div>{lab('<b>라이선스</b><br>SIL Open Font License 1.1, 무료')}</div>
<div>{lab('<b>펴낸 곳</b><br>접힌프레스, 한하람디자인스튜디오')}</div>
</div>
<div class='row' style='grid-template-columns:1fr'>
<div style='padding:2.6mm 2.6mm 3mm'><p class='s' data-tt data-hang data-rag style="font:400 11pt/19pt 'FM'">디자이너는 조판할 때 글줄을 여기저기 손으로 접어 가며 짠다. 접힌명조는 이미 접혀 있는 명조다. 본명조의 윤곽과 획 굵기를 그대로 두고, 책 본문을 짤 때마다 손으로 고치던 것들을 글꼴 안에 넣었다. 폭을 줄여 자간 0으로도 글줄이 단단하게 붙는다. 괄호와 따옴표, 줄표, 붙임표는 처음부터 한글 높이로 그렸고, 로마자 옆에서만 원래 높이로 바뀌게 했다. 자간과 커닝, 오픈타입 메뉴는 기본값 그대로 두면 된다. 굵기는 100부터 900까지 아홉이고, 가변판 하나로도 쓸 수 있다.</p>
<p class='s' data-hang data-rag style="font:400 11pt/19pt 'FM';margin-top:4mm">{PC_HTML}</p></div>
</div>
<div class='row grow' style='grid-template-columns:repeat(3,1fr)'>{glyph_cells(400, 'Regular')}</div>
<div class='row grow' style='grid-template-columns:repeat(3,1fr)'>{glyph_cells(700, 'Bold')}</div>
{foot(1)}</section>""")

# 2쪽 바뀐 것
big2 = lambda fam, name: (f"<div class='cell'>{size_lab(name + '  {}pt', 'p2b')}<div class='stage'><div class='s fit nw' data-fit='wh' data-lines "
                          f"data-group='p2b' style=\"font:120pt/1.08 '{fam}'\">{lines(['홍뺐', '를흙', '읽값'])}</div></div></div>")
P.append(f"""<section class='page'>
<div class='h'><span>본명조에서 바뀐 것</span><span>Regular 기준, 1,000유닛</span></div>
<table><tr><th style='width:24%'>항목</th><th style='width:34%'>본명조 Regular</th><th>접힌명조 Regular</th></tr>
<tr><td>세로획 / 가로획</td><td>71 / 44 (1.6배)</td><td>같음. Bold {Bd['V']:.0f} / {Bd['H']:.0f}도 본명조 Bold와 같음</td></tr>
<tr><td>굵기</td><td>가변판 250~900, 이름 붙은 굵기 일곱</td><td>가변판 100~900, 이름 붙은 굵기 아홉. 100과 200은 본명조보다 가늘게 늘려 뽑음</td></tr>
<tr><td>한글 폭</td><td>966 고정</td><td>910 고정, 글자를 칸 안 광학 중심에 앉힘</td></tr>
<tr><td>글자 몸집</td><td>100%</td><td>가로 95%, 세로 98%</td></tr>
<tr><td>비례 메트릭(palt)</td><td>한글 0자</td><td>한글 {R['hangul']:,}자, 켜면 평균 폭 {R['prop_mean']:.0f}</td></tr>
<tr><td>괄호, 따옴표, 줄표, 붙임표</td><td>로마자 높이. 한국어로 지정한 글에서는 한글 높이 모양으로 바뀌고 폭이 넓어짐(괄호 374, 줄표 1,091)</td><td>처음부터 한글 높이. 로마자 옆에서만 원래 높이(문맥 대체), 닫는 쪽은 여는 쪽을 따름. 언어 지정과 상관없음</td></tr>
<tr><td>띄어쓰기</td><td>256. 문맥 대체가 켜진 한글 사이와 한국어로 지정한 글에서는 310</td><td>243. 어느 프로그램, 어떤 언어 지정에서나 같음</td></tr>
<tr><td>글자</td><td>{n_cp:,}자, 옛한글 조합, 세로쓰기</td><td>같음</td></tr>
<tr><td>『』「」〈〉《》</td><td>전각, 바깥쪽 빈칸 532~657</td><td>반각, 바깥 60~70, 안쪽 15</td></tr>
<tr><td>로마자와 숫자</td><td>Source 계열 로마자</td><td>폭 95%, 획 굵기는 본명조 그대로, 쌍 커닝 {R['kern_pairs']:,}쌍 옮김</td></tr>
<tr><td>화면 힌트</td><td>CID 구조, 열여덟 묶음</td><td>같은 CID 구조, 아홉 묶음, 힌트 값은 이 글꼴 윤곽에서 다시 잼</td></tr>
</table>
<div class='row top' style='grid-template-columns:24mm 1fr;margin-top:4mm'><div>{size_lab('본명조  {}pt', 'p2d')}</div><div><p class='s fit nw' data-fit='w' data-group='p2d' data-trim='0' style="font:44pt/1.25 'BMJ'">{DISPLAY}</p></div></div>
<div class='row' style='grid-template-columns:24mm 1fr'><div>{size_lab('접힌명조  {}pt', 'p2d')}</div><div><p class='s fit nw' data-fit='w' data-group='p2d' data-trim='0' style="font:44pt/1.25 'FM'">{DISPLAY}</p></div></div>
<div class='row grow' style='grid-template-columns:1fr 1fr'>{big2('BMJ', '본명조')}{big2('FM', '접힌명조')}</div>
{foot(2)}</section>""")

# 3쪽 문단 비교
def blk(label, style, sid):
    return (f"<div class='row grow' style='grid-template-columns:31mm 114.6mm 1fr'><div>{lab(label)}</div>"
            f"<div style='padding:2mm 0 2.4mm 2.6mm;border-right:0'><p class='s' data-tt data-hang data-rag data-stat='{sid}' style=\"{style}\">{esc(PA)}</p></div>"
            f"<div style='border-left:.75pt solid #000'><span class='big' data-tt id='{sid}-n'>0줄</span><span class='lab' style='margin-top:1.2mm' id='{sid}-c'></span></div></div>")
P.append(f"""<section class='page'>
<div class='h'><span>문단 비교</span><span>왼끝맞춤, 단 너비 112mm, 여는 문장부호 내어 걸기</span></div>
<div class='top'></div>
{blk('<b>본명조</b><br>10 / 17pt<br>자간 0', "font:10pt/17pt 'BMJ'", 'st1')}
{blk('<b>본명조</b><br>10 / 17pt<br>자간 −10<br>(『원고들』 본문 값)', "font:10pt/17pt 'BMJ';letter-spacing:-0.01em", 'st2')}
{blk('<b>접힌명조</b><br>10 / 17pt<br>자간 0, 격자', "font:10pt/17pt 'FM'", 'st3')}
{blk('<b>접힌명조</b><br>10 / 17pt<br>자간 0, 비례 메트릭', "font:10pt/17pt 'FM';font-feature-settings:'palt' 1", 'st4')}
{blk('<b>본명조</b><br>9 / 15.5pt<br>자간 −10', "font:9pt/15.5pt 'BMJ';letter-spacing:-0.01em", 'st5')}
{blk('<b>접힌명조</b><br>9 / 15.5pt<br>자간 0, 격자', "font:9pt/15.5pt 'FM'", 'st6')}
<div class='row' style='grid-template-columns:1fr'><div>{lab('접힌명조는 자간을 손대지 않은 판이다. 오른쪽 숫자는 같은 문단이 몇 줄로 짜였는지와, 문단 끝 줄을 뺀 한 줄에 공백까지 몇 자가 들어갔는지를 브라우저에서 센 값이다.')}</div></div>
{foot(3)}</section>""")

# 4쪽 본문 한 쪽 (국판 실제 크기)
BOOK = ''.join(f"<p class='s' data-hang data-rag>{t}</p>" for t in BOOK_HTML)
spec = lambda l, val, vid='': f"<div>{lab(l)}<div class='val'{(' id=' + chr(39) + vid + chr(39)) if vid else ''}>{val}</div></div>"
P.append(f"""<section class='page'>
<div class='h'><span>본문 한 쪽</span><span>국판 148 × 210mm, 실제 크기</span></div>
<div class='row top' style='grid-template-columns:calc(148mm + .75pt) 1fr'>
<div style='padding:0'><div class='book'><div class='rh'>인쇄소 골목</div><div id='tb'>{BOOK}</div><div class='fo'>23</div></div></div>
<div id='ruler' style='padding:0'></div></div>
<div class='row grow' style='grid-template-columns:repeat(4,1fr)'>{spec('판면', '112 × 168mm')}{spec('글자 크기와 행간', '10 / 17pt')}{spec('줄 수', '28줄')}{spec('줄당 글자 수', '', 'cpl')}</div>
<div class='row grow' style='grid-template-columns:repeat(4,1fr)'>{spec('자간', '0')}{spec('커닝', '메트릭')}{spec('정렬', '왼끝맞춤')}{spec('들여쓰기', '1자')}</div>
{foot(4)}</section>""")

# 5쪽 문장부호: 문장부호 둘레 여백을 그대로 보이려고 글자 상자 기준으로 맞춘다
big5 = lambda fam, name: (f"<div class='cell'>{size_lab(name + '  {}pt', 'p5b')}<div class='stage'><div class='s fit nw' data-fit='wh' data-box data-lines "
                          f"data-group='p5b' style=\"font:40pt/1.5 '{fam}'\">{lines(['『책』은', '(괄호)와', '“말”—끝', '〈글〉에'])}</div></div></div>")
P.append(f"""<section class='page'>
<div class='h'><span>문장부호</span><span>자간 0, 커닝 메트릭, 여백을 보이려고 글자 상자 기준 정렬</span></div>
<div class='row top' style='grid-template-columns:24mm 1fr'><div>{size_lab('본명조  {}pt', 'p5c')}</div><div><div class='s fit nw' data-fit='w' data-box data-lines data-group='p5c' data-trim='0' style="font:17pt/1.6 'BMJ'">{lines(CHK)}</div></div></div>
<div class='row' style='grid-template-columns:24mm 1fr'><div>{size_lab('접힌명조  {}pt', 'p5c')}</div><div><div class='s fit nw' data-fit='w' data-box data-lines data-group='p5c' data-trim='0' style="font:17pt/1.6 'FM'">{lines(CHK)}</div></div></div>
<div class='row' style='grid-template-columns:24mm 1fr'><div>{size_lab('접힌명조, 문맥 대체 끔  {}pt', 'p5c')}</div><div><div class='s fit nw' data-fit='w' data-box data-lines data-group='p5c' data-trim='0' style="font:17pt/1.6 'FM';font-feature-settings:'calt' 0">{lines(CHK)}</div></div></div>
<div class='row' style='grid-template-columns:1fr'><div>{lab('접힌명조의 괄호, 대괄호, 따옴표, 줄표는 처음부터 한글 높이로 그렸다. 문맥 대체가 켜진 곳에서는 로마자가 든 괄호와 따옴표만 원래 높이로 바뀌고, 닫는 쪽은 여는 쪽 높이를 따른다. 로마자로 시작하는 넷째 줄이 그 경우다. 문맥 대체를 끈 셋째 판은 한국어 세 줄이 둘째 판과 같다. 낫표와 겹낫표는 반각으로 줄여 조사가 바로 붙는다.')}</div></div>
<div class='row grow' style='grid-template-columns:1fr 1fr'>{big5('BMJ', '본명조')}{big5('FM', '접힌명조')}</div>
{foot(5)}</section>""")

# 6쪽 굵기 아홉 (1.300 가변판)
W9 = [(100, 'Thin', 37, 26), (200, 'ExtraLight', 48, 31), (300, 'Light', 61, 39), (400, 'Regular', 71, 44),
      (500, 'Medium', 84, 51), (600, 'SemiBold', 97, 58), (700, 'Bold', 116, 68), (800, 'ExtraBold', 127, 75), (900, 'Heavy', 139, 81)]
rows9 = ''.join(
    f"<div class='row{' top' if i == 0 else ''}' style='grid-template-columns:24mm 1fr'><div>{lab(f'<b>{w} {n}</b><br>{v} / {h}')}</div>"
    f"<div><p class='s fit nw' data-fit='w' data-group='p6w' data-max='40' data-trim='0' style=\"font:{w} 30pt/1.25 'FMV'\">활자를 고르는 손 韓國活字 Ag</p></div></div>"
    for i, (w, n, v, h) in enumerate(W9))
PW = ('밤이 깊어지자 인쇄소 골목의 셔터가 하나씩 내려갔다. 마지막까지 불이 켜진 곳은 활판을 정리하던 김 씨의 작업장이었다. '
      '그는 납 활자를 한 줄씩 꺼내 손끝으로 쓸어 보고, 닳은 글자만 골라 종이 상자에 담았다.')
cols6 = ''.join(f"<div>{lab(f'{w} {n}  9.5/16.5pt')}<p class='s' data-tt='2.2' data-rag style=\"font:{w} 9.5pt/16.5pt 'FMV'\">{esc(PW)}</p></div>"
                for w, n in ((300, 'Light'), (400, 'Regular'), (500, 'Medium')))
P.append(f"""<section class='page'>
<div class='h'><span>굵기 아홉</span><span>가변판 100~900, 세로획 / 가로획(1,000유닛)</span></div>
{rows9}
<div class='row' style='grid-template-columns:repeat(3,1fr)'>{cols6}</div>
<div class='row grow' style='grid-template-columns:1fr 1fr'>
<div class='cell'>{size_lab('100 Thin  {}pt', 'p6c')}<div class='stage'><div class='s fit nw' data-fit='wh' data-group='p6c' style="font:100 80pt/1.1 'FMV'">접힌명조</div></div></div>
<div class='cell'>{size_lab('900 Heavy  {}pt', 'p6c')}<div class='stage'><div class='s fit nw' data-fit='wh' data-group='p6c' style="font:900 80pt/1.1 'FMV'">접힌명조</div></div></div>
</div>
<div class='row' style='grid-template-columns:1fr'><div>{lab('250부터 900까지는 본명조 가변판과 같은 획 굵기다. 100과 200은 본명조에 없는 굵기라, 가장 가는 ExtraLight(250)에서 같은 비율로 더 가늘게 뽑았다. 400은 1.200 Regular와 같고, 700은 1.200 Bold와 획 굵기가 1유닛도 차이 나지 않는다. 가변판 이름은 Folded Myeongjo VF.')}</div></div>
{foot(6)}</section>""")

# 7쪽 글자와 크기 (1.200까지 6쪽 굵기와 글자)
wf = ''.join(f"<div class='wf'><span class='lab'>{s}pt</span><span class='t' style='font-size:{s}pt;line-height:1.55'>{esc(WF)}</span></div>"
             for s in (7, 8, 9, 10, 11, 12))
P.append(f"""<section class='page'>
<div class='h'><span>글자와 크기</span><span>자간 0, 커닝 메트릭</span></div>
<div class='row top' style='grid-template-columns:24mm 1fr'><div>{size_lab('Regular  {}pt', 'p6a')}</div><div><p class='s fit nw' data-fit='w' data-group='p6a' data-max='46' data-trim='0' style="font:400 36pt/1.3 'FM'">활자를 고르는 손</p></div></div>
<div class='row' style='grid-template-columns:24mm 1fr'><div>{size_lab('Bold  {}pt', 'p6a')}</div><div><p class='s fit nw' data-fit='w' data-group='p6a' data-max='46' data-trim='0' style="font:700 36pt/1.3 'FM'">활자를 고르는 손</p></div></div>
<div class='row' style='grid-template-columns:24mm 1fr'><div>{size_lab('Regular  {}pt', 'p6b')}</div><div><div class='s fit nw' data-fit='w' data-lines data-group='p6b' data-max='19' data-trim='0' style="font:400 17pt/1.45 'FM'">{lines(GLY)}</div></div></div>
<div class='row' style='grid-template-columns:24mm 1fr'><div>{size_lab('Bold  {}pt', 'p6b')}</div><div><div class='s fit nw' data-fit='w' data-lines data-group='p6b' data-max='19' data-trim='0' style="font:700 17pt/1.45 'FM'">{lines(GLY)}</div></div></div>
<div class='row' style='grid-template-columns:24mm 1fr'><div>{lab('Regular<br>크기별 본문')}</div><div>{wf}</div></div>
<div class='row grow' style='grid-template-columns:24mm 1fr'><div>{lab('Regular<br>폭 910 격자', " id='gridlab'")}</div><div class='cell' style='padding-right:2.6mm'><div class='stage' style='margin-top:0'><div class='s fit' id='grid' style="font:400 24pt/1.45 'FM';white-space:pre"></div></div></div></div>
{foot(7)}</section>""")

# 8쪽 쓰는 법과 라이선스
rows7 = [
    ('설정', "따로 할 것이 없다. 자간 0, 커닝 기본값, 오픈타입 메뉴도 기본값 그대로 둔다. 문맥 대체를 쓰지 않는 워드에서도, 쓰는 인디자인과 웹에서도 한국어 문장의 문장부호는 같은 높이로 나온다. 글의 언어를 한국어로 지정하든 안 하든 같다."),
    ('글꼴이 못 하는 것', "줄바꿈과 행간은 프로그램이 정한다. 웹에서는 word-break: keep-all; 한 줄로 어절 단위 줄바꿈을 켠다. 행간은 본문 기준 글자 크기의 170% 안팎, 9.5pt에 16.5pt를 권한다."),
    ('오픈타입 기능', f"kern: 로마자 쌍 커닝 {R['kern_pairs']:,}쌍. calt: 로마자가 든 괄호와 따옴표, 로마자 소문자 옆 줄표와 붙임표를 로마자 높이로. palt: 한글 비례 메트릭, 켜서 쓰는 선택. vert, vrt2: 세로쓰기. ljmo, vjmo, tjmo: 옛한글 자모 조합."),
    ('화면 힌트', "윈도와 리눅스 화면용 힌트. 한글, 한자, 로마자, 기호를 아홉 묶음으로 나눠 묶음마다 획 굵기 값을 따로 줬다. 인쇄와 맥 화면에서는 쓰이지 않는다."),
    ('글리프와 수치', f"글리프 {n_gl:,}개, 유니코드 {n_cp:,}자(한글 {n_han:,}자, 한자 {n_hj:,}자, 옛한글 자모, 로마자와 기호). 1,000유닛, 한글 폭 910, 세로쓰기 높이 1,000, 기본 줄 높이 {asc + dsc:,}({asc:,}과 −{dsc})."),
    ('라이선스', "SIL Open Font License 1.1. 인쇄, 웹, 영상, 로고, 임베딩에 무료로 쓰고, 고치고, 다시 배포할 수 있다. 글꼴 파일만 따로 팔 수는 없고, 고친 글꼴은 같은 라이선스로 배포해야 한다. 바탕인 본명조의 예약 글꼴 이름 'Source'는 고친 글꼴에 쓸 수 없어서 이름을 새로 붙였다."),
    ('바탕', "Source Han Serif KR 2.003 가변판. Adobe, Google 제작, 한국어 디자인 협력 산돌커뮤니케이션. Copyright 2017-2022 Adobe, with Reserved Font Name 'Source'."),
    ('펴낸 곳', "접힌프레스, 한하람디자인스튜디오 (notjust.co.kr). 방향과 판정은 한하람이 정했고, 윤곽 변환과 빌드는 AI(Claude)와 함께 했다."),
    ('판', f"{VER} ({DATE}) 굵기를 100부터 900까지 넓힌 가변판과 굵기별 고정 파일 아홉. 1.200 획 굵기를 본명조로 되돌림, 웹 브라우저에서 닫는 따옴표가 여는 쪽과 어긋나던 것을 바로잡음. 1.100 문장부호를 처음부터 한글 높이로 그리고 본명조 글자를 모두 넣음. 1.001 화면 힌트와 CID 구조. 1.000 첫 판."),
]
def code(t):
    for c in ("font-family: 'Folded Myeongjo';", 'word-break: keep-all;'):
        e = esc(c)
        t = t.replace(e, f'<code>{e}</code>')
    return re.sub(r'\b(kern|calt|palt|vert|vrt2|ljmo|vjmo|tjmo)\b', r'<code>\1</code>', t)
rows7_html = ''.join(
    f"<div class='row grow{' top' if i == 0 else ''}' style='grid-template-columns:30mm 1fr'><div>{lab(f'<b>{a}</b>')}</div>"
    f"<div><p class='s' data-tt data-hang data-rag style=\"font:400 10pt/17pt 'FM'\">{code(esc(b))}</p></div></div>" for i, (a, b) in enumerate(rows7))
P.append(f"""<section class='page p7'>
<div class='h'><span>쓰는 법과 라이선스</span><span>{VER}</span></div>
{rows7_html}
<div class='row' style='grid-template-columns:1fr'><div style='padding:2.6mm 2.6mm'><div class='s fit nw' data-fit='w' data-group='p7t' data-max='300' data-trim='0' style="font:700 108pt/1.08 'FM';letter-spacing:-0.02em">접힌명조</div></div></div>
{foot(8)}</section>""")

JS = open('/home/claude/scripts/specimen_layout.js', encoding='utf-8').read()
open(f'{SPEC}/index.html', 'w', encoding='utf-8').write(
    f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><style>{css}</style></head><body>{''.join(P)}"
    f"<script>const GRIDSRC = {json.dumps(GRIDSRC, ensure_ascii=False)};{JS}</script></body></html>")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SPEC))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
with sync_playwright() as p:
    try:
        b = p.chromium.launch()
    except Exception:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    pg = b.new_page()
    pg.goto(f'http://127.0.0.1:{httpd.server_address[1]}/index.html', wait_until='networkidle', timeout=300000)
    status = pg.evaluate("""async () => {
      for (const f of ['10pt BMJ', '10pt FM', 'bold 10pt FM', '100 10pt FMV', '900 10pt FMV', '10pt "Noto Sans CJK KR"']) { try { await document.fonts.load(f, '가A'); } catch (e) {} }
      await document.fonts.ready;
      return [...document.fonts].map(f => [f.family, f.weight, f.status]);
    }""")
    print('fonts', status)
    if any(s[2] != 'loaded' for s in status):
        raise SystemExit('font load failure')
    pg.emulate_media(media='print')
    rep = pg.evaluate('() => window.layout()')
    print('layout', json.dumps(rep, ensure_ascii=False))
    json.dump(rep, open(f'{SPEC}/layout_report.json', 'w'), ensure_ascii=False, indent=1)
    pg.pdf(path=f'{SPEC}/spec.pdf', prefer_css_page_size=True, print_background=True)
    b.close()
httpd.shutdown()
print('pdf ok')
