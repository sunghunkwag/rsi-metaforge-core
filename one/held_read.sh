#!/bin/bash
# how far off the net of now is with looks laid aside ; argv: NAME(of the copy that is kept) [BODIES]
S=/tmp/claude-0/s/727497978870/scratchpad; cp $S/one/k3/net.pkl $S/craft/$1.pkl; cd $S/one/here; OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 300 /home/user/venv/bin/python -u -W ignore $S/one/heart74.py $S/ways/next55 $S/one/k3 $S/craft/$1.pkl ${2:-Walker2d-v3,Hopper-v3,HalfCheetah-v5,ReacherEasy-v1,ReacherHard-v1,WalkerRun-v1,WalkerStand-v1,MetaWorld/LeverPull-v3,Pusher-v2,Reacher-v2} $S/one/held/looks > $S/one/held/$1.txt 2>&1
/home/user/venv/bin/python - $S/one/held/$1.txt $(/home/user/venv/bin/python -c "import pickle; print(pickle.load(open('$S/craft/$1.pkl','rb'))['lessons'])") <<'PY'
import sys, re, numpy as np
r = {l.split()[0].split("/")[-1]: float(l.rsplit("|", 1)[1]) for l in open(sys.argv[1]) if "|" in l}; print(sys.argv[2], "lessons |", " ".join(f"{k[:14]} {v:.3f}" for k, v in r.items()), f"| mean {np.mean(list(r.values())):.4f}")
PY
