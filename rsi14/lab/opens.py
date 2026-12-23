"""what stays open, and how often is it the same? opens.py MIND.pkl PURSE [part of life]"""
import sys,pickle,time,collections; sys.path.insert(0,'/home/claude/w14')
import numpy as np, multiprocessing as mp
from rsi14 import engine as N, world as W
def near(x):
    if not np.isfinite(x) or abs(x)>1e12: return 'B'
    return '%.5g'%x if abs(x)>1e-9 else '0'
def sign(n,diag,prof):
    """the same for two questions that are the same up to names, a factor and a term"""
    bad=any(not np.isfinite(v) or abs(v)>1e12 for v in diag); s=max((abs(v) for v in diag if np.isfinite(v)),default=0)
    if not bad and abs(diag[1]-diag[0])>1e-6*s and s>1e-60: less,over,flat=diag[0],diag[1]-diag[0],0
    else:
        less=0 if bad else diag[3]; z=[v-less for v in prof if np.isfinite(v) and abs(v)<=1e12]
        if not z: return None
        over=max(z,key=lambda v:(abs(v)*(1+1e-9*(v>0)))); flat=1
        if not abs(over)>1e-9*abs(less): return None
    p=prof.reshape(-1,2); return (n,flat,tuple(near((v-less)/over) for v in diag),tuple(sorted((near((a-less)/over),near((b-less)/over)) for a,b in p)))
def read(b):
    at=0; out=[]
    while at<len(b):
        w=int(b[at]); r=b[at:at+w]; n=int(r[1]); out.append(dict(n=n,total=r[2],own=r[3],dead=int(r[4]),steps=int(r[5]),rel=r[6:6+n].astype(int),diag=r[6+n:10+n],prof=r[10+n:10+3*n],way=r[10+3*n:])); at+=w
    return out
def load(f):
    P,A,out=pickle.load(open(f,'rb')); return N.Mind.unpack(P,(A.memory.packed(),None)),A
def job(k):
    r=N.inquire(W.law('curated',int(k)),M,PURSE,99*100003+int(k),record=True,most={'wholes':0,'open':2_000_000,'study':0,'trial':0,'found':0,'sent':0,'recalled':0}); return int(k),r['right'],r['units'],read(r['open'])
if __name__=='__main__':
    sys.path.insert(0,'/home/claude/rsi-metaforge-core')
    M,A=load(sys.argv[1]); PURSE=float(sys.argv[2]); ks=W.life() if len(sys.argv)<4 else W.life()[::int(sys.argv[3])]; t=time.time()
    with mp.get_context('fork').Pool(2) as p: R=p.map(job,ks,chunksize=8)
    print('found %.1f%% of %d, %.0f s'%(100*np.mean([r[1]==1 for r in R]),len(ks),time.time()-t)); pickle.dump(R,open('/tmp/opens.pkl','wb'))
