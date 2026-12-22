"""How far away is the ceiling when experience goes on? Bits a byte of the last 64 KB of long real streams after more and more of the same."""
import sys, json, time, glob, os; sys.path.insert(0, 'REPO_WITH_LARGER_TABLES')
import numpy as np
from rsi9 import engine as E
from rsi9.experiments.exams import BY_HAND
def gather(paths, size, strip=0):
    out = b''
    for p in paths:
        try: d = open(p, 'rb').read()
        except OSError: continue
        out += d[strip:]
        if len(out) >= size: break
    return out[:size]
rng = np.random.default_rng(0); N = 4 << 20
py = sorted(glob.glob('/usr/lib/python3*/**/*.py', recursive=True)) + sorted(glob.glob('/usr/local/lib/python3*/**/*.py', recursive=True)); py = [py[i] for i in rng.permutation(len(py))]
h = sorted(glob.glob('/usr/include/**/*.h', recursive=True)); h = [h[i] for i in rng.permutation(len(h))]
so = sorted(glob.glob('/usr/lib/x86_64-linux-gnu/*.so*')); so = [p for p in so if os.path.isfile(p) and not os.path.islink(p) and os.path.getsize(p) > 200000]; so = [so[i] for i in rng.permutation(len(so))]
streams = {'python source': gather(py, N), 'C headers': gather(h, N), 'machine code (.so files)': gather(so, N)}
L = json.load(open('registered/lives/life_self_2.json'))['days'][-1]['learner']
for name, d in streams.items():
    tail = 65536; print(name, len(d), flush=True); out = {}
    for who, g in (('15 slots written by hand', BY_HAND), ('grown learner, day 128', L)):
        row = []
        for n in (8, 32, 128, 512, 2048, (len(d) - tail) // 1024):
            if n * 1024 > len(d) - tail: continue
            x = d[len(d) - tail - n * 1024:]; t = time.time(); A = E.Learner(g, len(x) + 8); A.read(x[:-tail]); b = A.read(x[-tail:]) / tail; del A; row.append((n, round(b, 3), round(time.time() - t)))
        print('  ', who, row, flush=True)
