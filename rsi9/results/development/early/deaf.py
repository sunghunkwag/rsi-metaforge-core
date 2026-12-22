import sys, json, dataclasses, numpy as np
sys.path.insert(0,'/home/claude/rsi9')
from rsi9 import engine as E, exam, world
from rsi9.life import *
from rsi9.experiments.exams import panel, BY_HAND
part=int(sys.argv[1]); S=json.load(open('/home/claude/work/reh/lives/life_self_101.json')); a,rec=state(S,26)
imp=Improver('self',a); rows=[]
for n,(k,i,x) in enumerate(panel('dev')):
    if n%2!=part: continue
    r={c: exam.acquire(imp,rec,BY_HAND,x,n,Wake(deaf=c=='deaf')) for c in ('hears','deaf')}
    rows.append((k,)+tuple(r[c][q] for c in ('hears','deaf') for q in ('after','cpu','work','tries')))
    json.dump(rows,open(f'/home/claude/work/deaf_{part}.json','w'))
