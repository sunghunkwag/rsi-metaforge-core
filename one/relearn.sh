#!/bin/bash
# argv: DIR ; begins the learner of this folder anew from what it has saved, with other numbers in the environment
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/one/here
for p in $(pgrep -f "one/learn64.py .* $1\$"); do kill -9 $p; done; sleep 1
(setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/learn64.py $S/ways/next55 $1 >> $1/learn.log 2>&1 &)
