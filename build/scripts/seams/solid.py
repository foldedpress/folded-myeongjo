"""0 아닌 감김으로 채운 꼴(정확하게)과 전후 견주기"""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import flat, area2
from seams import cross_winding
from shapely.geometry import Polygon, LineString, MultiLineString
from shapely.ops import unary_union, polygonize
import shapely

def solid(cs, steps=20):
    """cs: 윤곽마다 [(점들)]"""
    P=[]; easy=True
    for c in cs:
        q=flat(c,steps)
        if len(q)<3: continue
        a=area2(q); p=Polygon(q)
        if abs(a)<.01 and p.is_valid: continue
        if not p.is_valid: easy=False
        P.append((a,q,p))
    if easy:
        pos=[p for a,_,p in P if a>0]; neg=[p for a,_,p in P if a<0]
        if not neg: return unary_union(pos) if pos else Polygon()
        # 속 윤곽이 겉 윤곽 하나에만 들어 있고 서로 떨어져 있으면 빼기만 하면 된다
        n=unary_union(neg); tr=shapely.STRtree(pos); ok=len(neg)==1 or n.area>=sum(p.area for p in neg)-1e-6
        if ok:
            for h in neg:
                if sum(1 for i in tr.query(h) if pos[i].intersection(h).area>1e-9)!=1: ok=False; break
        if ok: return unary_union(pos).difference(n)
    L=[]
    for a,q,p in P:
        L+= [LineString((q[i-1],q[i])) for i in range(len(q))]
    if not L: return Polygon()
    net=unary_union(L); W=[]
    for a,q,p in P: xs=[t[0] for t in q]; ys=[t[1] for t in q]; W.append((q,(min(xs),min(ys),max(xs),max(ys))))
    F=[]
    for f in polygonize(net):
        r=f.representative_point()
        if cross_winding(W,r.x,r.y)!=0: F.append(f)
    return unary_union(F) if F else Polygon()

def thick(g,w):
    """g에 너비 w보다 두꺼운 데가 있는지"""
    return not g.is_empty and not g.buffer(-w/2,join_style='mitre').is_empty

def width(g,hi=12):
    """가장 두꺼운 데의 너비(대강)"""
    if g.is_empty: return 0
    lo=0; h=hi
    if thick(g,hi): return hi
    for _ in range(7):
        m=(lo+h)/2
        if thick(g,m): lo=m
        else: h=m
    return h

def differ(a,b):
    """(더해진 데의 두께, 넓이, 빠진 데의 두께, 넓이)"""
    p=b.difference(a); m=a.difference(b)
    return width(p) if p.area>.5 else 0,p.area,width(m) if m.area>.5 else 0,m.area
