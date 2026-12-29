"""고정 굵기: 합친 뒤에도 남은 획 끝 틈을 메운다. 획 끝을 상대 획 안으로 늘인 네모를 얹고 다시 합친다"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ends import *
from glyphs import Con,Seg,plain
from merge import merge
from pathops import PathOpsError

def fill(g,T=3.2,nick=0,torn=(),left=None,wedge=0):
    """고정 굵기(이미 합친 윤곽): 남은 획 끝 틈을 메운다. 메운 수를 돌려준다. torn: 끊어진 이음매(torn.py)"""
    n=0; dead=set()
    for _ in range(4):
        cs=plain(g); S=solid(cs); E=[e for e in ends(cs,S,T,nick,torn=torn,wedge=wedge) if tuple(R(v) for v in e['mid']) not in dead]; new=[]; got=[]
        for e in sorted(E,key=lambda e:(e['kind']!='실금',-e['L'],e['a'])):
            q=patch(cs,S,e)
            if q is None:
                dead.add(tuple(R(v) for v in e['mid']))
                if left is not None: left.append(e)
                continue
            p=Polygon(q).difference(S)
            if any(p.intersection(o).area>.5*p.area for o in got): continue      # 같은 홈의 맞은편 변
            m=g.contours[e['a'][0]][e['a'][1]].m; got.append(p); new.append(Con([Seg((q[i],q[(i+1)%4]),m) for i in range(4) if q[i]!=q[(i+1)%4]],m))
        if not new: break
        keep=list(g.contours)
        try:
            g.contours=keep+new; r=merge(g); n+=len(new)
        except PathOpsError:                                 # 한꺼번에 합치지 못하면 하나씩 얹고, 끝내 못 합치는 것은 메우지 않는다
            g.contours=keep; r=0
            for c in new:
                base=g.contours; g.contours=list(base)+[c]
                try: q=merge(g)
                except PathOpsError: q=0
                if q: r+=1; n+=1
                else: g.contours=base
        if not r: break
    return n
