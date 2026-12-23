"""growth in the whole world: direct laws, balances, levels that settle one after the other: grow16.py SEED levels KIND"""
import sys; sys.path.insert(0,'/home/claude/lab14')
from grow14 import *
D_=json.load(open('/home/claude/lab14/deep2.json')); life=list(LIFE['dc']); SS=[]
for part in ('life','screen'):
    for q in D_[part]:
        (life if part=='life' else SS).append(len(wide)); wide.append(q)
seed,kind=int(sys.argv[1]),int(sys.argv[3]); lv=[float(x)*1e6 for x in sys.argv[2].split(',')]; N.Mind.relates=(kind&1)|(kind&8)|(kind&2); pool=np.array(life); SS=np.array(SS)
if not kind&12:
    birth=N.Mind.__init__
    def init(self,*a,**k): birth(self,*a,**k); self.menu[:,:,-1]=0
    N.Mind.__init__=init
M,A=N.Mind(),L.Archive(); t=time.time(); f=lambda x:'%.1f'%(100*np.mean(x[:,0]==1)); e=[C.exam(M,'curated',SD,1e5),C.exam(M,'curated',SS,1e5)]; print('seed %d kind %d birth: direct %s settled %s'%(seed,kind,f(e[0]),f(e[1])),flush=True)
for g,u in enumerate(lv):
    t0=time.time(); A=A.plus(C.explore(M,A,u,seed*1000+10*g,pool,True)); t1=time.time(); M=L.learned(A); t2=time.time(); last=g==len(lv)-1
    e=[C.exam(M,'curated',SD,1e5),C.exam(M,'curated',SS,1e5)]+([C.exam(M,'curated',SD,1e6),C.exam(M,'curated',SS,1e6)] if last else [])
    print('seed %d kind %d units %.2e: direct %s settled %s'%(seed,kind,A.units,f(e[0]),f(e[1]))+(' | 1e6: %s %s'%(f(e[2]),f(e[3])) if last else ''),'| rules %d of terms %d forms %d asked %d found %d wrong %s | %.0f+%.0f+%.0f s'%(len(M.rules),(M.rules['own']==4).sum(),len(A.memory),A.quantities,sum(y>0 for y,_ in A.asked.values()),[int((x[:,0]==-1).sum()) for x in e],t1-t0,t2-t1,time.time()-t2),flush=True)
pickle.dump((M.pack(),A,None),open('/home/claude/lab14/g16_%d_%d.pkl'%(seed,kind),'wb'))
