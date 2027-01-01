#!/bin/bash
# ends the actors of k3 and begins one anew ; argv: PROGRAM(live74) [NICE]
S=/tmp/claude-0/s/727497978870/scratchpad; D=/home/user/rsi-metaforge-core/runs/liquid_mind
for q in $(pgrep -f "one/live7[0-9].py"); do kill -9 $q 2>/dev/null; done; sleep .5; rmdir $S/one/k3/took/* 2>/dev/null; cd $S/one/here
(NICE=${2:-5} OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIQUID_MIND_DATA=$D/data setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/$1.py $S/ways/next55 $S/one/k3 >> $S/one/k3/live1.log 2>&1 &)
