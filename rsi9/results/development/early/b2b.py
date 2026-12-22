"""asleep, with the council: from learners of several ages, the author of a grown life against the author of birth and hand-written variation"""
import sys, time, json, numpy as np
sys.path.insert(0,'/home/claude/rsi9')
from rsi9 import engine as E, world
from rsi9.life import state, Improver, Record, sleep, Sleep
from rsi9.experiments.exams import panel
part=int(sys.argv[1]); out=sys.argv[2]
D='/home/claude/work/hosted2/lives/'; S=json.load(open(D+'life_self_201.json')); H=json.load(open(D+'life_hand_202.json'))
last=state(S,32)[0]; r=state(H,64)[1]; neutral=Record(r.kept, r.dropped[::len(r.dropped)//len(r.kept)])
P=panel('dev'); whole=E.Streams([x for _,_,x in P]); tr=np.array([k.startswith('train') for k,_,_ in P])
rows=[]
for sname,start in (('day2',state(H,2)[0]),('day8',state(H,8)[0]),('day64',state(H,64)[0])):
    b0=whole.set(start)/whole.len
    for rep in range(4):
        if rep%2!=part: continue
        for name in ('last','birth','hand'):
            imp=Improver('self',last) if name=='last' else Improver('self',E.BLANK) if name=='birth' else Improver('hand')
            if name!='hand': imp.study(neutral)
            g=start; c=time.process_time(); w=E.METER.ns
            for step in range(3):
                o,i=(np.random.default_rng([20261222,q,777,rep,step]) for q in (12,13))
                g,taken,_,_=sleep(imp,neutral,g,[],world.batches,o,i,Sleep())
                b=whole.set(g)/whole.len; whole.forget()
                l=100*np.log(b0/b)
                rows.append(dict(start=sname,rep=rep,author=name,step=step+1,gate=float(l[~tr].mean()),train=float(l[tr].mean()),taken=len(taken),cpu=time.process_time()-c,work=E.METER.ns-w))
            print(rows[-1],flush=True)
            json.dump(rows,open(out,'w'))
