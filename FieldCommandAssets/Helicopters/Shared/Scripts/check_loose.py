#!/usr/bin/env python3
# python check_loose.py <blend> <name prefixes>: report connected pieces that touch nothing else of the cockpit or airframe
import bpy,sys,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
pre=tuple(sys.argv[2].split(","))
obs=[o for o in bpy.data.objects if o.type=="MESH"]
isl=[]
for o in obs:
    me=o.data; n=len(me.vertices)
    if not n: continue
    co=np.empty(n*3); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
    M=np.array(o.matrix_world); co=co@M[:3,:3].T+M[:3,3]
    # weld by position so seams do not split pieces
    key=np.round(co*1e5).astype(np.int64); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel()
    par=list(range(inv.max()+1))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    F=[tuple(p.vertices) for p in me.polygons]
    for p in F:
        r=f(inv[p[0]])
        for v in p[1:]: par[f(inv[v])]=r
    g={}
    for p in F: g.setdefault(f(inv[p[0]]),[]).append(p)
    for k,fs in g.items():
        vs=sorted({v for p in fs for v in p}); ix={v:i for i,v in enumerate(vs)}
        isl.append((o.name,co[vs],[[ix[v] for v in p] for p in fs]))
lo=np.array([a[1].min(0) for a in isl]); hi=np.array([a[1].max(0) for a in isl])
T=[None]*len(isl)
def bvh(i):
    if T[i] is None: T[i]=BVHTree.FromPolygons(isl[i][1].tolist(),isl[i][2])
    return T[i]
from mathutils import Vector
eps=.0025; out=[]
for i,(n,co,fs) in enumerate(isl):
    if not any(q in n for q in pre): continue
    near=np.where(np.all(lo<=hi[i]+eps,1)&np.all(hi>=lo[i]-eps,1))[0]
    ok=False
    for j in near:
        if j==i: continue
        if bvh(i).overlap(bvh(j)): ok=True;break
        b=bvh(j)
        for v in co[::max(1,len(co)//60)]:
            r=b.find_nearest(Vector(v),eps)
            if r[0] is not None: ok=True;break
        if ok:break
        b=bvh(i)
        for v in isl[j][1][::max(1,len(isl[j][1])//200)]:
            r=b.find_nearest(Vector(v),eps)
            if r[0] is not None: ok=True;break
        if ok:break
    if not ok:
        # nearest other piece: gap and direction
        best=None
        for j in np.where(np.all(lo<=hi[i]+.12,1)&np.all(hi>=lo[i]-.12,1))[0]:
            if j==i: continue
            for v in co[::max(1,len(co)//60)]:
                r=bvh(j).find_nearest(Vector(v),.12)
                if r[0] is not None and (best is None or r[3]<best[0]): best=(r[3],isl[j][0],[round(c,4) for c in (r[0]-Vector(v))])
        out.append((best,(n,co.mean(0).round(3).tolist(),(hi[i]-lo[i]).round(3).tolist())))
print(len(isl),"pieces,",len(out),"loose")
for x in out: print(*x)
