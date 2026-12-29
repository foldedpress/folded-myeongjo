"""실금 찾기(윤곽으로). 서로 거꾸로 가는 곧은 변 둘이 붙어 있고, 다른 조각으로 덮여 있지 않은 곳.
한 짝: dict(kind, a=(i,k), b=(j,m), lo, hi, g=(처음 틈, 끝 틈), bare=드러난 길이, mid=가운데 점)  틈이 0이면 딱 맞댐, 음수면 그만큼 겹침"""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import flat, area2
from bisect import bisect

def cross_winding(polys, x, y):
    """점의 감김수. polys: 점 목록들"""
    w=0
    for P,(x0,y0,x1,y1) in polys:
        if not (y0<=y<=y1) or x>x1: continue
        px,py=P[-1]
        for qx,qy in P:
            if (py<=y)!=(qy<=y):
                t=px+(y-py)*(qx-px)/(qy-py)
                if t>x: w+=1 if qy>py else -1
            px,py=qx,qy
    return w

def prep(cs, steps=8):
    o=[]
    for c in cs:
        P=flat(c,steps)
        if len(P)<3: o.append(None); continue
        xs=[p[0] for p in P]; ys=[p[1] for p in P]; o.append((P,(min(xs),min(ys),max(xs),max(ys))))
    return o

def showing(allp, x, y, nx, ny, g):
    """맞닿은 변(가운데 x,y / 바깥 방향 n / 틈 g)가 비어 보이는지. 가운데가 비었거나, 두 쪽 모두 한 겹뿐이면 드러난 것"""
    if g>.5: return cross_winding(allp,x,y)==0
    d=.8+abs(g)/2
    return min(abs(cross_winding(allp,x+nx*d,y+ny*d)),abs(cross_winding(allp,x-nx*d,y-ny*d)))<=1

def seams(cs, T=3.2, neg=-1.6, minov=3.0, minlen=2.0, polys=None, need=2.0, only=None):
    """need: 드러난 길이가 이보다 짧으면 실금으로 세지 않는다. only: 이 변들이 낀 짝만 본다"""
    E=[]
    for i,c in enumerate(cs):
        for k,s in enumerate(c):
            if len(s)==2:
                (x0,y0),(x1,y1)=s; L=math.hypot(x1-x0,y1-y0)
                if L>=minlen: E.append((i,k,x0,y0,x1,y1,L))
    out=[]
    if len(E)<2: return out
    if polys is None: polys=prep(cs)
    for a in range(len(E)):
        i,k,ax,ay,bx,by,L=E[a]; ux,uy=(bx-ax)/L,(by-ay)/L; nx,ny=uy,-ux
        for b in range(a+1,len(E)):
            j,m,cx,cy,dx,dy,M=E[b]
            if only is not None and (i,k) not in only and (j,m) not in only: continue
            dot=(dx-cx)*ux+(dy-cy)*uy
            if dot>-0.5*M: continue
            # 빠른 거르기: 자리
            if min(cx,dx)>max(ax,bx)+T or max(cx,dx)<min(ax,bx)-T or min(cy,dy)>max(ay,by)+T or max(cy,dy)<min(ay,by)-T: continue
            t0=(dx-ax)*ux+(dy-ay)*uy; t1=(cx-ax)*ux+(cy-ay)*uy
            lo,hi=max(0,t0),min(L,t1)
            if hi-lo<minov: continue
            g=lambda t:(dx+(cx-dx)*(t-t0)/(t1-t0)-ax)*nx+(dy+(cy-dy)*(t-t0)/(t1-t0)-ay)*ny
            g0,g1=g(lo),g(hi)
            if max(g0,g1)>T or min(g0,g1)<neg: continue
            if i==j and (m-k)%len(cs[i]) in (1,len(cs[i])-1) and max(g0,g1)<.05: continue      # 이어진 두 변이 살짝 접힌 검은 가시
            if max(g0,g1)>.5 and min(g0,g1)<.3 and hi-lo<4*max(g0,g1): continue      # 두 획이 벌어지며 갈라지는 자연스러운 갈래
            # 드러난 길이: 틈 가운데를 따라가며 다른 조각 안에 1단위보다 깊이 들어 있는지 본다
            n=max(3,int((hi-lo)/3)); bare=0; allp=[p for p in polys if p]
            for z in range(n):
                t=lo+(hi-lo)*(z+.5)/n; e=g(t); x=ax+ux*t+nx*e/2; y=ay+uy*t+ny*e/2
                if showing(allp,x,y,nx,ny,e): bare+=(hi-lo)/n
            if bare<need: continue
            full=math.hypot(ax-dx,ay-dy)<=T and math.hypot(bx-cx,by-cy)<=T
            out.append(dict(kind='full' if full else 'part',a=(i,k),b=(j,m),lo=lo,hi=hi,g=(g0,g1),bare=bare,mid=(ax+ux*(lo+hi)/2,ay+uy*(lo+hi)/2),L=(L,M)))
    return out
