"""Does a learner that grew on data learn faster which step proves a goal? Bits for the right last step, given hypotheses and goal, in the order of the book."""
import json, sys, time; sys.path.insert(0, 'REPO')
import numpy as np
from rsi9 import engine as E
from rsi9.experiments.exams import BY_HAND
T = [t for t in json.load(open('prop.json')) if t['root']]
def bits(g, part=False):
    A = E.Learner(g, 1 << 20); out = []
    for t in T:
        A.read(('|'.join(t['hyps'] + [t['goal']]) + ':').encode()); out.append(A.read((t['root'] + '\n').encode()))
    return np.array(out)
D = 'registered/lives/life_%s_%d.json'
L = {(a, s): json.load(open(D % (a, s)))['days'] for a in ('self', 'frozen', 'hand', 'soup') for s in (1, 2, 3, 4)}
print(len(T), 'theorems'); n = len(T)
def show(name, B): B = np.mean(B, axis=0); print(f"{name:32s} all {B.mean():.2f} bits a step   first half {B[:n // 2].mean():.2f}   second half {B[n // 2:].mean():.2f}   steps of at most 5 bits, second half: {np.mean(B[n // 2:] <= 5):.2f}", flush=True)
show('birth (one empty slot)', [bits(E.BLANK)]); show('15 slots written by hand', [bits(BY_HAND)])
for d in (1, 4, 32, 128): show(f'grown learner, day {d}', [bits(L['self', s][d]['learner']) for s in (1, 2, 3, 4)])
for a in ('frozen', 'hand', 'soup'): show(f'life "{a}", day 128', [bits(L[a, s][128]['learner']) for s in (1, 2, 3, 4)])
