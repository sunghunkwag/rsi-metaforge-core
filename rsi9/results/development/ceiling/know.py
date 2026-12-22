"""What would remembering earlier streams give on a kind never met? The learner reads streams of all other kinds before the test stream."""
import sys, json, time; sys.path.insert(0, 'REPO_WITH_LARGER_TABLES')
import numpy as np
from rsi9 import engine as E, world
part, parts = int(sys.argv[1]), int(sys.argv[2])
rows = [r for r in json.load(open('frame/adapted_2_1.json'))]
L = json.load(open('registered/lives/life_self_2.json'))['days'][-1]['learner']
S = {(p, k): None for p in ('gate', 'train') for k in world.kinds(p)}
everything = [(k, i) for p in ('gate', 'train') for k in world.kinds(p) for i in (0, 1, 2)]
rng = np.random.default_rng(1)
for n, r in enumerate(rows):
    if n % parts != part: continue
    x = np.asarray(world.stream(r['kind'], r['instance']), np.uint8).tobytes(); h = len(x) // 2; out = {}
    for size in (0, 64, 256, 1024):
        past = [(k, i) for k, i in everything if k != r['kind']]; past = [past[j] for j in rng.permutation(len(past))]
        prior = b''.join(np.asarray(world.stream(k, i), np.uint8).tobytes() for k, i in past)[:size * 1024]
        t = time.time(); A = E.Learner(L, len(prior) + len(x) + 8); A.read(prior); A.read(x[:h]); out[size] = A.read(x[h:]) / h; out[f't{size}'] = round(time.time() - t, 1); del A
    print(json.dumps({'kind': r['kind'], **out}), flush=True)
