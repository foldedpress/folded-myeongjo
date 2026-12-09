# 접힌명조 빌드 기록

배포본(OTF, WOFF2, 견본집)을 다시 만들 때 쓰는 스크립트와 측정값을 모았다. 글꼴 파일은 들어 있지 않다.

## 1.101

1.101은 1.100 배포본에서 GSUB의 문맥 대체(calt) 규칙만 고쳤다. `patch_calt_1101.py <1.100 폴더> <출력 폴더>`가 닫는 따옴표 규칙을 바꾸고 판 번호(head, name)를 올린다. 윤곽, 폭, 힌트, 커닝(CFF, hmtx, GPOS)은 1.100과 바이트까지 같다.

- 따옴표 짝 찾기(앞쪽 50자)는 여는 따옴표에서만 멈춘다. 1.100은 아포스트로피와 닫는 따옴표에서도 멈췄다.
- 여는 따옴표가 50자 안에 없을 때 닫는 따옴표를 로마자 높이로 내리는 마지막 규칙은 앞에 글자가 50개 넘게 있을 때만 건다. 웹 브라우저는 한 문단을 한글 부분과 로마자 부분으로 나눠 짜서, 1.100에서는 한글 바로 뒤의 여는 따옴표는 한글 높이에 남고 닫는 따옴표만 이 규칙에 걸려 내려왔다.
- 로마자 단어 안의 아포스트로피(로마자 사이의 ’)는 늘 내린다.
- `build_product.py`와 `data/calt.fea`도 같은 규칙으로 고쳤다. 고친 `calt.fea`를 이름 방식 중간본에 붙여 짜면 1.101 배포본의 calt와 글리프 번호까지 같은 규칙이 나온다.
- `quote_check_1101.py <OTF>`: HarfBuzz로 따옴표, 괄호, 붙임표의 높이를 본다. 한 줄로 짤 때(인디자인)와 브라우저처럼 한글 부분과 로마자 부분을 따로 짤 때를 함께 본다.

## 바탕 글꼴

- Source Han Serif KR 2.003 가변판 `SourceHanSerifKR-VF.otf`: 모든 윤곽, 글자 목록, GSUB, GPOS, 세로쓰기 값의 바탕
- Source Han Serif KR 2.003 정적 Regular: 힌트 묶음(FD) 이름과 비교 기준
- 둘 다 Adobe의 source-han-serif 저장소에서 SIL OFL 1.1로 받는다.

## 순서

1. `calibrate.py`: 굵기 단계마다 한글 세로획(ㅣ)과 가로획(ㅡ) 굵기를 재서 `cal.json`을 만든다.
2. `build_product.py <가변판 경로> <출력 폴더>`: Regular와 Bold를 만든다(`FM_STYLE=Regular`처럼 하나만 고를 수 있다). 이름 방식 CFF이고 힌트는 없다.
   - 본명조 KR의 글리프 24,910개를 같은 순서로 모두 옮기고, 문장부호 대체 글리프 11개(`.lat`)를 뒤에 붙인다.
   - 글리프마다 갈래를 나눠 줄인다. 한글(han)은 가로 95%, 세로 98%로 줄여 폭 910에 광학 중심을 맞춘다. 옛한글 자모(jcell, jover)는 조합이 어긋나지 않게 칸 기준으로 같은 비율만 적용한다. 전각(fw, fover, half)은 91%, 비례 글자(lat)는 가로만 95%로 줄인다. 폭 1,000인 글자만 전각으로 본다.
   - 괄호, 대괄호, 따옴표, 줄표, 붙임표는 한글 높이로 올린 모양을 기본 글리프로 두고, 원래 높이를 `.lat`로 남긴다.
   - 본명조의 GSUB를 그대로 옮기고 문맥 대체(calt)만 바꾼다. 여는 괄호와 따옴표는 로마자 앞에서, 닫는 쪽은 앞쪽 50자 안의 여는 쪽을 따라, 줄표와 붙임표는 로마자 소문자 옆에서 `.lat`로 바뀐다.
   - GPOS(kern, palt, halt, vpal, vhal, vkrn, mark, vert)와 BASE 값은 글리프마다 같은 변환을 거쳐 다시 쓴다. 한글 비례 메트릭은 새로 잰다. 세로 폭과 VORG는 본명조 값을 쓴다.
3. `fd_map.py <빌드 결과> <정적 Regular> <classes json> <fdmap.json>`: 글리프마다 본명조 FD 이름과 갈래를 붙인다.
4. `hint_fonts.py <Regular|Bold>`: 묶음별 획 굵기를 otfstemhist로 재고, 본명조와 같은 CID 구조(아홉 묶음)로 바꾼다. 이어서 otfautohint로 힌트를 넣고, cffsubr로 압축하고, WOFF2를 만든다.
5. `make_product_specimen.py`와 `specimen_layout.js`: 견본집 PDF를 크롬으로 뽑는다.

## 검수

- `verify_11.py`: 본명조와 글자 목록, 1.001과 폭, 문장부호 높이, 로마자 기준선, 표와 기능을 대조한다.
- `shape_check.py`: HarfBuzz로 짠 문장 25개에서 괄호, 따옴표, 줄표가 문맥 대체를 켰을 때와 껐을 때 어떤 높이로 나오는지 본다.
- `render_11.py`: 문장부호 높이, 로마자 기준선, 새로 들어온 글자, 옛한글, 세로쓰기를 그림으로 뽑는다.
- `verify_hint.py`: 빌드 결과와 배포본의 윤곽, 폭, cmap, GSUB와 GPOS가 같은지 보고, 힌트 적용률을 센다.
- 1.000 때의 출처 대조와 닮음 측정(`provenance.py`, `similarity.py`, `skeleton_sim.py`)은 윤곽 변환이 같아서 다시 돌리지 않았다.

## 필요한 것

Python 3.13, fontTools 4.67, afdko 5.0.1(otfautohint, otfstemhist), cffsubr, brotli, uharfbuzz, playwright와 크롬.

스크립트 안의 `/home/claude/...` 경로는 작업한 환경 그대로다. 다른 곳에서 돌릴 때는 고쳐야 한다.
