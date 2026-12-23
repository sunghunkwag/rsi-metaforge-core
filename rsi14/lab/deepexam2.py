"""how much of depth two is found out? deepexam.py MIND.pkl relates n purses"""
import sys,json,pickle,time; sys.path.insert(0,'/home/claude/w14'); sys.path.insert(0,'/home/claude/lab14')
import numpy as np, multiprocessing as mp
from rsi14 import engine as N, learn as L, chain as C
D_=json.load(open('/home/claude/lab14/deep2.json'))
def job(a): q,p,s=a; r=N.inquire(N.Law(q['text'],q['d'],solve=q['solve']),M,p,s); return r['right'],r['units'],r['cpu'],r['world']
if __name__=='__main__':
    P,A,_=pickle.load(open(sys.argv[1],'rb')); M=N.Mind.unpack(P,(A.memory.packed(),None)); M.relates=int(sys.argv[2])
    if M.relates&8: M.items,M.itemw=L.packed_items(A.relations)
    S=D_['screen']; d=np.array([q['d']-1 for q in S]); li=np.array([q['linear'] for q in S])
    for p in map(float,sys.argv[4].split(',')):
        t=time.time()
        with mp.get_context('fork').Pool(2) as Q: R=np.array(Q.map(job,[(q,p,7*10**6+i) for i,q in enumerate(S)],chunksize=2))
        z=np.array([q['depth'] for q in S]); print('%s relates %d %g: found %.1f%% wrong %d | by depth'%(sys.argv[1],M.relates,p,100*np.mean(R[:,0]==1),(R[:,0]==-1).sum()),' '.join('%d (%d): %.0f'%(k,(z==k).sum(),100*np.mean(R[z==k,0]==1)) for k in range(1,6)),'| linear again',' '.join('%d (%d): %.0f'%(k,((z==k)&li).sum(),100*np.mean(R[(z==k)&li,0]==1)) for k in range(1,6)),'| variables, median by depth',[int(np.median(d[z==k])) for k in range(1,6)],'| %.0f s'%(time.time()-t),flush=True)
