import sys; sys.path.insert(0,'/home/claude/lab14'); sys.path.insert(0,'/home/claude/w14')
from one import *
exec(open('/home/claude/lab13/t19x.py').read())
def way(o):
    w=o['way']; at=0; out=[]
    for _ in range(o['steps']):
        kind,i,p=(int(v) for v in w[at:at+3]); at+=3
        if kind==1: out.append('v%d:=%s'%(i,N.PLACES[p])); continue
        n,root,root2,np_,own=(int(v) for v in w[at:at+5]); t=np.zeros(1,N.tree_t)[0]; t['n'],t['root'],t['root2'],t['np'],t['own']=n,root,root2,np_,own; t['place'][:]=w[at+5:at+5+N.MAXP]; at+=5+N.MAXP
        for z in range(n): t['op'][z],t['a'][z],t['b'][z]=w[at+5*z:at+5*z+3]; t['num'][2*z:2*z+2]=w[at+5*z+3:at+5*z+5]
        at+=5*n; out.append('G(v%d) of %s'%(i,N.show(t)))
    return out
if __name__=='__main__':
    R=pickle.load(open('/tmp/opens.pkl','rb')); G=collections.defaultdict(list)
    most=int(sys.argv[1]); 
    for k,right,units,opens in R:
        if right==1: continue
        for o in opens:
            if o['n']<=most:
                s=sign(o['n'],o['diag'],o['prof'])
                if s: G[s].append((k,o))
    left={k for v in G.values() for k,_ in v}; shown=0
    while left and shown<int(sys.argv[2]):
        s=max(G,key=lambda s:len({k for k,_ in G[s]}&left)); g={k for k,_ in G[s]}&left; left-=g
        k,o=min(((k,o) for k,o in G[s] if k in g),key=lambda a:(a[1]['steps'],len(W.rows('curated')[a[0]]['text']))); shown+=1
        print('##',len(g),'quantities; %d variables of v%s, units on it %.0f'%(o['n'],list(o['rel']),max(o['own'] for _,o in G[s])),'|',' ; '.join(way(o))[:300]); x=infix(W.rows('curated')[k]['text']); print('    ',k,W.rows('curated')[k]['d'],x[:int(sys.argv[3])])
