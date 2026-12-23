"""growth in the world of direct quantities (d), of consequences (c) or of both (dc): grow14.py WORLD SEED levels(M, comma) [explore settings as k=v,..]"""
import sys,json,time,pickle; sys.path.insert(0,'/home/claude/w14'); sys.path.insert(0,'/home/claude/lab14')
import numpy as np
from rsi14 import chain as C, learn as L, engine as N, world as W
K=json.load(open('/home/claude/lab14/cons.json')); old=W.rows; base=old('curated'); more=[]; at={'life':[],'screen':[]}
for part in ('life','screen'):
    for k,j,s in K[part]: at[part].append(len(base)+len(more)); q=base[k]; more.append({**q,'solve':(j,s)})
wide=base+more; W.rows=lambda name: wide if name=='curated' else old(name)
direct=W.life(1.0); LIFE={'d':direct,'c':np.array(at['life']),'dc':np.r_[direct,at['life']]}
SD=np.sort(np.random.default_rng(78).permutation(W.curated()['screen'])[:400]); SC=np.sort(np.random.default_rng(3).permutation(at['screen'])[:400])
if __name__=='__main__':
    world,seed=sys.argv[1],int(sys.argv[2]); lv=[float(x)*1e6 for x in sys.argv[3].split(',')]; th=dict((k,float(v)) for k,v in (a.split('=') for a in sys.argv[4].split(','))) if len(sys.argv)>4 else {}
    pool=LIFE[world]; M,A=N.Mind(),L.Archive(); t=time.time(); e0=[C.exam(M,'curated',ks,p) for ks in (SD,SC) for p in (1e5,1e6)]; print(world,seed,'birth',' '.join('%.1f'%(100*np.mean(x[:,0]==1)) for x in e0),flush=True)
    for g,u in enumerate(lv):
        t0=time.time(); A=A.plus(C.explore(M,A,u,seed*1000+10*g,pool,True,**th)); t1=time.time(); M=L.learned(A); t2=time.time(); e=[C.exam(M,'curated',ks,p) for ks in (SD,SC) for p in (1e5,1e6)]
        print('%s seed %d all units %.2e: direct %s | consequences %s | wrong %s rules %d forms %d asked %d found %d | %.0f+%.0f+%.0f s'%(world,seed,A.units,'/'.join('%.1f'%(100*np.mean(x[:,0]==1)) for x in e[:2]),'/'.join('%.1f'%(100*np.mean(x[:,0]==1)) for x in e[2:]),[int((x[:,0]==-1).sum()) for x in e],
            len(M.rules),len(A.memory),A.quantities,sum(y>0 for y,_ in A.asked.values()),t1-t0,t2-t1,time.time()-t2),flush=True)
    pickle.dump((M.pack(),A,None),open('/home/claude/lab14/g14_%s_%d.pkl'%(world,seed),'wb'))
