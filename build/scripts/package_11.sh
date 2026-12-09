#!/bin/bash
# 1.100 배포 묶음과 소스 묶음을 out/에 만든다
set -e
H=/home/claude; O="$H/out"; V=1.100
D="$O/접힌명조 $V"; S="$O/접힌명조 $V 소스"
rm -rf "$D"; mkdir -p "$D" "$S/scripts" "$S/data"
cp "$H/product11/FoldedMyeongjo-Regular.otf" "$H/product11/FoldedMyeongjo-Bold.otf" \
   "$H/product11/FoldedMyeongjo-Regular.woff2" "$H/product11/FoldedMyeongjo-Bold.woff2" \
   "$H/product11/OFL.txt" "$H/product11/README.md" "$D/"
cp "$H/product11/spec/spec.pdf" "$D/접힌명조 견본집 $V.pdf"
cp "$D/접힌명조 견본집 $V.pdf" "$O/"
for f in build_product.py fd_map.py hint_fonts.py geom.py calibrate.py make_product_specimen.py specimen_layout.js \
         verify_11.py shape_check.py render_11.py verify_hint.py measure_font.py provenance.py provenance_mismatch.py \
         similarity.py skeleton_sim.py hanja_weight.py render_hint_compare.py package_11.sh; do
  cp "$H/scripts/$f" "$S/scripts/"
done
cp "$H/product11/build.json" "$H/work/cal.json" "$H/work/hint11/fdmap.json" "$H/product11/spec/layout_report.json" "$S/data/"
for st in Regular Bold; do
  cp "$H/work/hint11/$st/privates.json" "$S/data/privates_$st.json"
  cp "$H/work/hint11/$st/stems.json" "$S/data/stems_$st.json"
  cp "$H/work/build11/gpos_$st.fea" "$S/data/gpos_$st.fea"
done
cp "$H/work/build11/calt_Regular.fea" "$S/data/calt.fea"
for f in hanja_cov.json plag_similarity.json plag_skeleton.json; do cp "$O/접힌명조 1.001 소스/data/$f" "$S/data/"; done
cd "$O"
rm -f "접힌명조 $V.zip" "접힌명조 $V 소스.zip"
zip -qr "접힌명조 $V.zip" "접힌명조 $V"
zip -qr "접힌명조 $V 소스.zip" "접힌명조 $V 소스"
ls -la "$O" | grep "$V"
