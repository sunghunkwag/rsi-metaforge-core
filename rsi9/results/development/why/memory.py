"""Development only: knowledge kept from earlier streams, on the gate kinds (never awake in), with the learners of day 128 of the
repaired lives 17-20, without rewriting. python mem.py SEEDS OUT"""
import sys, json, ctypes, time
sys.path.insert(0, 'REPO')
import numpy as np
from rsi9 import engine as E, world
lib = ctypes.CDLL('libmem.so'); lib.mem_eval.restype = ctypes.c_double
lib.mem_eval.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float]
def bits(lines, primer, x, half, mode, wmem=1.0):
    s, r = E.split(lines); a = (ctypes.c_char_p * len(s))(*[q.encode() for q in s]); b = (ctypes.c_char_p * len(r))(*[q.encode() for q in r])
    buf = bytes(primer) + bytes(x)
    return lib.mem_eval(a, len(s), b, len(r), buf, len(primer), len(x), half, mode, wmem)
train = world.kinds('train')
P = {k: np.concatenate([world.stream(k, i, 0, 8192) for i in (0, 1, 2)]).tobytes() for k in train}
P1 = b''.join(world.stream(k, 0, 0, 8192).tobytes() for k in train)
rows = []
for seed in [int(s) for s in sys.argv[1].split(',')]:
    g = json.load(open(f'repaired/lives/life_self_{seed}.json'))['days'][-1]['learner']
    for k in world.kinds('gate'):
        x = world.stream(k, world.DEV_INSTANCE); h = len(x) // 2; t = time.time()
        base = bits(g, b'', x, h, 0)
        choice = min(train, key=lambda q: bits(g, P[q], x[:h], h, 1))           # the train kind whose memory reads the first half best
        out = {'seed': seed, 'kind': k, 'base': base, 'all, learning': bits(g, P1, x, h, 1), 'all, learning, starts unheard': bits(g, P1, x, h, 1, 0.0),
               'all, frozen': bits(g, P1, x, h, 2), 'chosen': choice, 'chosen, learning': bits(g, P[choice], x, h, 1), 'chosen, starts unheard': bits(g, P[choice], x, h, 1, 0.0)}
        out['seconds'] = round(time.time() - t, 1); rows.append(out); json.dump(rows, open(sys.argv[2], 'w'))
        print(k, {a: round(100 * np.log(base / v), 2) for a, v in out.items() if isinstance(v, float) and a != 'base' and a != 'seconds'}, choice, out['seconds'], flush=True)
