"""awake with the council: a prototype of the new waking"""
import sys, json, time
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, world as W, life as LF, exam as X
from rsi9.life import state, Improver, Record, Wake, fresh, wake
from rsi9.experiments.exams import BY_HAND, panel
def wake2(improver, record, learner, stream, rng, work=.8e9, heard=60, listen=4096, waiting=60, moves=6, selectors=2, told=5, keep=16., price=2., know=1024, checks=(1., .5), brief=40):
    start, end = E.METER.ns, E.METER.ns + work
    S, T, K = E.Streams([stream]), E.Streams([stream[:listen]]), E.Streams([stream[:know]])
    base = float(S.set(learner)[0]); new = fresh(K, learner); improver.begin(record, learner)
    pool, kept_all, dropped_all, rounds, checked = {}, [], [], 0, 0
    own = {p: T.slot(p) for p in E.split(learner)[0]}
    cost = lambda x: price * len(x)
    while E.METER.ns < end:
        rounds += 1; kept = []; fresh_lines = []
        for x in improver.propose(rng, heard, new, selector=False):
            if E.METER.ns >= end: break
            pool[x] = T.slot(x); fresh_lines.append(x)
        slots, sels = E.split(learner); names = list(pool)
        mv, alone = S.council([own[p] for p in slots] + [pool[x] for x in names], [cost(p) for p in slots] + [keep + cost(x) for x in names], len(slots), listen, [len(stream) / listen], moves, brief)
        value = dict(zip(names, alone))
        best = None
        for q in sorted({max(1, int(round(f * len(mv)))) for f in checks}, reverse=True) if mv else []:
            team = list(slots); came, gone = [], []
            for a, b, _ in mv[:q]:
                x = (slots + names)[a]
                if b >= 0:
                    y = (slots + names)[b]; team[team.index(y)] = x; gone.append(y)
                else: team.append(x)
                came.append(x)
            g = tuple(team) + tuple('!' + s for s in sels)
            b1 = float(S.trial(g)[0]); checked += 1
            net = base - b1 + sum(map(cost, gone)) - sum(cost(x) + keep for x in came)
            if best is None or net > best[0]: best = (net, g, came, gone, b1)
        if best and best[0] > 0:
            net, g, came, gone, b1 = best
            learner = g; S.set(g); S.forget(); base = float(S.base[0]); kept += [x for x in came if x in E.split(g)[0]]
            for x in came: own[x] = pool.pop(x)
            for x in gone: own.pop(x, None)
        # selectors
        tried = []
        for x in improver.propose(rng, selectors, new, selector=True):
            if E.METER.ns >= end: break
            gain = base - float(S.added(x)[0]) - cost(x); tried.append((gain, x)); checked += 1
        for gain, x in sorted(tried, key=lambda o: -o[0])[:1]:
            if gain < -50: continue
            sort = E.split(learner)[1]; freed = lambda at: 0. if at is None else cost(sort[at])
            at, b = min(S.places(x), key=lambda o: float(o[1][0]) - freed(o[0]))
            if base - float(b[0]) + freed(at) - cost(x) > keep:
                learner = E.placed(learner, x, at); base = float(S.set(learner)[0]); S.forget(); kept.append(x)
        order = sorted((x for x in value if x not in kept), key=lambda x: -value[x])
        promising = [x for x in order if value[x] > keep + cost(x)][:told][::-1]
        dropped = [x for x in fresh_lines if x in value and value[x] <= cost(x)] + [x for g, x in tried if g <= 0]
        improver.note(kept, promising, dropped); kept_all += kept; dropped_all += dropped
        for x in order[waiting:]: pool.pop(x, None)
    return learner, kept_all, dropped_all, (rounds, checked, base)
def trial(self, lines):
    """The code lengths of another learner on this batch; the learner at hand stays."""
    keep = (self.slots, self.sels, self.X, self.R, self.error, self.room, self.said, self.base)
    out = self.set(lines); self.slots, self.sels, self.X, self.R, self.error, self.room, self.said, self.base = keep
    return out
E.Streams.trial = trial
if __name__ == '__main__':
    part = int(sys.argv[1]); D = {s: {a: json.load(open(f'/home/claude/work/hosted/lives/life_{a}_{s}.json')) for a in ('self', 'hand')} for s in (201, 202)}
    A = {}
    for s, o in ((201, 202), (202, 201)):
        g, rec = state(D[s]['self'], 64); nrec = state(D[o]['hand'], 64)[1]; imp = Improver('self', g); imp.study(nrec); b = Improver('self', E.BLANK); b.study(nrec); A[s] = (imp, b, nrec, g)
    conf = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {'council': {}}
    out = {}
    for n, (k, i, x) in enumerate(panel('dev')):
        if n % 2 != part: continue
        for s in A:
            imp, bl, nrec, g = A[s]; r = {}; b0 = X.second_half(BY_HAND, x, 8192)
            t = time.process_time(); w = E.METER.ns; c = wake(imp, nrec, BY_HAND, x[:8192], np.random.default_rng([5, n]), Wake())[0]; r['old'] = (b0, X.second_half(c, x, 8192), 0, time.process_time() - t, E.METER.ns - w)
            for name, kw in conf.items():
                t = time.process_time(); w = E.METER.ns; c, kept, dr, info = wake2(imp, nrec, BY_HAND, x[:8192], np.random.default_rng([5, n]), **kw); t = time.process_time() - t
                r[name] = (b0, X.second_half(c, x, 8192), info[0], t, E.METER.ns - w)
            out[f'{k}/{i}/{s}'] = r
        json.dump(out, open(f'/home/claude/work/{sys.argv[3] if len(sys.argv) > 3 else "council2"}_{part}.json', 'w'))
