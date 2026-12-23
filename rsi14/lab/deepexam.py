"""how much of depth two is found out? deepexam.py MIND.pkl relates n purses"""
import sys,json,pickle,time; sys.path.insert(0,'/home/claude/w14'); sys.path.insert(0,'/home/claude/lab14')
import numpy as np, multiprocessing as mp
from rsi14 import engine as N, learn as L, chain as C
D_=json.load(open('/home/claude/lab14/deep.json'))
def job(a): q,p,s=a; r=N.inquire(N.Law(q['text'],q['d'],solve=q['solve']),M,p,s); return r['right'],r['units'],r['cpu'],r['world']
if __name__=='__main__':
    P,A,_=pickle.load(open(sys.argv[1],'rb')); M=N.Mind.unpack(P,(A.memory.packed(),None)); M.relates=int(sys.argv[2])
    if M.relates&8: M.items,M.itemw=L.packed_items(A.relations)
    S=D_['screen']; S=[S[i] for i in np.sort(np.random.default_rng(3).permutation(len(S))[:int(sys.argv[3])])]; d=np.array([q['d']-1 for q in S]); li=np.array([q['linear'] for q in S])
    for p in map(float,sys.argv[4].split(',')):
        t=time.time()
        with mp.get_context('fork').Pool(2) as Q: R=np.array(Q.map(job,[(q,p,7*10**6+i) for i,q in enumerate(S)],chunksize=2))
        print('%s relates %d %g: found %.1f%% wrong %d (linear again, %d: %.0f%%; others: %.0f%%) |'%(sys.argv[1],M.relates,p,100*np.mean(R[:,0]==1),(R[:,0]==-1).sum(),li.sum(),100*np.mean(R[li,0]==1),100*np.mean(R[~li,0]==1)),' '.join('%d-%d (%d): %.0f'%(a,b,((d>=a)&(d<=b)).sum(),100*np.mean(R[(d>=a)&(d<=b),0]==1)) for a,b in ((1,5),(6,10),(11,20),(21,30),(31,60),(61,300)) if ((d>=a)&(d<=b)).any()),'| cpu %.2f s, %.0f s'%(R[:,2].mean()/1e9,time.time()-t),flush=True)
