"""growth with and without the new acts: grow15.py WORLD SEED levels KIND   KIND: 0 none, 1 relations between questions, 4 relations between terms (menu), 5 both"""
import sys; sys.path.insert(0,'/home/claude/lab14')
from grow14 import *
from rsi14 import learn as L_
world,seed,kind=sys.argv[1],int(sys.argv[2]),int(sys.argv[4]); lv=[float(x)*1e6 for x in sys.argv[3].split(',')]; N.Mind.relates=(kind&1)|(kind&8)|(kind&2)
if not kind&12:
    birth=N.Mind.__init__
    def init(self,*a,**k): birth(self,*a,**k); self.menu[:,:,-1]=0
    N.Mind.__init__=init
pool=LIFE[world]; M,A=N.Mind(),L.Archive(); t=time.time(); f=lambda x:'%.1f'%(100*np.mean(x[:,0]==1))
for g,u in enumerate(lv):
    t0=time.time(); A=A.plus(C.explore(M,A,u,seed*1000+10*g,pool,True)); t1=time.time(); M=L.learned(A); t2=time.time(); last=g==len(lv)-1
    e=[C.exam(M,'curated',SD,1e5),C.exam(M,'curated',SC,1e5)]+([C.exam(M,'curated',SD,1e6),C.exam(M,'curated',SC,1e6)] if last else [])
    print('%s seed %d kind %d units %.2e: direct %s consequences %s'%(world,seed,kind,A.units,f(e[0]),f(e[1]))+(' | 1e6: %s %s'%(f(e[2]),f(e[3])) if last else ''),'| rules %d of terms %d forms %d asked %d found %d wrong %s | %.0f+%.0f+%.0f s'%(len(M.rules),(M.rules['own']==4).sum(),len(A.memory),A.quantities,sum(y>0 for y,_ in A.asked.values()),[int((x[:,0]==-1).sum()) for x in e],t1-t0,t2-t1,time.time()-t2),flush=True)
pickle.dump((M.pack(),A,None),open('/home/claude/lab14/g15_%s_%d_%d.pkl'%(world,seed,kind),'wb'))
if kind&8:
    names=['','x','x^2','x^3','x^4','ln x','1/x','e^x']; w=lambda c:('*'.join(s for s in (names[c>>2],['','Q','Q^2'][c&3]) if s) or '1')
    print('sets of terms that it made:',flush=True)
    for it,p in zip(M.items,M.itemw): print('   %.2f'%p,', '.join(w(int(c)) for c in it[1:1+it[0]]),flush=True)
    print('relations that held most:',[(' , '.join(w(c) for c in k),round(v,1)) for k,v in A.relations.most_common(14)],'of',A.tried_items,'sets tried',flush=True)
