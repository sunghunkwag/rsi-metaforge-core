import json, sys, numpy as np
b=[]
for q in (0,1): b+=json.load(open(f'/home/claude/work/{sys.argv[1]}_{q}.json'))
for s in dict.fromkeys(x['start'] for x in b):
    v={(x['rep'],x['author']):(x['gate']*12+x['train']*16)/28 for x in b if x['start']==s and x['step']==3}
    reps=sorted({k[0] for k in v})
    for o in ('birth','hand'):
        x=np.array([v[(r,'last')]-v[(r,o)] for r in reps if (r,'last') in v and (r,o) in v]); print(s,'last -',o,np.round(x,2),'mean',x.mean().round(2))
    print('   levels', {k: np.round([v[(r,k)] for r in reps if (r,k) in v],2).tolist() for k in ('last','birth','hand')}, 'cpu', {k: round(np.mean([x['cpu'] for x in b if x['start']==s and x['step']==3 and x['author']==k]),1) for k in ('last','birth','hand')})
