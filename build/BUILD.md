# 접힌명조 1.001 빌드 기록

배포본(OTF, WOFF2, 견본집)을 다시 만들 때 쓰는 스크립트와 측정값을 모았다. 글꼴 파일은 들어 있지 않다.

## 바탕 글꼴

- Source Han Serif KR 2.003 가변판 `SourceHanSerifKR-VF.otf`: 모든 윤곽의 바탕
- Source Han Serif KR 2.003 정적 Regular: 힌트 묶음(FD) 이름과 비교 기준
- 둘 다 Adobe의 source-han-serif 저장소에서 SIL OFL 1.1로 받는다.

## 순서

1. `calibrate.py`: 굵기 단계마다 한글 세로획(ㅣ)과 가로획(ㅡ) 굵기를 재서 `cal.json`을 만든다.
2. `build_product.py <가변판 경로> <출력 폴더>`: Regular와 Bold 1.000을 만든다. 이름 방식 CFF이고 힌트는 없다. 한글은 가로 95%, 세로 98%로 줄이고, 폭 910에 광학 중심을 맞춘다. 한자와 전각 기호는 91%로 줄인다. 로마자는 가로만 95%로 줄인다. 괄호, 따옴표, 줄표의 문맥 대체(calt), 한글 비례 메트릭(palt), 로마자 쌍 커닝(kern)을 넣는다.
3. `fd_map.py`: 글리프마다 본명조 FD 이름과 변환 갈래(han, fw, lat)를 붙여 `fdmap.json`을 만든다.
4. `hint_fonts.py <Regular|Bold>`: 묶음별 획 굵기를 otfstemhist로 재고, 본명조와 같은 CID 구조(아홉 묶음)로 바꾼다. 이어서 otfautohint로 힌트를 넣고, cffsubr로 압축하고, WOFF2를 만든다. 결과는 1.001이다.
5. `make_product_specimen.py`와 `specimen_layout.js`: 견본집 PDF를 크롬으로 뽑는다. 큰 글자는 잉크 기준으로 칸에 맞추고, 라벨과 첫 줄의 윗선을 맞추고, 문단 줄 끝을 고르고, 여는 문장부호를 내어 건다.

## 검수

- `verify_hint.py`: 1.000과 1.001의 윤곽, 폭, cmap, GSUB와 GPOS가 같은지 보고, 힌트 적용률을 센다.
- `provenance.py`, `provenance_mismatch.py`: 모든 글리프가 본명조 같은 글자의 점 구조에서 나왔는지 대조한다.
- `similarity.py`, `skeleton_sim.py`: 김정철명조, 나눔명조, 고운바탕, 함렛과 잉크 겹침, 골격 거리를 잰다.
- `hanja_weight.py`: 한자 가로획 굵기와 한글 대비 잉크 농도를 잰다.
- 측정 결과는 `data/` 안에 있다.

## 필요한 것

Python 3.13, fontTools 4.67, afdko 5.0.1(otfautohint, otfstemhist), cffsubr, brotli, playwright와 크롬, scikit-image(검수용).

스크립트 안의 `/home/claude/...` 경로는 작업한 환경 그대로다. 다른 곳에서 돌릴 때는 고쳐야 한다.
