"""고정 굵기: 이은 뒤 겹친 조각을 한 덩어리로 합친다(pathops). 마스크는 원래 선분을 찾아 물려준다."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from join import *
from geo import flat, area2
from solid import solid, thick
from pathops import Path, PathVerb, FillType, simplify
from shapely.geometry import Polygon
import shapely

def bbox(c):
    xs=[p[0] for s in c for p in s.p]; ys=[p[1] for s in c for p in s.p]; return min(xs),min(ys),max(xs),max(ys)

def clusters(cs):
    """감싸는 네모가 겹치는 윤곽끼리 묶는다"""
    B=[bbox(c) for c in cs]; par=list(range(len(cs)))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    for i in range(len(cs)):
        for j in range(i):
            a,b=B[i],B[j]
            if a[0]<=b[2]+1 and b[0]<=a[2]+1 and a[1]<=b[3]+1 and b[1]<=a[3]+1: par[f(i)]=f(j)
    g={}
    for i in range(len(cs)): g.setdefault(f(i),[]).append(i)
    return list(g.values())

def at(p,t):
    if len(p)==2: return p[0][0]+(p[1][0]-p[0][0])*t,p[0][1]+(p[1][1]-p[0][1])*t
    u=1-t; a,b,c,d=u*u*u,3*u*u*t,3*u*t*t,t*t*t
    return a*p[0][0]+b*p[1][0]+c*p[2][0]+d*p[3][0],a*p[0][1]+b*p[1][1]+c*p[2][1]+d*p[3][1]

def near(p,x,y):
    """점에서 선분(곡선)까지 거리"""
    if len(p)==2:
        (ax,ay),(bx,by)=p; dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy; t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L)) if L else 0
        return math.hypot(ax+dx*t-x,ay+dy*t-y)
    best=9e9; bt=0
    for i in range(17):
        q=at(p,i/16); d=(q[0]-x)**2+(q[1]-y)**2
        if d<best: best=d; bt=i/16
    w=1/16
    for _ in range(12):
        w/=2
        for t in (bt-w,bt+w):
            if 0<=t<=1:
                q=at(p,t); d=(q[0]-x)**2+(q[1]-y)**2
                if d<best: best=d; bt=t
    return math.sqrt(best)

def overlapped(cs):
    """합칠 것이 있는지: 윤곽끼리 만나거나 스스로 겹치는지"""
    P=[]
    for c in cs:
        q=flat(c,8)
        if len(q)<3: return True
        p=Polygon(q)
        if not p.is_valid: return True
        P.append(p)
    for i in range(len(P)):
        for j in range(i):
            if P[i].intersects(P[j]):
                if P[i].boundary.intersects(P[j].boundary): return True
                if (area2(flat(cs[i],8))>0)==(area2(flat(cs[j],8))>0): return True       # 안에 통째로 든 같은 방향 조각
    return False

R=lambda v:int(math.floor(v+.5))
def unite(con):
    """윤곽 묶음 → 합친 윤곽들. 안 되면 None"""
    p=Path(fillType=FillType.WINDING); pen=p.getPen()
    for c in con:
        pen.moveTo(c[0].p[0])
        for s in c:
            if s.line: pen.lineTo(s.p[1])
            else: pen.curveTo(*s.p[1:])
        pen.closePath()
    p.simplify(fix_winding=True,keep_starting_points=True,clockwise=False)
    org=[(s.p,s.m,(min(q[0] for q in s.p)-.6,min(q[1] for q in s.p)-.6,max(q[0] for q in s.p)+.6,max(q[1] for q in s.p)+.6)) for c in con for s in c]; masks={m for _,m,_ in org}
    one=next(iter(masks)) if len(masks)==1 else None; exact={(o[0][0],o[0][-1],len(o[0])):o[1] for o in org}; whole={(o[0][0],o[0][-1]):o[0] for o in org if len(o[0])==4}
    def mask(q):
        if len(masks)==1: return one
        e=exact.get((q[0],q[-1],len(q)))
        if e is not None: return e
        x,y=at(q,.5); b=9e9; r=None
        for o,m,B in org:
            if B[0]<=x<=B[2] and B[1]<=y<=B[3] and len(o)==len(q):
                d=near(o,x,y)
                if d<b: b=d; r=m
        if r is None:
            for o,m,B in org:
                d=near(o,x,y)
                if d<b: b=d; r=m
        return r
    out=[]; cur=None; start=None; con2=None
    def end():
        nonlocal con2
        if con2 is not None:
            if cur!=start: con2.append((cur,start))
            if con2: out.append(con2)
        con2=None
    for verb,pts in p:
        if verb==PathVerb.MOVE: end(); cur=start=pts[0]; con2=[]
        elif verb==PathVerb.LINE: con2.append((cur,pts[0])); cur=pts[0]
        elif verb==PathVerb.CUBIC: con2.append((cur,)+tuple(pts)); cur=pts[-1]
        elif verb==PathVerb.QUAD:                                   # 스키아가 차수를 낮춘 곡선. 원래 곡선이면 그 손잡이를 그대로 쓴다
            q,e=pts; con2.append((cur,(cur[0]+2/3*(q[0]-cur[0]),cur[1]+2/3*(q[1]-cur[1])),(e[0]+2/3*(q[0]-e[0]),e[1]+2/3*(q[1]-e[1])),e)); cur=e
        elif verb==PathVerb.CLOSE: end()
        else: return None
    end(); res=[]
    for c in out:
        r=Con()
        for q in c:
            z=tuple((R(x),R(y)) for x,y in q); m=mask(q)
            if len(z)==4:                                           # 잘리지 않은 곡선은 원래 점으로
                w=whole.get((z[0],z[3])); v=whole.get((z[3],z[0]))
                if w and near(w,*at(q,.5))<.3: z=w
                elif v and near(v,*at(q,.5))<.3: z=v[::-1]
            if len(z)==4 and z[0]==z[1] and z[2]==z[3]: z=(z[0],z[3])
            if z[0]==z[-1] and (len(z)==2 or len(set(z))==1): continue
            r.append(Seg(z,m))
        r=tidy(r,1)
        if r: res.append(r)
    return res

def thin(c,w=3.2):
    """흰 속 윤곽이 w보다 얇기만 한지"""
    q=flat(plainc(c),8)
    if len(q)<3: return True
    p=Polygon(q)
    if not p.is_valid: p=shapely.make_valid(p)
    return p.buffer(-w/2,join_style='mitre').is_empty

def plainc(c): return [s.p for s in c]

def intact(a,cs):
    """합친 윤곽 cs가 합치기 전의 꼴 a와 같은지. 실금을 메운 만큼(3.2단위)과 반올림만 봐준다"""
    b=solid([plainc(c) for c in cs]); return not thick(b.difference(a),3.4) and not thick(a.difference(b),1.3)

def drop(cs):
    """합치고 남은 가는 흰 속 윤곽을 버린다"""
    return [c for c in cs if not (area2(flat(plainc(c),8))<=0 and thin(c))]

def pick(a,u):
    """가는 흰 속 윤곽을 버린 것, 안 버린 것 가운데 꼴이 그대로인 것"""
    if u is None: return None
    for r in (drop(u),u):
        if intact(a,r): return r

def careful(con,tries=16):
    """한꺼번에 합치다 꼴이 망가지는 묶음(스키아가 가끔 획을 잃어버린다): 하나씩 더하면서 그때마다 꼴을 확인한다.
    차례를 바꿔 가며 해 보고, 끝내 안 합쳐지는 윤곽은 겹친 채로 남긴다"""
    import random
    base=[]
    for c in con:
        r=[c]
        if len(flat(plainc(c),8))>2 and not Polygon(flat(plainc(c),12)).is_valid:       # 스스로 겹친 윤곽부터 푼다
            u=unite([c])
            if u and intact(solid([plainc(c)]),u): r=u
        base+=r
    if not intact(solid([plainc(c) for c in con]),base): base=list(con)      # 따로 풀면 꼴이 달라지는 묶음은 그대로 둔 채 더한다
    n=len(base); u=unite(base); a=solid([plainc(c) for c in base])
    if u is not None and intact(a,u): return u,0
    best=None; order=list(range(n))
    for k in range(tries):
        u=[]; got=[]; left=[]
        for i in order:
            v=unite(u+[base[i]])
            if v is not None and intact(solid([plainc(base[j]) for j in got]+[plainc(base[i])]),v): u=v; got.append(i)
            else: left.append(i)
        if best is None or len(left)<best[1]: best=u+[base[i] for i in left],len(left)
        if not left: break
        order=left+[i for i in order if i not in left] if k%2==0 else random.Random(k).sample(range(n),n)
    return best

STAT={'다시 합친 묶음':0,'겹친 채 남긴 윤곽':0}
def merge(g,log=None):
    """g(고정 굵기)를 합친다. 바뀌었으면 True"""
    new=[]; ch=False
    for ids in clusters(g.contours):
        con=[g.contours[i] for i in ids]; pc=[plainc(c) for c in con]
        if not overlapped(pc): new+=[(i,c) for i,c in zip(ids,con)]; continue
        a=solid(pc); u=unite(con); r=pick(a,u)
        if r is None:
            u,left=careful(con); r=pick(a,u); STAT['다시 합친 묶음']+=1; STAT['겹친 채 남긴 윤곽']+=left
            if r is None: raise ValueError('합치면 꼴이 달라짐')
        new+=[(ids[0],c) for c in r]; ch=True
    if ch: g.contours=[c for _,c in sorted(new,key=lambda t:t[0])]
    return ch
