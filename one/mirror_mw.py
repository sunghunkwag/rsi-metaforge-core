"""The arms of MetaWorld with left and right exchanged: does the practised hand bring as much? argv: PROGRAM TEACHER.pkl.. """
import os, sys, pickle, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, even76 as v
os.nice(-1); torch.set_num_threads(1)
for path in sys.argv[2:]:
    te, t0 = v.Teacher(path), time.time(); D, J = len(te.know["mean"]) - 2, len(te.q["loud"]); G = np.ones(D); Z = np.ones(J); Z[0] = -1; G[[q for q in (0, 4, 11, 18, 22, 29, 36) if q < D]] = -1; c = (np.arange(D), G, np.arange(J), Z); long = 192
    own = v.pool(te, None, 76, long)[0].mean(); plainly = te.wrong; blind = v.pool(te, None, 76, long, True)[0].mean(); got = v.pool(te, c, 76, long)[0].mean(); odd = te.wrong / plainly; far = v.pool(te, None, 77, 64, other=(c,))[1]; two = [(v.pool(te, None, 76 + q, long, ways=[None, c])[0].mean() - blind) / (own - blind) for q in (0, 2)]
    print(f"{te.name}: teacher {own:.3f} a tick, chance {blind:.3f} | in the mirror {(got - blind) / (own - blind):.2f} of it, its judge {odd:.2f} times as surprised, {far:.3f} from its word | the better of both {two[0]:.2f} {two[1]:.2f} | {time.time() - t0:.0f} s", flush=True)
