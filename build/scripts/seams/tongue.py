"""가변판: 어떤 마스터에서는 겹치고 어떤 마스터에서는 맞닿기만 하는 변. 한쪽 변을 이웃 조각 안으로 몇 단위 밀어 넣는다(혀).
보이는 윤곽은 그대로다. 필요 없는 마스터에서는 혀를 접어 둔다."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from join import *
from seams import seams
from solid import solid, thick, width
from geo import area2
from axis import at
from shapely.geometry import Polygon,LineString,Point
rd=lambda v:int(math.floor(v+.5))

def frame(a,b,j):
    """a의 처음 점을 원점으로 a를 따라가는 축(u)과 바깥 축(n). b의 끝점들을 그 축으로"""
    ax,ay=xy(a.p[0],j); bx,by=xy(a.p[1],j); L=math.hypot(bx-ax,by-ay)
    if L<1: return None
    ux,uy=(bx-ax)/L,(by-ay)/L; nx,ny=uy,-ux; f=lambda p:((p[0]-ax)*ux+(p[1]-ay)*uy,(p[0]-ax)*nx+(p[1]-ay)*ny)
    s,r=f(xy(b.p[1],j)),f(xy(b.p[0],j))
    if r[0]-s[0]<.5: return None
    k=(r[1]-s[1])/(r[0]-s[0]); gap=lambda t:s[1]+k*(t-s[0])
    return dict(o=(ax,ay),u=(ux,uy),n=(nx,ny),L=L,s=s[0],r=r[0],gap=gap,lo=max(0,s[0]),hi=min(L,r[0]))

def fit(P,F,lo,hi,h):
    """마스터 하나에서 혀의 두 끝 (P1,Q1). P: 처음 윤곽 다각형들. 검은 데서 벗어나면 None"""
    (ox,oy),(ux,uy),(nx,ny)=F['o'],F['u'],F['n']; at=lambda t,d:(ox+ux*t+nx*d,oy+uy*t+ny*d)
    ok=lambda t,d:cross_winding(P,*at(t,d))!=0
    g0,g1=max(0,F['gap'](lo)),max(0,F['gap'](hi)); W=hi-lo
    def end(t,g,sg):
        for s in (0,.3*h,.7*h,1.2*h,2*h,3*h):
            if s>W*.45: break
            T=t+sg*s; D=g+h
            if not(ok(T,D) and ok(T,D+.4) and ok(T-sg*.4,D)): continue
            z=True
            for q in (.35,.6,.85):
                d=D*q
                if d<g+.7: continue
                if not ok(t+sg*s*q-sg*.2,d): z=False; break
            if z: return T,D
        return None
    a=end(lo,g0,1); b=end(hi,g1,-1)
    if not a or not b or b[0]-a[0]<.8: return None
    for i in range(1,8):
        q=i/8
        if not ok(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q): return None
    return at(*a),at(*b)

def plan(g,P,A,B,need,wide,deep=(10,7,5,3.5,2.5)):
    """A 변에 다는 혀. 돌려주는 값: (얕은 쪽 깊이, 새 선분들, 혀의 바깥 끝 두 점) 또는 None. need: 맞닿은 마스터들, wide: 멀리 떨어진 마스터가 있는지"""
    k=g.k; a,b=A,B; F=[frame(a,b,j) for j in range(k)]
    if any(F[j] is None for j in need): return None
    st=all(F[j]['s']<=1.6 for j in need); en=all(F[j]['r']>=F[j]['L']-1.6 for j in need)   # 두 끝이 A의 끝과 같은지
    res=[]; least=99
    for j in range(k):
        f=F[j]; p0,q0=xy(a.p[0],j),xy(a.p[1],j)
        if f is None: res.append((p0,p0,q0,q0) if True else None); continue
        L=f['L']; lo=0 if st else None; hi=L if en else None
        # 엇갈린 변: 다른 마스터에서는 비율로 잡는다
        rel=[(max(0,F[i]['s'])/F[i]['L'],min(F[i]['L'],F[i]['r'])/F[i]['L']) for i in need]
        if lo is None: lo=f['lo'] if j in need else min(max(f['s'],0),L) if 0<f['s']<L else rel[0][0]*L
        if hi is None: hi=f['hi'] if j in need else min(max(f['r'],0),L) if 0<f['r']<L else rel[0][1]*L
        if hi-lo<1:
            if j in need: return None
            hi=min(L,lo+1); lo=max(0,hi-1)
        (ox,oy),(ux,uy)=f['o'],f['u']; M=p0 if st else (rd(ox+ux*lo),rd(oy+uy*lo)); N=q0 if en else (rd(ox+ux*hi),rd(oy+uy*hi))
        G=(f['gap'](lo)+f['gap'](hi))/2; got=None
        if j in need or (-14<G<=3.2 and f['lo']<=lo+1.6 and f['hi']>=hi-1.6):
            for h in ((1.2,) if wide and j in need else deep):
                if j not in need: h=min(h,5)
                got=fit(P[j],f,lo,hi,h)
                if got: break
            if got and j in need: least=min(least,h)
        if got is None:
            if j in need: return None
            res.append((M,M,N,N))
        else: res.append((M,tuple(map(rd,got[0])),tuple(map(rd,got[1])),N))
    cat=lambda i:tuple(v for r in res for v in r[i]); m0,m1,n1,n0=cat(0),cat(1),cat(2),cat(3); o=[]; cur=a.p[0]
    for z in ([] if st else [m0])+[m1,n1]+([] if en else [n0])+[a.p[1]]:
        if z!=cur: o.append(Seg((cur,z),a.m)); cur=z
    return least,o,(m1,n1)

MID=(-.9,-.7,-.5,-.3,-.12,.12,.3,.5,.7,.9)      # 마스터 사이에서 살펴볼 자리들

class Body:
    """사이 굵기의 꼴. 필요할 때 한 번만 셈한다"""
    def __init__(s,g): s.g=g; s.s={}; s.c={}
    def solid(s,t):
        if t not in s.s: s.s[t]=solid(at(s.g,t))
        return s.s[t]
    def closed(s,t):
        """폭 7단위 안쪽의 틈과 갈래를 메운 꼴. 이 안에 드는 것은 틈을 메운 것이고, 밖으로 나가는 것은 혹이다"""
        if t not in s.c: s.c[t]=s.solid(t).buffer(3.6,join_style='mitre').buffer(-3.62,join_style='mitre').buffer(.03)
        return s.c[t]

def lerp(p,t):
    if t==0: return p[0],p[1]
    j,t=(1,-t) if t<0 else (2,t); return p[0]+(p[2*j]-p[0])*t,p[1]+(p[2*j+1]-p[1])*t

def bulge(A,segs,body,ts=MID):
    """혀가 사이 굵기에서 밖으로 튀어나오는 두께(가장 심한 데)"""
    w=0
    for t in ts:
        q=[lerp(A.p[0],t)]+[lerp(s.p[1],t) for s in segs]; r=Polygon(q)
        if r.area<1.5: continue
        if area2(q)<0: return 99                          # 변의 방향이 마스터마다 달라 혀가 뒤집힌다. 꼴이 깎인다
        v=(r if r.is_valid else r.buffer(0)).difference(body.solid(t))
        if v.area<1.5 or not thick(v,.8): continue
        v=v.difference(body.closed(t))
        if v.area>1.5: w=max(w,width(v))
    return w

def ragged(S,p,q,T,more=0):
    """획 끝 p→q의 바깥쪽 틈이 다 닫히지도 뚜렷이 벌어지지도 않은 정도. more: 이만큼 더 넓은 데까지도 조금은 나쁘게 친다"""
    L=math.hypot(q[0]-p[0],q[1]-p[1])
    if L<1 or S.is_empty: return 0
    ux,uy=(q[0]-p[0])/L,(q[1]-p[1])/L; nx,ny=uy,-ux; n=z=0; far=T+more+.1
    for i in range(9):
        t=.3+(L-.6)*i/8; x,y=p[0]+ux*t,p[1]+uy*t; r=LineString([(x+nx*.02,y+ny*.02),(x+nx*far,y+ny*far)]).intersection(S)
        if not r.is_empty:
            d=r.distance(Point(x,y))
            if d>T+.1: z+=1
            elif d>.05: n+=1
    return 1 if n>1 else .4 if n else .3 if z>1 else 0

def rough(tip,body,TS,T):
    """혀 끝이 사이 굵기에서 남기는 어중간한 틈"""
    return sum(TS[t]*ragged(body.solid(t),lerp(tip[0],t),lerp(tip[1],t),T,1.2) for t in TS if t not in (-1,0,1))

def lick(g,P,T=3.2,left=None,TS={}):
    """남은 틈마다 혀를 단다. 단 수를 돌려준다. TS: 어중간한 틈이 남지 않아야 할 굵기들"""
    k=g.k; hit={}
    for j in range(k):
        for z in seams(plain(g,j),T=T): 
            key=tuple(sorted((z['a'],z['b']))); hit.setdefault(key,set()).add(j)
    used=set(); n=0; edits={}; body=Body(g)
    for (x,y),need in sorted(hit.items(),key=lambda t:-len(t[1])):
        if x in used or y in used: continue            # 다음 바퀴에
        a=g.contours[x[0]][x[1]]; b=g.contours[y[0]][y[1]]; F=[frame(a,b,j) for j in range(k)]
        wide=any(f is not None and f['hi']-f['lo']>1 and (f['gap'](f['lo'])+f['gap'](f['hi']))/2>3.6 for j,f in enumerate(F) if j not in need)
        C=[]
        for h in (10,7,5,3.5,2.5)+((14,18,24) if TS else ()):       # 깊은 것부터. 사이 굵기에서 튀어나오지도, 어중간한 틈을 남기지도 않는 첫째를 고른다
            for X,A,B in ((x,a,b),(y,b,a)):
                r=plan(g,P,A,B,need,wide,(h,))
                if r:
                    v=bulge(A,r[1],body)
                    if v<20: C.append((rough(r[2],body,TS,T)+.25*max(0,round(v,1)-1),-r[0],len(r[1]),X,r[1],v))
            if any(c[0]<.05 for c in C): break
        if not C:
            if left is not None: left.append((x,y,sorted(need)))
            continue
        c=min(C,key=lambda c:(round(c[0],1),c[1],c[2]))
        edits[c[3]]=c[4]; used|={x,y}; n+=1
    for (i,s),segs in sorted(edits.items(),reverse=True): g.contours[i][s:s+1]=segs
    return n
