#!/bin/bash
# argv: DIR ACTORS ; DIR/bodies.txt must be there
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/one/here; rm -f $1/stop; rm -rf $1/took
for i in $(seq 1 $2); do (setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/live67.py $S/ways/next55 $1 >> $1/live$i.log 2>&1 &); sleep .5; done
(setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/learn67.py $S/ways/next55 $1 >> $1/learn.log 2>&1 &)
