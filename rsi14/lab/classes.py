"""of what kind is the law in the variable that balances it? linear, one over one (Moebius), or more"""
import sys; sys.path.insert(0,'/home/claude/lab14'); sys.path.insert(0,'/home/claude/rsi-metaforge-core')
from relexam import *
def kind(k):
    q=wide[k]; j=q['solve'][0]; l=N.Law(q['text'],q['d']); rng=np.random.default_rng(k); X=np.repeat(rng.uniform(.5,3,(1,q['d'])),16,0); x=np.linspace(.6,3.6,16); X[:,j]=x; f=l.values(X)
    def rank(p,s):       # f * (1 + d1 x + .. ds x^s) = n0 + .. np x^p ?
        A=np.c_[np.stack([x**i for i in range(p+1)],1),-np.stack([f*x**i for i in range(1,s+1)],1)] if s else np.stack([x**i for i in range(p+1)],1); A=A/np.abs(A).max(0); c,res,_,_=np.linalg.lstsq(A,f,rcond=None); return np.abs(A@c-f).max()<1e-9*np.abs(f).max()
    for name,p,s in (('linear',1,0),('1/1',1,1),('2/0',2,0),('2/1',2,1),('2/2',2,2),('3/2',3,2),('3/3',3,3),('4/4',4,4)):
        if rank(p,s): return name
    return 'more'
if __name__=='__main__':
    P,A,_=pickle.load(open(sys.argv[1],'rb')); M=N.Mind.unpack(P,(A.memory.packed(),None)); import relexam; relexam.M=M; K_=[kind(int(k)) for k in SC]; d=np.array([wide[int(k)]['d']-1 for k in SC])
    for p in (1e5,1e6):
        with mp.get_context('fork').Pool(2) as Q: R=np.array(Q.map(job,[(k,p,0,1) for k in SC],chunksize=4))
        for name in ('linear','1/1','2/0','2/1','2/2','3/2','3/3','4/4','more'):
            m=np.array([x==name for x in K_]); 
            if m.any(): print('%g'%p,name,'n',m.sum(),'found %.0f%%'%(100*np.mean(R[m,0]==1)),'| up to 10 variables: %d, %.0f%% | 11-20: %d, %.0f%% | more: %d, %.0f%%'%tuple(v for a,b in ((0,10),(11,20),(21,400)) for v in ((m&(d>=a)&(d<=b)).sum(),100*np.mean(R[m&(d>=a)&(d<=b),0]==1) if (m&(d>=a)&(d<=b)).any() else -1)))
