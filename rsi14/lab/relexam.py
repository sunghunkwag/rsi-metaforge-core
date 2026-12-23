"""with and without relations between the questions of one inquiry: relexam.py MIND.pkl n purses"""
import sys; sys.path.insert(0,'/home/claude/lab14'); sys.path.insert(0,'/home/claude/rsi-metaforge-core')
from grow14 import *
import multiprocessing as mp
def job(a):
    M.relates=a[3]; r=N.inquire(W.law('curated',int(a[0])),M,a[1],99*100003+int(a[0])); return r['right'],r['units'],r['cpu'],r['world'],r['again']//1000000 if a[3] else 0,r['again']%1000000 if a[3] else 0
if __name__=='__main__':
    P,A,_=pickle.load(open(sys.argv[1],'rb')); M=N.Mind.unpack(P,(A.memory.packed(),None)); n=int(sys.argv[2])
    for name,S in (('direct',SD),('consequences',SC)):
        S=S[:n] if n<len(S) else S; d=np.array([W.rows('curated')[int(k)]['d']-(name!='direct') for k in S])
        for p in map(float,sys.argv[3].split(',')):
            for on in (0,1):
                t=time.time()
                with mp.get_context('fork').Pool(2) as Q: R=np.array(Q.map(job,[(k,p,0,on) for k in S],chunksize=4))
                print('%s %g relations %d: found %.1f%% wrong %d |'%(name,p,on,100*np.mean(R[:,0]==1),(R[:,0]==-1).sum()),' '.join('%d-%d: %.0f'%(a,b,100*np.mean(R[(d>=a)&(d<=b),0]==1)) for a,b in ((1,5),(6,10),(11,20),(21,30),(31,60),(61,300))),'| cpu %.3f s world %.3f s | tests %.0f found %.1f a quantity, %.0f s'%(R[:,2].mean()/1e9,R[:,3].mean()/1e9,R[:,4].mean(),R[:,5].mean(),time.time()-t),flush=True)
