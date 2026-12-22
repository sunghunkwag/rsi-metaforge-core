"""How much room for authors is there when a stream is long? Waking on 256 KB, scored on the next 64 KB, with one and four shares of computing."""
import sys, json, time, glob, os; sys.path.insert(0, 'REPO_WITH_LARGER_TABLES')
import numpy as np
from rsi9 import engine as E
from rsi9.life import state, Improver, Record, Wake, wake
from rsi9.experiments.exams import BY_HAND
which, seed = sys.argv[1], 1
rng = np.random.default_rng(0)
def gather(paths, size):
    out = b''
    for p in paths:
        try: out += open(p, 'rb').read()
        except OSError: pass
        if len(out) >= size: break
    return out[:size]
py = sorted(glob.glob('/usr/lib/python3*/**/*.py', recursive=True)) + sorted(glob.glob('/usr/local/lib/python3*/**/*.py', recursive=True)); py = [py[i] for i in rng.permutation(len(py))]
so = [p for p in sorted(glob.glob('/usr/lib/x86_64-linux-gnu/*.so*')) if os.path.isfile(p) and not os.path.islink(p) and os.path.getsize(p) > 200000]; so = [so[i] for i in rng.permutation(len(so))]
CTX, TEST = int(sys.argv[2]) << 10, 65536
d = gather(py if which == 'python' else so, 2 << 20)[1 << 20:][:CTX + TEST]; x = np.frombuffer(d, np.uint8)
import ctypes
BITS = ctypes.c_int.in_dll(E.lib(), 'ULM_BITS')
def score(g):
    BITS.value = 20; A = E.Learner(g, len(d) + 8); BITS.value = 15; A.read(d[:CTX]); return A.read(d[CTX:]) / TEST
D = 'registered/lives/life_%s_%d.json'
L = json.load(open(D % ('self', seed))); H = json.load(open(D % ('hand', seed))); last, rec = state(L, 128); hand, hrec = state(H, 128)
cfg = Wake(listen=min(65536, CTX), know=2048); unit = float(sys.argv[3]) * 1e9
print(which, len(d), 'before: grown', round(score(last), 4), 'by hand', round(score(BY_HAND), 4), 'birth', round(score(E.BLANK), 4), flush=True)
import dataclasses
for name, im, r, g, share in (('grown author', Improver('self', last), rec, last, 1), ('author of birth', Improver('self', E.BLANK), rec, last, 1), ('hand-written variation', Improver('hand'), hrec, last, 1), ('grown author', Improver('self', last), rec, last, 4), ('author of birth', Improver('self', E.BLANK), rec, last, 4), ('hand-written variation', Improver('hand'), hrec, last, 4)):
    t = time.time(); E.METER.ns = 0; q, kept, _, course = wake(im, r, g, x[:CTX], np.random.default_rng(5), dataclasses.replace(cfg, work=unit * share)); s = score(q)
    print(f"  {name:24s} x{share}: {s:.4f} bits a byte   first part {course[0][2] / CTX:.4f} > {course[-1][2] / CTX:.4f}  rounds {len(course) - 1}  {time.time() - t:.0f} s", flush=True)
