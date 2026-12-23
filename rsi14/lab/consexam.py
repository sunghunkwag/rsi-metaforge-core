"""how much of the consequences does a mind find out that never met one? consexam.py MIND.pkl|birth N purses"""
import sys,pickle,time,json; sys.path.insert(0,'/home/claude/w14'); sys.path.insert(0,'/home/claude/rsi-metaforge-core')
import numpy as np, multiprocessing as mp
from rsi14 import engine as N, world as W
C_=json.load(open('/home/claude/lab14/cons.json'))
def law(a): q=W.rows('curated')[a[0]]; return N.Law(q['text'],q['d'],solve=(a[1],a[2]))
def load(f):
    if f=='birth': return N.Mind(),None
    P,A,_=pickle.load(open(f,'rb')); return N.Mind.unpack(P,(A.memory.packed(),None)),A
def job(a): r=N.inquire(law(a[0]),a[1],a[2],a[3]) if 0 else N.inquire(law(a[0]),M,a[1],a[2]); return r['right'],r['units'],r['cpu'],r['world'],r['asked']
if __name__=='__main__':
    n=int(sys.argv[2]); S=C_['screen']; S=[S[i] for i in np.sort(np.random.default_rng(3).permutation(len(S))[:n])]; d=np.array([W.rows('curated')[a[0]]['d']-1 for a in S]); M,_=load(sys.argv[1])
    for p in map(float,sys.argv[3].split(',')):
        t=time.time()
        with mp.get_context('fork').Pool(2) as P: R=np.array(P.map(job,[(a,p,99*100003+i) for i,a in enumerate(S)],chunksize=4))
        print('%g: found %.1f%% wrong %d |'%(p,100*np.mean(R[:,0]==1),(R[:,0]==-1).sum()),' '.join('%d-%d: %.0f'%(a,b,100*np.mean(R[(d>=a)&(d<=b),0]==1)) for a,b in ((1,5),(6,10),(11,20),(21,30),(31,60),(61,300))),'| cpu a quantity %.3f s of which the world %.3f s, %.0f s in all'%(R[:,2].mean()/1e9,R[:,3].mean()/1e9,time.time()-t),flush=True)
