#!/bin/bash
# practises the bodies of a list one after the other, several lists side by side. argv: LIST MOMENTS DIR ; env as for ppo57.py
S=/tmp/claude-0/s/727497978870/scratchpad; mkdir -p $3; cd $S/master/here; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
while read n; do f=$(echo $n | tr '/' '_'); [ -f $3/stop ] && break; mkdir $3/$f.taken 2>/dev/null || continue
  timeout ${LIMIT:-1500} /home/user/venv/bin/python -u -W ignore $S/master/${PROG:-ppo57.py} ${PROGRAM:-$S/ways/next55} $n $3/$f.pkl $2 > $3/$f.log 2>&1
  timeout 300 /home/user/venv/bin/python -u -W ignore $S/master/visit57.py ${PROGRAM:-$S/ways/next55} $n $3/$f.pkl $3/visit_$f.pkl 2>&1 | grep -a "visit" >> $3/visits.txt
done < $1
