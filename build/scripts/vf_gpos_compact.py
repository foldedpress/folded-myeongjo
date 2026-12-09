# 가변판 GPOS에서 잘게 쪼개진 SinglePos 룩업(한글 비례 메트릭 등)을 Format 2 서브테이블 몇 개로 다시 묶는다
# varLib가 값마다 Format 1 서브테이블을 만들어 룩업 하나에 수천 개가 생기면 오프셋이 넘친다
import copy
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.otBase import ValueRecord

CHUNK = 1500


def compact_singlepos(font, min_subtables=50):
    G = font['GPOS'].table
    gid = font.getReverseGlyphMap()
    report = []
    for li, lk in enumerate(G.LookupList.Lookup):
        ext = lk.LookupType == 9
        subs = [s.ExtSubTable if ext else s for s in lk.SubTable]
        if not subs or subs[0].LookupType != 1 or len(subs) < min_subtables:
            continue
        vals, fmt = {}, 0
        for s in subs:
            fmt |= s.ValueFormat
            glyphs = s.Coverage.glyphs
            for i, g in enumerate(glyphs):
                if g in vals:
                    continue
                vals[g] = s.Value if s.Format == 1 else s.Value[i]
        order = sorted(vals, key=lambda g: gid[g])
        new = []
        for k in range(0, len(order), CHUNK):
            part = order[k:k + CHUNK]
            st = ot.SinglePos(); st.Format = 2; st.LookupType = 1
            st.Coverage = ot.Coverage(); st.Coverage.glyphs = part
            st.ValueFormat = fmt
            recs = []
            for g in part:
                v = vals[g]
                r = ValueRecord(fmt)
                for name in ('XPlacement', 'YPlacement', 'XAdvance', 'YAdvance'):
                    if hasattr(r, name):
                        setattr(r, name, getattr(v, name, 0) or 0)
                for name in ('XPlaDevice', 'YPlaDevice', 'XAdvDevice', 'YAdvDevice'):
                    if hasattr(r, name):
                        setattr(r, name, getattr(v, name, None))
                recs.append(r)
            st.Value = recs; st.ValueCount = len(recs)
            if ext:
                e = ot.ExtensionPos(); e.Format = 1; e.ExtensionLookupType = 1; e.ExtSubTable = st
                new.append(e)
            else:
                new.append(st)
        report.append((li, len(subs), len(new), len(order)))
        lk.SubTable = new; lk.SubTableCount = len(new)
    return report
