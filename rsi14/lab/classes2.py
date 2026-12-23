"""which consequences are found out now? classes2.py MIND.pkl(rsi14) relates"""
import sys; sys.path.insert(0,'/home/claude/lab14')
from classes import *
P,A,_=pickle.load(open(sys.argv[1],'rb')); M=N.Mind.unpack(P,(A.memory.packed(),None)); import relexam; relexam.M=M; K_=[kind(int(k)) for k in SC]; d=np.array([wide[int(k)]['d']-1 for k in SC])
with mp.get_context('fork').Pool(2) as Q: R=np.array(Q.map(job,[(k,1e6,0,int(sys.argv[2])) for k in SC],chunksize=4))
for name in ('linear','1/1','2/0','2/1','2/2','3/2','3/3','4/4','more'):
    m=np.array([x==name for x in K_]); 
    if m.any(): print(name,'n',m.sum(),'found %.0f%%'%(100*np.mean(R[m,0]==1)),'| up to 10 variables: %d, %.0f%% | 11-20: %d, %.0f%% | more: %d, %.0f%%'%tuple(v for a,b in ((0,10),(11,20),(21,400)) for v in ((m&(d>=a)&(d<=b)).sum(),100*np.mean(R[m&(d>=a)&(d<=b),0]==1) if (m&(d>=a)&(d<=b)).any() else -1)))
sys.path.insert(0,'/home/claude/lab13'); exec(open('/home/claude/lab13/t19x.py').read())
for i in np.flatnonzero(R[:,0]!=1):
    k=int(SC[i]); 
    if K_[i] in ('linear','2/0','2/1','2/2','1/1') and d[i]<=14: print(k,K_[i],d[i],'solve v%d in'%wide[k]['solve'][0],infix(wide[k]['text'])[:230])
