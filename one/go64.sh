#!/bin/bash
# argv: DIR ACTORS ; starts the learner and so many that live ; env as in learn64.py and live64.py
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/one/here; rm -f $1/stop; rm -rf $1/took
(setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/learn64.py $S/ways/next55 $1 >> $1/learn.log 2>&1 &)
for i in $(seq 1 $2); do (setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/live64.py $S/ways/next55 $1 >> $1/live$i.log 2>&1 &); done
