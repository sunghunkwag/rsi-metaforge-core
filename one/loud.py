import sys, pickle, numpy as np
d = pickle.load(open(sys.argv[1], "rb")); print({k: (type(v).__name__, len(v) if hasattr(v, "__len__") else v) for k, v in d.items()})
s = d["signs"]; print(type(s), list(s)[:3] if isinstance(s, dict) else s[:1])
