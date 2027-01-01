"""A pack whose copies go ahead with the practised hand (next56): is what is shown what has really been lived? argv: PROGRAM NET.pkl NAME [MOMENTS]
1. The moves in the log, made once more in new worlds of the same seeds, lead through the very same sights. 2. What is said to have been done is what was done. 3. Kept in the middle and taken up again it goes on in the same way."""
import os, sys, pickle, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, netpath, name = sys.argv[1:4]; long = int(sys.argv[4]) if len(sys.argv) > 4 else 96; sys.path[:0] = [program]; sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import craft as K, forks, worlds as W
    forks.Brood.here = forks.Brood(); craft, C, weigh = K.Craft(pickle.load(open(netpath, "rb"))["net"]), 4, (1., -1.27)
    def visit(seed, guided, other=None):
        p = W.Pack(name, C, C, seed, 256); out, at, d = W.blank(C, 256), np.arange(C), np.random.default_rng(seed); J = p.joints
        ok = p.lead(craft, weigh) if guided else None; p.step(None, out, at); hold, told, t0, looks, led, taken = np.zeros(J), [], time.time(), 0, 0, 0; sights = [p.reads(p.sight).copy()]; held = []
        for t in range(long):
            if t and t % 8 == 0 and not out["lent"][0]:
                hands = d.choice(np.arange(-4, 5) / 4, (8, C, J)); gain, cost, over, done, ticks, *_ = p.futures(hands.astype(np.float32), 16, False, 2); looks += 1
                y = np.concatenate([(np.nan_to_num(gain[:, :, b]) * weigh[0] + np.nan_to_num(cost[:, :, b]) * weigh[1]).sum(1) for b in range(2)]); hold = np.concatenate([hands[:, 0], hands[:, 1]])[int(y.argmax())]
            p.step(np.repeat(hold[None], C, 0).astype(np.float32), out, at); lent = bool(out["lent"][0]); x = p.reads(p.sight); sights.append(x.copy()); told.append((float(out["gain"][0]), float(out["cost"][0]), float(out["dt"][0]), bool(out["ended"][0]), bool(out["cut"][0])))
            assert (x[1:] == x[:1]).all(), ("the copies see different things", t); assert all((out[k][1:C] == out[k][:1]).all() for k in ("gain", "cost", "dt", "ended", "cut", "lent", "taken", "led", "index", "piece", "count", "whole")), ("or are told different things", t)
            led += lent; taken += bool(out["taken"][0]); real = (out["led"][0, :J].astype(float) - 4) / 4 if out["led"][0, 0] < 255 else hold; held.append((real.copy(), hold.copy(), lent, bool(out["taken"][0])))
            if other is not None and t == other: kept = pickle.loads(pickle.dumps(p.keep())); p.close(); p = W.Pack.take_up(kept); p.lead(craft, weigh) if guided else None
        return p, ok, sights, told, held, (looks, led, taken, time.time() - t0)
    p, ok, sights, told, held, n = visit(4711, True)
    print(name, "guided:", ok, "| looks", n[0], "| moments led", n[1], "| led without having been told", n[2], "| a moment brings", round(np.mean([x[0] + weigh[1] * x[1] for x in told]), 4), "|", round(n[3], 1), "s", flush=True)
    # 1. the log in new worlds
    q = W.Pack(name, C, C, 4711, 256); q.sight = q.met[0]; beats, log = p.beats, p.log; seen = [q.reads(q.sight).copy()]; i, got = 0, []
    for ticks, steps in beats:
        g = c = 0.
        for raw in log[i:i + steps]: s, a, b_, *_ = q.engine.step(raw); g, c = g + np.nan_to_num(a), c + np.nan_to_num(b_)
        i += steps; seen.append(q.reads(s).copy()); got.append((float(g[0]), float(c[0]), float(steps)))
    m = min(len(sights), len(seen)); off = max(float(np.abs(a - b).max()) for a, b in zip(sights[:m], seen[:m])); gains = max(max(abs(x[0] - y[0]), abs(x[1] - y[1]), abs(x[2] - y[2])) for x, y in zip(told, got)); print(f"lived once more: {len(beats)} moments in the log, {len(told)} shown; sights differ by {off:.2e}, what came by {gains:.2e}", flush=True)
    # 2. what is said to have been done: with the delay, what the world heard in every moment
    i, bad = 0, 0; made = np.stack([p._wired(np.repeat(h[None], C, 0).astype(np.float32))[0] for h, *_ in held]); wait = int(p.delay[0])
    for t, (ticks, steps) in enumerate(beats[:len(held)]): want = made[t - wait] if t >= wait else 0 * made[0]; bad += bool(np.abs(log[i][0] - want).max() > 1e-6); i += steps
    print(f"moments in which the world heard something else than what is said to have been done: {bad} of {len(held)} (delay {wait})", flush=True)
    p.close(); q.close()
    # 3. kept in the middle of what was lived ahead
    a = visit(99, True); b = visit(99, True, 35); k = [float(np.abs(x - y).max()) for x, y in zip(a[2], b[2])]; print("kept at moment 35 and taken up: the first moment that differs by more than a little:", next((t for t, x in enumerate(k) if x > 1e-3), None), "(the guide begins to listen anew, so from its next look on it may go another way); up to the end of what had been lived ahead:", max(k[:41])); a[0].close(); b[0].close()
