#!/bin/bash
# argv: LIST MOMENTS DIR ; practises with ppo64 and then lives the visits of today's way ; env LIMIT SPELL ASK PROGRAM
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/master/here; P=${PROGRAM:-$S/ways/next55}
while read -r name rest; do
  [ -e $3/stop ] && exit; f=$(echo $name | tr '/' '_'); mkdir $3/$f.taken 2>/dev/null || continue
  timeout ${LIMIT:-5000} /home/user/venv/bin/python -u -W ignore $S/master/ppo64.py $P $name $3/$f.pkl $2 > $3/$f.log 2>&1
  VISITS=${VISITS:-4} timeout 1500 /home/user/venv/bin/python -u -W ignore $S/master/visit57.py $P $name $3/$f.pkl $3/$f.visits.pkl 2>&1 | grep -a "practised hand" >> $3/visits.txt
done < $1
