import sys, json, ctypes, subprocess, os; sys.path.insert(0, 'REPO')
import numpy as np
from rsi9 import engine as E, exam as X, world
W = 'frame/'
subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', W + 'libframe.so', W + 'frame.c', '-lm'], check=True)
class Opt(ctypes.Structure): _fields_ = [(n, ctypes.c_int) for n in ('raw', 'fast', 'hist', 'layer2', 'apm', 'c0sel', 'inherit')] + [('lr', ctypes.c_float), ('lr2', ctypes.c_float), ('apm_rate', ctypes.c_int), ('decay', ctypes.c_float), ('trustlimit', ctypes.c_int), ('run', ctypes.c_int)]
lib = ctypes.CDLL(W + 'libframe.so')
def ev(lines, x, **o):
    s, r = E.split(lines); a = (ctypes.c_char_p * len(s))(*[q.encode() for q in s]); b = (ctypes.c_char_p * len(r))(*[q.encode() for q in r]); u, v = ctypes.c_double(), ctypes.c_double()
    d = np.asarray(x, np.uint8).tobytes(); p = dict(raw=0, fast=0, hist=0, layer2=0, apm=0, c0sel=0, inherit=0, lr=E.RATE, lr2=0.002, apm_rate=6, decay=0.0, trustlimit=255, run=0) | o
    lib.frame_eval(a, len(s), b, len(r), d, len(d), len(d) // 2, ctypes.byref(Opt(**p)), ctypes.byref(u), ctypes.byref(v)); return v.value / (len(d) - len(d) // 2)
if __name__ == '__main__':
    rows = [r for r in json.load(open(sys.argv[1])) if r['share'] == 1]
    data = [(r, world.stream(r['kind'], r['instance'])) for r in rows]
    base = np.array([ev(r['learner'], x) for r, x in data]); print(len(rows), 'streams; as measured by the engine', round(float(np.exp(np.mean(np.log([r['after'] for r in rows])))), 4), 'by this copy', round(float(np.exp(np.log(base).mean())), 4), 'largest difference', round(float(np.abs(base / [r['after'] for r in rows] - 1).max()), 5))
    V = {'second layer': dict(layer2=1), 'second layer by partial byte': dict(layer2=2), 'second layer, faster': dict(layer2=2, lr2=.01), 'apm order 0+1': dict(apm=1), 'apm order 0': dict(apm=2), 'partial byte as a selector': dict(c0sel=1), 'weights inherited': dict(inherit=1),
         'raw as second input': dict(raw=1), 'fast counter as second input': dict(fast=1), 'run/confidence input': dict(run=1), 'history of 2 bits in the trust': dict(hist=1), 'history of 3 bits': dict(hist=2), 'rate x0.5': dict(lr=.005), 'rate x2': dict(lr=.02), 'rate x3': dict(lr=.03), 'rate decays from x3': dict(decay=2.0), 'rate decays from x6': dict(decay=5.0), 'trust forgets faster': dict(trustlimit=60), 'trust slower': dict(trustlimit=1000)}
    for n, o in V.items():
        g = 100 * np.log(base / np.array([ev(r['learner'], x, **o) for r, x in data])); print(f"{n:34s} {g.mean():+.2f} +- {g.std(ddof=1) / len(g) ** .5:.2f}  better on {(g > 0).sum()}/{len(g)}", flush=True)
