"""획 끝: 조각의 곧은 변이 다른 획을 바짝 마주 보고 있는데 겹치지 않아 가는 흰 틈이 남은 부분. 상대 변이 굽었어도 찾는다.
seams.py는 곧은 변끼리만 견주므로, 그 뒤에 남는 것을 여기서 찾아 획 끝을 상대 획 안으로 조금 늘인다."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy, shapely
from shapely.geometry import LineString,Point,Polygon
from solid import solid,thick
from torn import FAR,known
R=lambda v:int(math.floor(v+.5))

def bare(S,ax,ay,ux,uy,L,least):
    """변의 바로 바깥이 흰 구간들. 양 끝은 변의 끝에 붙이고, 다른 획에 묻히며 끝나는 쪽은 조금 더 안으로 잡는다"""
    nx,ny=uy,-ux; r=LineString([(ax+nx*.06,ay+ny*.06),(ax+ux*L+nx*.06,ay+uy*L+ny*.06)]).difference(S); o=[]
    for l in getattr(r,'geoms',[r]):
        if l.is_empty: continue
        t=sorted((p[0]-ax)*ux+(p[1]-ay)*uy for p in l.coords)
        if t[-1]-t[0]>=least: o.append((t[0],t[-1]))
    return o

def ends(cs,S=None,T=3.2,nick=0,minlen=8,cover=.6,only=None,torn=(),loose=False,wedge=0):
    """고른 틈: 마주 본 구간에서 가장 넓은 데가 T 안쪽. nick: 한쪽이 닫힌 세모 홈(길이 48단위까지)을 어느 너비까지 볼지(0이면 안 본다).
    wedge: 가장 가까운 곳이 상대 획에 닿거나 1.6단위 안으로 다가섰는데 다른 쪽이 더 벌어진 쐐기 틈(길이가 너비의 네 배 이상, 70단위까지)을 어느 너비까지 볼지.
    torn: 끊어진 이음매로 확인한 변들(torn.py). 여기 놓인 획 끝은 더 넓게 벌어졌어도 고른다. loose: 갈래처럼 생긴 틈까지 고른다.
    한 곳: dict(a=(윤곽, 선분), kind, L, lo, hi=마주 본 구간, g=(lo에서 틈, hi에서 틈), max, min, mid)"""
    S=S if S is not None else solid(cs)
    if S.is_empty: return []
    shapely.prepare(S); out=[]; top=max(T,nick,wedge,FAR if torn else 0)+.6; E=[]
    for i,c in enumerate(cs):
        for k,s in enumerate(c):
            if len(s)!=2 or (only is not None and (i,k) not in only): continue
            (ax,ay),(bx,by)=s; L=math.hypot(bx-ax,by-ay)
            if L>=minlen: E.append((i,k,ax,ay,(bx-ax)/L,(by-ay)/L,L))
    if not E: return []
    # 빠른 거르기: 바로 바깥은 희고 top만큼 나간 데는 검은 변만
    q=numpy.array([e[2:] for e in E]); n=numpy.clip((q[:,4]/2.4).astype(int),7,300); j=numpy.repeat(numpy.arange(len(E)),n); z=numpy.arange(len(j))-numpy.repeat(numpy.cumsum(n)-n,n); f=(z+.5)/n[j]*q[j,4]
    X=q[j,0]+q[j,2]*f; Y=q[j,1]+q[j,3]*f; see=lambda d:shapely.contains_xy(S,X+q[j,3]*d,Y-q[j,2]*d); hit=numpy.bincount(j,(~see(.06))&see(top),len(E))
    for (i,k,ax,ay,ux,uy,L),z in zip(E,hit):
        if z<2: continue
        c=cs[i]; nx,ny=uy,-ux
        for t0,t1 in bare(S,ax,ay,ux,uy,L,minlen-.8):
            W=t1-t0; n=max(8,min(40,int(W/1.5))); G=[]
            for z in range(n):
                t=t0+.3+(W-.6)*z/(n-1); x,y=ax+ux*t,ay+uy*t
                r=LineString([(x+nx*.02,y+ny*.02),(x+nx*top,y+ny*top)]).intersection(S)
                G.append((t,None if r.is_empty else max(0,r.distance(Point(x,y))-.02)))
            run=[]; best=[]
            for t,g in G:                                    # 틈이 이어지는 가장 긴 구간
                run=[] if g is None or g>top else run+[(t,g)]
                if len(run)>len(best): best=run
            if len(best)<max(3,cover*n): continue
            v=[g for _,g in best]; M,m=max(v),min(v); w=best[-1][0]-best[0][0]; lo=best[0][0]; hi=best[-1][0]
            if M<.12 or sum(1 for g in v if g>.05)*(W-.6)/(n-1)<2: continue
            wide=[]                                          # 틈이 넓은 쪽 끝. 거기서 변이 부드럽게 이어지면 원래 쐐기 꼴이다
            if v[0]>M-.8 and M>1.2: wide.append(t0>1 or sharp(c,k,False))
            if v[-1]>M-.8 and M>1.2: wide.append(t1<L-1 or sharp(c,k,True))
            if wide and not all(wide): continue
            tn=bool(torn) and M<=FAR and known(torn,ax,ay,ux,uy,t0,t1)
            if tn or M<=T and (loose or not(M>.5 and m<.3 and w<4*M)): kind='실금'
            elif nick and M<=nick+.4 and m<.8 and W<=48 and len(best)==n: kind='홈'
            elif wedge and M<=wedge+.4 and m<=1.6 and 4*M<=w and W<=70 and len(best)==n: kind='쐐기'
            else: continue                                   # 획이 벌어지며 갈라지는 자연스러운 갈래
            mid=(lo+hi)/2; g0,g1=v[0],v[-1]
            if lo<t0+.35: lo=t0; g0=v[0]                     # 묻히며 끝나는 쪽은 검은 데 안으로 2.5단위
            if hi>t1-.35: hi=t1; g1=v[-1]
            if lo<=1: lo=0
            elif lo==t0: lo=max(0,lo-2.5); g0=0
            if hi>=L-1: hi=L
            elif hi==t1: hi=min(L,hi+2.5); g1=0
            out.append(dict(a=(i,k),kind=kind,torn=tn,L=L,lo=lo,hi=hi,g=(g0,g1),max=M,min=m,mid=(ax+ux*mid+nx*M/2,ay+uy*mid+ny*M/2)))
    return out

def tang(s,end):
    """선분의 처음(end=False)이나 끝에서 나아가는 방향"""
    P=s if not end else s[::-1]
    for q in P[1:]:
        dx,dy=q[0]-P[0][0],q[1]-P[0][1]; d=math.hypot(dx,dy)
        if d>.05: return (-dx/d,-dy/d) if end else (dx/d,dy/d)
    return 0,0

def sharp(c,k,end,least=20):
    """변의 한 끝에서 least도 넘게 꺾이는지. 부드럽게 이어지면 획 끝이 아니다"""
    u=tang(c[k],True)
    if end: v=tang(c[(k+1)%len(c)],False)
    else: v=tang(c[k-1],True)
    return u[0]*v[0]+u[1]*v[1]<math.cos(math.radians(least))

def front(S,at,lo,hi,far):
    """획 끝에서 곧장 나아가 상대 획에 닿기까지의 흰 부분(틈 그 자체)"""
    o=[]; z=max(6,min(24,int((hi-lo)/2)))
    for i in range(z+1):
        t=min(max(lo+(hi-lo)*i/z,lo+.05),hi-.05); p=at(t,.02); r=LineString([p,at(t,far)]).intersection(S); o.append((t,0 if r.is_empty else max(0,r.distance(Point(p)))+.02))
    q=Polygon([at(lo,-.1),*[at(t if 0<i<z else (lo,hi)[i==z],d) for i,(t,d) in enumerate(o)],at(hi,-.1)])
    return q if q.is_valid else q.buffer(0)

def join(a,*L):
    """모두 합친 꼴. 셈이 꼬이면 아주 조금 부풀려 다시 합친다"""
    try:
        for b in L: a=a.union(b)
        return a
    except shapely.errors.GEOSException: return shapely.union_all([p.buffer(.004) for p in (a,*L)])

def patch(cs,S,e,ds=(1.2,1.7,.8,2.4,3.2,4.5)):
    """획 끝을 상대 획 안으로 늘인 네모(점 넷). 검은 부분과 틈을 벗어나면 None. 되도록 획의 옆선을 따라 늘인다"""
    (ax,ay),(bx,by)=cs[e['a'][0]][e['a'][1]]; L=e['L']; ux,uy=(bx-ax)/L,(by-ay)/L; nx,ny=uy,-ux; at=lambda t,d:(ax+ux*t+nx*d,ay+uy*t+ny*d)
    lo,hi=e['lo'],e['hi']; rr=e['max']/2+(.8 if hi-lo>17 else .35); C=join(S.buffer(rr,join_style='mitre').buffer(-rr-.01,join_style='mitre'),S,front(S,at,lo,hi,e['max']+.8)).buffer(.12); f=lambda p:(R(p[0]),R(p[1]))
    A=(ax,ay) if lo==0 else f(at(lo,0)); B=(bx,by) if hi==L else f(at(hi,0)); W=hi-lo; best=None; c=cs[e['a'][0]]; k=e['a'][1]; D=[]
    for end,full in ((False,lo==0),(True,hi==L)):            # 옆선 방향: 바깥 성분 1에 옆으로 얼마나 가는지
        z=[0]
        if full:
            t=tang(c[k-1],True) if not end else tuple(-v for v in tang(c[(k+1)%len(c)],False)); o=t[0]*nx+t[1]*ny
            if o>.4: z=[(t[0]*ux+t[1]*uy)/o,0]
        D.append(z)
    X=S.buffer(.3); shapely.prepare(X)
    if e.get('torn'): ds+=(e['max']-min(e['g'])+.6,)         # 가운데가 양 끝보다 깊이 팬 데까지
    for d in ds:
        for s in (0,.6,1.2,2,3):                             # 늘인 끝이 상대 획 밖으로 나가면 조금 안쪽으로 당긴다
            if 2*s>W*.6: break
            for s0,s1 in ((s,s),(0,s),(s,0)) if s else ((0,0),):
                for w0 in D[0]:
                    for w1 in D[1]:
                        g0,g1=e['g'][0]+d,e['g'][1]+d; P=f(at(lo+s0+w0*g0,g0)); Q=f(at(hi-s1+w1*g1,g1)); q=Polygon([A,P,Q,B])
                        if not q.is_valid or q.area<2 or not X.covers(Point(P)) or not X.covers(Point(Q)): continue
                        out=q.difference(C).area; miss=sum(not X.covers(Point(P[0]+(Q[0]-P[0])*z/8,P[1]+(Q[1]-P[1])*z/8)) for z in range(1,8))      # 늘인 끝이 다 검은 데에 닿았는지
                        r=((out>.65)+(out>2)+(out>8),miss,round(out,1),s0+s1,d,(w0==0)+(w1==0))
                        if best is None or r<best[0]: best=r,[A,P,Q,B]
        if best and not best[0][0] and not best[0][1]: break
    return best[1] if best and best[0][0]<=(0 if e.get('kind')=='홈' and W<=17 else 2) and not best[0][1] else None      # 짧은 홈은 조금이라도 벗어나면 그대로 둔다
