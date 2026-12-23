"""consequences of the second depth: the level at which substance j settles when i has settled too. Built out of the curated models, where i's own rate is linear in i"""
import sys,glob,json,time,collections; sys.path.insert(0,'/home/claude/w14'); sys.path.insert(0,'/home/claude/lab14')
import numpy as np, multiprocessing as mp
from rsi12.data import build as D
from rsi11.data import biology as B
from rsi14 import engine as N, world as W
sys.setrecursionlimit(20000); np.seterr(all='ignore')
def names(t,out): 
    if t[0]=='v': out.setdefault(t[1],len(out))
    elif t[0]!='n':
        for k in t[1:]: names(k,out)
    return out
def put(t,s,g): return g if t==('v',s) else t if t[0] in ('v','n') else (t[0],*(put(k,s,g) for k in t[1:]))
def size(t): return 1 if t[0] in ('v','n') else 1+sum(size(k) for k in t[1:])
def law(t):
    at=names(t,{}); return N.Law(D._text(t,at),len(at)),at
def linear(t,s):
    l,at=law(t); j=at[s]; rng=np.random.default_rng(1); X=rng.uniform(.5,3,(4,1,l.d)).repeat(4,1); X[:,:,j]=np.array([.5,1.3,2.1,2.9]); f=l.values(X.reshape(16,-1)).reshape(4,4)
    if not np.isfinite(f).all(): return False
    e=f[:,0]-f[:,1]; return bool((np.abs((f[:,1]-f[:,2])-e)<=1e-9*np.abs(f).max(1)).all() and (np.abs((f[:,2]-f[:,3])-e)<=1e-9*np.abs(f).max(1)).all())
def job(path):
    out=[]; m=path.split('/')[-2]
    try: Q=D.quantities(path)
    except Exception: return m,0,0,out
    net={n[12:]:t for n,t in Q if n.startswith('net rate of ') and size(t)<=1500}; rng=np.random.default_rng(int(m[5:])); lin={}; pairs=0
    for s,t in net.items():
        if s not in names(t,{}): continue
        l,at=law(t)
        if l.d<2 or l.d>300: continue
        X=rng.uniform(.5,3,(64,l.d))
        if l.sense(at[s],X) and linear(t,s): lin[s]=B._plain(('/',put(t,s,('n',0.0)),('-',put(t,s,('n',0.0)),put(t,s,('n',1.0)))))
    P=[(i,j) for i in lin for j in net if i!=j and i in names(net[j],{}) and j in names(net[j],{})]
    for u in rng.permutation(len(P))[:60]:
        i,j=P[u]
        try: t=B._plain(put(net[j],i,lin[i]))
        except Exception: continue
        if size(t)>4000: continue
        l,at=law(t)
        if j not in at or l.d<2 or l.d>300: continue
        s=l.sense(at[j],rng.uniform(.5,3,(64,l.d))); pairs+=1
        if s: out.append((l.text,l.d,at[j],s,linear(t,j)))
        if len(out)>=12: break
    return m,len(lin),pairs,out
if __name__=='__main__':
    t=time.time(); F=sorted(glob.glob('/home/claude/sources/biomodels/final/*/*_url.xml'))
    with mp.get_context('fork').Pool(2) as p: R=p.map(job,F,chunksize=4)
    print('models',len(F),'with a linear balance',sum(r[1]>0 for r in R),'linear balances',sum(r[1] for r in R),'pairs tried',sum(r[2] for r in R),'questions of depth two',sum(len(r[3]) for r in R),'of which linear again',sum(o[4] for r in R for o in r[3]),'%.0f s'%(time.time()-t))
    # life and screen by the models of the panels
    c=W.curated(); screen={W.model_of('curated',int(k)) for k in c['screen']}; out={'life':[],'screen':[]}; had=set()
    for m,_,_,o in sorted(R,key=lambda r:r[0] in screen):
        for text,d,j,s,li in o:
            key=(text,j)
            if key in had: continue
            had.add(key); out['screen' if m in screen else 'life'].append(dict(text=text,d=d,solve=[j,s],models=[m],linear=li))
    print({k:len(v) for k,v in out.items()}); json.dump(out,open('/home/claude/lab14/deep.json','w'))
