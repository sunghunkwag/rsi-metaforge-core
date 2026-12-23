"""consequences: where does a published rate law balance? for every quantity up to MOST of its variables, by lot"""
import sys,pickle,time,json; sys.path.insert(0,'/home/claude/w14')
import numpy as np, multiprocessing as mp
from rsi14 import engine as N, world as W
MOST=3
def signature(l,d,j):
    out=[d-1]; who=[k for k in range(d) if k!=j]
    for b,u in ((1.37,2.11),(1.83,1.19)):
        X=np.full((d,d),b); 
        for r,k in enumerate(who): X[r,k]=u
        v=l.values(X); out+=[v[-1],*np.sort(v[:-1])]
    return tuple(float('%.6g'%z) for z in out)
def job(k):
    q=W.rows('curated')[k]; d=q['d']; rng=np.random.default_rng([5,k]); X=rng.uniform(.5,3,(64,d)); l=N.Law(q['text'],d); ok=[(j,l.sense(j,X)) for j in range(d)]; ok=[a for a in ok if a[1]]; out=[]
    for i in rng.permutation(len(ok))[:MOST]:
        j,s=ok[i]; m=N.Law(q['text'],d,solve=(j,s)); y=m.values(X)
        if not np.isfinite(y).all() or np.ptp(y)<=1e-9*np.abs(y).max(): continue
        g=signature(m,d,j)
        if np.isfinite(g).all(): out.append((k,j,s,g))
    return k,len(ok),out
if __name__=='__main__':
    t=time.time(); c=W.curated(); ks=np.r_[c['life'],c['screen']]
    with mp.get_context('fork').Pool(2) as p: R=p.map(job,ks,chunksize=16)
    print('quantities',len(R),'with a balance',sum(r[1]>0 for r in R),'pairs',sum(r[1] for r in R),'taken',sum(len(r[2]) for r in R),'%.0f s'%(time.time()-t))
    life=set(c['life'].tolist()); had={}; out={'life':[],'screen':[]}
    for k,_,o in sorted(R,key=lambda r:(r[0] not in life,r[0])):
        for a in o:
            if a[3] in had: continue
            had[a[3]]=1; out['life' if a[0] in life else 'screen'].append((int(a[0]),int(a[1]),int(a[2])))
    print({k:len(v) for k,v in out.items()}); json.dump(out,open('/home/claude/lab14/cons.json','w'))
    d=np.array([W.rows('curated')[k]['d']-1 for k,_,_ in out['screen']]); print('variables',np.percentile(d,[10,25,50,75,90]))
