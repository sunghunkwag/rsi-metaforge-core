"""minds and archives of rsi13 in the sizes of the lab's core"""
import sys,pickle; sys.path.insert(0,'/home/claude/w14'); sys.path.insert(0,'/home/claude/rsi-metaforge-core')
import numpy as np
from rsi14 import engine as N, learn as L
def rule(t):
    o=np.zeros(1,N.tree_t)[0]
    for k in t.dtype.names:
        if k=='place': o[k][:len(t[k])]=t[k]
        else: o[k]=t[k]
    return o
def parts(x,axis,fill=0.):       # 4 parts -> PARTS
    pad=[(0,0)]*x.ndim; pad[axis]=(0,N.PARTS-4); return np.pad(x,pad,constant_values=fill)
def mind(P,wholes=(None,None),menu=0.):
    P=dict(P); n=len(P['rules']); P['rules']=np.array([rule(t) for t in P['rules']],N.tree_t) if n else np.zeros(0,N.tree_t)
    r=P['rate']; more=r[1:].reshape(n,4,*r.shape[1:]); more=np.concatenate([more]+[more[:,1:2]]*(N.PARTS-4),1); P['rate']=np.concatenate([r[:1],more.reshape(-1,*r.shape[1:])]); m=P['menu']; P['menu']=np.concatenate([m*(1-menu),np.full((*m.shape[:2],1),menu,m.dtype)],2); return N.Mind.unpack(P,wholes)
def archive(A):
    B=L.Archive()
    for k,v in A.__dict__.items(): setattr(B,k,v)
    B.rules={g:(rule(t),n) for g,(t,n) in A.rules.items()}; B.origin={g:parts(o,0) for g,o in A.origin.items()}; B.menus=np.concatenate([A.menus,np.zeros((*A.menus.shape[:2],1,2))],2); out=[]
    for sigs,m in A.study:
        z=m[:,4:].reshape(len(m),len(sigs),5); w=np.full((len(m),len(sigs),N.PARTS+1),-1,np.float32); w[:,:,:4]=z[:,:,:4]; w[:,:,-1]=z[:,:,4]; f=m[:,2]; head=m[:,:4].copy(); head[:,2]=np.where(f>=0,(f//4)*N.PARTS+f%4,f); out.append((sigs,np.concatenate([head,w.reshape(len(m),-1)],1).astype(np.float32)))
    B.study=out; return B
def load(f,menu=0.):
    P,A,_=pickle.load(open(f,'rb')); A=archive(A); return mind(P,(A.memory.packed(),None),menu),A
