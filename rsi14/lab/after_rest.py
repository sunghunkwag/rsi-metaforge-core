"""a system that has come to rest in its world goes on with what follows from it: after_rest.py START.pkl WORLD SEED levels"""
import sys; sys.path.insert(0,'/home/claude/lab14'); sys.path.insert(0,'/home/claude/rsi-metaforge-core')
from grow14 import *
P,A,_=pickle.load(open(sys.argv[1],'rb')); B=L.Archive(); 
for k,v in A.__dict__.items(): setattr(B,k,v)
A=B; M=N.Mind.unpack(P,(A.memory.packed(),None)); world,seed=sys.argv[2],int(sys.argv[3]); pool=LIFE[world]; t=time.time()
SD=np.sort(np.random.default_rng(78).permutation(W.curated()['screen'])[:800])
def look():
    e=[C.exam(M,'curated',SD,1e5),C.exam(M,'curated',SD,1e6),C.exam(M,'curated',SC,1e5),C.exam(M,'curated',SC[::2],1e6)]; return '/'.join('%.1f'%(100*np.mean(x[:,0]==1)) for x in e[:2])+' | consequences '+'/'.join('%.1f'%(100*np.mean(x[:,0]==1)) for x in e[2:])+' wrong %s'%[int((x[:,0]==-1).sum()) for x in e]
print('before: direct',look(),'units %.2e forms %d'%(A.units,len(A.memory)),flush=True)
for g,u in enumerate(float(x)*1e6 for x in sys.argv[4].split(',')):
    t0=time.time(); A=A.plus(C.explore(M,A,u,seed*1000+77+10*g,pool,True)); t1=time.time(); M=L.learned(A); t2=time.time()
    print('%s seed %d all units %.2e: direct %s rules %d forms %d | %.0f+%.0f s, now %.0f s'%(world,seed,A.units,look(),len(M.rules),len(A.memory),t1-t0,t2-t1,time.time()-t),flush=True)
pickle.dump((M.pack(),A,None),open('/home/claude/lab14/after_%s_%d.pkl'%(world,seed),'wb'))
