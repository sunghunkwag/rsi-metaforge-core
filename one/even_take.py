"""What the search in the arms has found goes into even.pkl. argv: none ; prints what was taken"""
import glob, os, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/one/"; E = pickle.load(open(S + "even.pkl", "rb")); new = []
for p in sorted(glob.glob(S + "even_mw/*/even.pkl")):
    for f, c in pickle.load(open(p, "rb")).items():
        if f not in E or len(E[f]) != len(c): E[f] = c; new.append((f, len(c)))
pickle.dump(E, open(S + "even.pkl.new", "wb"), 5); os.replace(S + "even.pkl.new", S + "even.pkl"); print("new", new); print({f: len(c) for f, c in E.items()})
