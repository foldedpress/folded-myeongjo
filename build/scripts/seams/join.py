"""맞댄 변 잇기. 고정 굵기(마스터 하나)와 가변판(마스터 셋)을 같은 길로 고친다.
서로 거꾸로 가는 곧은 변 a: P→Q 와 b: R→S 가 맞닿아 있으면 두 변을 지우고 P→S, R→Q 로 잇는다.
감김수로 보면 두 변 사이의 가는 틈만 메워지는 셈이라, 다른 곳의 모양은 그대로다."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glyphs import *
from seams import prep, showing, cross_winding

def _d(p,q,j): return math.hypot(p[2*j]-q[2*j],p[2*j+1]-q[2*j+1])
def far(p,q,k): return max(_d(p,q,j) for j in range(k))

def contact(a,b,k,T,neg,minov,snap):
    """마스터마다 맞닿아 있으면 (틈의 최댓값, 최솟값, 꽉 맞댐인지)"""
    P,Q=a.p; R,S=b.p; G=-9; g=9; full=far(P,S,k)<=snap and far(Q,R,k)<=snap
    for j in range(k):
        ax,ay=P[2*j],P[2*j+1]; ux,uy=Q[2*j]-ax,Q[2*j+1]-ay; L=math.hypot(ux,uy)
        if L<1.5: return None
        ux/=L; uy/=L; rx,ry,sx,sy=R[2*j]-ax,R[2*j+1]-ay,S[2*j]-ax,S[2*j+1]-ay
        ts=sx*ux+sy*uy; tr=rx*ux+ry*uy
        if tr-ts<1.5: return None
        lo=max(0,ts); hi=min(L,tr)
        if hi-lo<minov: return None
        gs=sx*uy-sy*ux; gr=rx*uy-ry*ux; f=(gr-gs)/(tr-ts)
        if abs(f)>0.6: return None
        g0=gs+f*(lo-ts); g1=gs+f*(hi-ts); G=max(G,g0,g1); g=min(g,g0,g1)
    if full or (G<=T and g>=neg): return G,g,full
    return None

def moved(s,end,q):
    """선분의 한 끝을 q로 옮긴다. 곡선이면 손잡이도 같이"""
    p=list(s.p); i=-1 if end else 0; d=[v-u for u,v in zip(p[i],q)]
    if any(d) and len(p)==4:
        h=2 if end else 1; p[h]=tuple(u+v for u,v in zip(p[h],d))
    p[i]=tuple(q); return Seg(p,s.m)

def harm(s,end,q,k):
    """끝을 q로 옮길 때 그 선분이 옆으로 밀리는 정도. 곧게 서거나 누운 변을 기울이면 더 크게 친다"""
    h=0; p=s.p; e=p[-1] if end else p[0]; o=(p[-2] if end else p[1])
    for j in range(k):
        dx,dy=q[2*j]-e[2*j],q[2*j+1]-e[2*j+1]
        if not dx and not dy: continue
        tx,ty=e[2*j]-o[2*j],e[2*j+1]-o[2*j+1]; L=math.hypot(tx,ty)
        if L<1e-6: h=max(h,math.hypot(dx,dy)); continue
        w=abs(dx*ty-dy*tx)/L
        if s.line and L>12 and ((tx==0 and dx) or (ty==0 and dy)): w*=4
        h=max(h,w)
    return h

def foot(p,u,v,j):
    """점 p에서 u→v 줄에 내린 발(마스터 j)"""
    ax,ay=u[2*j],u[2*j+1]; dx,dy=v[2*j]-ax,v[2*j+1]-ay; L=dx*dx+dy*dy; t=((p[2*j]-ax)*dx+(p[2*j+1]-ay)*dy)/L
    return ax+dx*t,ay+dy*t,t*math.sqrt(L)

def bridge(P,S,a,b,k,log,start):
    """P→S 를 잇는 선분들. start: a의 처음 쪽(P,S)인지 끝 쪽(R,Q)인지"""
    # 드러난 쪽: S가 a의 안쪽에 있으면 a의 나머지, P가 b의 안쪽에 있으면 b의 나머지
    if start: A,B,x,y=a.p,b.p,P,S          # x=P(a의 처음) y=S(b의 끝)
    else: A,B,x,y=b.p,a.p,P,S              # x=R(b의 처음) y=Q(a의 끝)
    # x는 A의 처음 점, y는 B의 끝 점. y를 A에 내린 발의 자리 t>0 이면 A가 드러난 것
    ts=[foot(y,A[0],A[1],j) for j in range(k)]
    ona=sum(t for *_,t in ts)>0
    mask=(a if start else b).m if ona else (b if start else a).m
    if ona: F=[(fx,fy) for fx,fy,_ in ts]; d=max(math.hypot(fx-y[2*j],fy-y[2*j+1]) for j,(fx,fy) in enumerate(F))
    else:
        F=[foot(x,B[0],B[1],j)[:2] for j in range(k)]; d=max(math.hypot(fx-x[2*j],fy-x[2*j+1]) for j,(fx,fy) in enumerate(F))
    if d<=0.75: return [Seg((x,y),mask)]
    f=tuple(int(math.floor(v+.5)) for q in F for v in q); log.append(d)
    o=[]
    if f!=tuple(x): o.append(Seg((x,f),mask))
    if f!=tuple(y): o.append(Seg((f,y),mask))
    return o

def spur(a,b,k,T,polys):
    """a 다음에 바로 b가 거의 같은 줄로 되돌아온다. 흰 홈이면 너비가 T 안쪽이고 길이가 너비의 네 곱을 넘을 때, 검은 가시면 두 쪽이 모두 채워져 있을 때만 접는다"""
    P,Q=a.p; Z=b.p[1]
    for j in range(k):
        ax,ay=P[2*j],P[2*j+1]; ux,uy=Q[2*j]-ax,Q[2*j+1]-ay; L=math.hypot(ux,uy); vx,vy=Z[2*j]-Q[2*j],Z[2*j+1]-Q[2*j+1]; M=math.hypot(vx,vy)
        if L<1.5 or M<1.5: return False
        ux/=L; uy/=L; m=min(L,M); g=((vx*uy-vy*ux)/M)*m            # 짧은 쪽 끝에서 잰 너비. +면 흰 홈
        if vx*ux+vy*uy>=0: return False
        if abs(g)<=.05: continue
        if g>0:
            if g>T or m<4*g: return False
        else:
            if -g>1.6 or polys is None: return False
            nx,ny=uy,-ux; t=L-m*.5; x,y=ax+ux*t+nx*g/4,ay+uy*t+ny*g/4; d=1.2-g
            if min(abs(cross_winding(polys[j],x+nx*d,y+ny*d)),abs(cross_winding(polys[j],x-nx*d,y-ny*d)))<1: return False
    return True

def shown(P,a,b,k):
    """어느 마스터에서든 맞닿은 변이 드러나 보이는지. P: 마스터마다 처음 윤곽의 다각형"""
    for j in range(k):
        p,q=a.p; r,s=b.p; ax,ay=p[2*j],p[2*j+1]; ux,uy=q[2*j]-ax,q[2*j+1]-ay; L=math.hypot(ux,uy); ux/=L; uy/=L; nx,ny=uy,-ux
        ts=(s[2*j]-ax)*ux+(s[2*j+1]-ay)*uy; tr=(r[2*j]-ax)*ux+(r[2*j+1]-ay)*uy; gs=(s[2*j]-ax)*nx+(s[2*j+1]-ay)*ny; gr=(r[2*j]-ax)*nx+(r[2*j+1]-ay)*ny
        lo,hi=max(0,ts),min(L,tr); f=(gr-gs)/(tr-ts); n=max(3,int((hi-lo)/6)); c=0
        for z in range(n):
            t=lo+(hi-lo)*(z+.5)/n; e=gs+f*(t-ts)
            if showing(P[j],ax+ux*t+nx*e/2,ay+uy*t+ny*e/2,nx,ny,e): c+=1
        if c*(hi-lo)/n>=2: return True
    return False

def join(g,T=1.6,neg=-1.6,minov=3.0,snap=1.6,log=None,polys=None):
    """이은 곳의 수를 돌려준다. g.contours를 바꾼다"""
    k=g.k; S={}; nxt={}; prv={}; idx=0; smask={}; order=[]
    for c in g.contours:
        ids=[]
        for s in c: S[idx]=s; ids.append(idx); idx+=1
        for u,v in zip(ids,ids[1:]+ids[:1]): nxt[u]=v; prv[v]=u
        smask[ids[0]]=getattr(c,'m',None); order+=ids
    box=lambda s:(min(s.p[0][0],s.p[1][0]),min(s.p[0][1],s.p[1][1]),max(s.p[0][0],s.p[1][0]),max(s.p[0][1],s.p[1][1]))
    L=[i for i in S if S[i].line and far(S[i].p[0],S[i].p[1],k)>=2]; B={i:box(S[i]) for i in L}
    n=0; log=log if log is not None else []; new=set(L); alive=set(S)
    def pairs(xs,ys):
        o=[]
        for x in xs:
            a=S[x]; bx=B[x]; dx,dy=a.p[1][0]-a.p[0][0],a.p[1][1]-a.p[0][1]
            for y in ys:
                if y==x or (y in xs and y<x): continue
                by=B[y]
                if by[0]>bx[2]+4 or by[2]<bx[0]-4 or by[1]>bx[3]+4 or by[3]<bx[1]-4: continue
                b=S[y]
                if dx*(b.p[1][0]-b.p[0][0])+dy*(b.p[1][1]-b.p[0][1])>=0: continue
                if nxt[x]==y or nxt[y]==x:
                    c=spur(a,b,k,T,polys) if nxt[x]==y else spur(b,a,k,T,polys)
                    if c: o.append((0,0,0,x,y))
                    continue
                c=contact(a,b,k,T,neg,minov,snap)
                if c and (polys is None or shown(polys,a,b,k)): o.append((not c[2],round(max(abs(c[0]),abs(c[1])),2),-min(far(a.p[0],a.p[1],k),far(b.p[0],b.p[1],k)),x,y))
        return o
    C=pairs(set(L),L)
    while C:
        C.sort(); dead=set(); fresh=[]
        for _,_,_,x,y in C:
            if x not in alive or y not in alive or x in dead or y in dead: continue
            if nxt[x]==y and nxt[y]==x: alive-={x,y}; dead|={x,y}; B.pop(x,None); B.pop(y,None); n+=1; continue
            if nxt[y]==x: x,y=y,x
            fold=nxt[x]==y
            a,b=S[x],S[y]; pa,na,pb,nb=prv[x],nxt[x],prv[y],nxt[y]
            P,Q=a.p; R,Z=b.p
            def tie(u,v,p,q,start):
                """u(끝이 p) 다음에 v(처음이 q)를 잇는다"""
                nonlocal idx
                if far(p,q,k)<=snap:
                    if p==q: nxt[u]=v; prv[v]=u; return
                    h1=harm(S[v],False,p,k); h2=harm(S[u],True,q,k)
                    if min(h1,h2)<=1.7:
                        if h1<=h2: S[v]=moved(S[v],False,p)
                        else: S[u]=moved(S[u],True,q)
                        for w in (u,v):
                            if w in B: B[w]=box(S[w])
                        nxt[u]=v; prv[v]=u; return
                br=bridge(p,q,a,b,k,log,start); last=u
                for s in br:
                    S[idx]=s; alive.add(idx); nxt[last]=idx; prv[idx]=last; last=idx
                    if far(s.p[0],s.p[1],k)>=2: B[idx]=box(s); fresh.append(idx)
                    idx+=1
                nxt[last]=v; prv[v]=last
            tie(pa,nb,P,Z,True)
            if not fold: tie(pb,na,R,Q,False)
            alive-={x,y}; dead|={x,y}; B.pop(x,None); B.pop(y,None); n+=1
        live=[i for i in B if i in alive]; fresh=[i for i in fresh if i in alive]
        C=pairs(set(fresh),live) if fresh else []
        # 이번에 자리를 옮긴 선분 때문에 새로 생기는 짝은 부른 쪽에서 한 번 더 돌려 잡는다
    if not n: return 0
    out=[]; seen=set()
    for i in sorted(alive):
        if i in seen: continue
        r=Con((),smask.get(i)); u=i
        while u not in seen: seen.add(u); r.append(S[u]); u=nxt[u]
        r=tidy(r,k)
        if r: out.append(r)
    g.contours=out
    return n

def tidy(c,k):
    """길이 0인 선분을 빼고, 한 줄로 이어지는 곧은 변 둘은 하나로 합친다"""
    s=[q for q in c if not (q.line and q.p[0]==q.p[1])]; m=getattr(c,'m',None); again=True
    while again and len(s)>2:
        again=False
        for i in range(len(s)):
            a,b=s[i-1],s[i]
            if not(a.line and b.line): continue
            ok=True
            for j in range(k):
                ux,uy=a.p[1][2*j]-a.p[0][2*j],a.p[1][2*j+1]-a.p[0][2*j+1]; vx,vy=b.p[1][2*j]-b.p[0][2*j],b.p[1][2*j+1]-b.p[0][2*j+1]
                if ux*vy!=uy*vx or ux*vx+uy*vy<0: ok=False; break
            if ok:
                s[i-1]=Seg((a.p[0],b.p[1]),a.m); del s[i]
                if i==0: m=None
                again=True; break
    if len(s)<2: return None
    if len(s)==2 and s[0].line and s[1].line: return None
    # 넓이가 없는 윤곽
    if all(q.line for q in s):
        for j in range(k):
            A=sum(q.p[0][2*j]*q.p[1][2*j+1]-q.p[1][2*j]*q.p[0][2*j+1] for q in s)
            if abs(A)>2: break
        else: return None
    return Con(s,m)

def masters(g): return [[p for p in prep(plain(g,j)) if p] for j in range(g.k)]

def mend(g,T,log=None):
    """더 이을 데가 없을 때까지"""
    P=masters(g); m=0
    for _ in range(6):
        z=join(g,T=T,log=log,polys=P); m+=z
        if not z: break
    return m
