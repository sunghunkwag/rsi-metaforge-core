"""levels of substances that settle one after the other, to any depth: deep2.py MOSTDEPTH"""
import sys,glob,json,time,collections; sys.path.insert(0,'/home/claude/lab14')
from deep import *
MOST=int(sys.argv[1]) if len(sys.argv)>1 else 5; BIG=5000
def has(t,s): return t==('v',s) if t[0] in ('v','n') else any(has(k,s) for k in t[1:])
def job2(path):
    out=[]; m=path.split('/')[-2]
    try: Q=D.quantities(path)
    except Exception: return m,out
    net0={n[12:]:t for n,t in Q if n.startswith('net rate of ') and size(t)<=1500}; net0={s:t for s,t in net0.items() if has(t,s)}
    for go in range(3):
        rng=np.random.default_rng([int(m[5:]),go]); net=dict(net0); depth=0
        while net and depth<MOST:
            order=[list(net)[k] for k in rng.permutation(len(net))]; step=None
            if depth: order.sort(key=lambda s: s not in fresh)                      # one that the last one has changed
            for s in order[:12]:
                t=net[s]
                if size(t)>BIG: continue
                l,at=law(t)
                if s not in at or l.d<2 or l.d>300: continue
                w=l.sense(at[s],rng.uniform(.5,3,(64,l.d)))
                if not w: continue
                li=linear(t,s); touched=depth==0 or s in fresh
                if touched: out.append((depth+1,l.text,l.d,at[s],w,li))
                if li: step=s; break
            if step is None: break
            t=net.pop(step)
            try: g=B._plain(('/',put(t,step,('n',0.0)),('-',put(t,step,('n',0.0)),put(t,step,('n',1.0)))))
            except Exception: break
            fresh=set(); new={}
            for s,u in net.items():
                if has(u,step):
                    try: u=B._plain(put(u,step,g))
                    except Exception: continue
                    if size(u)>BIG or not has(u,s): continue
                    fresh.add(s)
                new[s]=u
            net=new; depth+=1
            if not fresh: break
    return m,out
if __name__=='__main__':
    t=time.time(); F=sorted(glob.glob('/home/claude/sources/biomodels/final/*/*_url.xml'))
    with mp.get_context('fork').Pool(2) as p: R=p.map(job2,F,chunksize=2)
    c=W.curated(); screen={W.model_of('curated',int(k)) for k in c['screen']}; out={'life':[],'screen':[]}; had=set(); n=collections.Counter(); li=collections.Counter()
    for m,o in sorted(R,key=lambda r:r[0] in screen):
        for depth,text,d,j,s,l in o:
            if (text,j) in had: continue
            had.add((text,j)); part='screen' if m in screen else 'life'; out[part].append(dict(text=text,d=d,solve=[j,s],models=[m],linear=l,depth=depth)); n[part,depth]+=1; li[depth]+=l
    print({k:n[k] for k in sorted(n)},'linear again',{k:round(li[k]/(n['life',k]+n['screen',k]),2) for k in sorted(li)},'%.0f s'%(time.time()-t)); json.dump(out,open('/home/claude/lab14/deep2.json','w'))
