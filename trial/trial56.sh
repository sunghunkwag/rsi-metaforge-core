#!/bin/bash
# the trial of the one practised hand, with the mind in the loop: lists of worlds, every world lived twice. argv: PROGRAM NAME STRETCHES LISTS.. ; env NET
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 LRU_CACHE_CAPACITY=1
P=$1; N=$2; T=$3; shift 3; mkdir -p $S/probe/cB; cd $S/probe/cB
for k in "$@"; do
  [ -e $S/plans/trial/run/$N.stop ] && exit; [ -e $S/plans/trial/run/${N}_$k.done ] && continue
  LEAVE=${LEAVE:-3000} NICE=0 /home/user/venv/bin/python -u -W ignore $S/plans/trial/both56.py $P $S/pays/${SLIM:-slim4344}.pkl $S/plans/trial/run/${N}_$k.pkl ${SEED:-1} $T $S/plans/trial/$k.txt $NET ${WORKERS:-4} > $S/plans/trial/run/${N}_$k.log 2>&1; echo "code $?" >> $S/plans/trial/run/${N}_$k.log
  tail -n 2 $S/plans/trial/run/${N}_$k.log | grep -q "code 0" && touch $S/plans/trial/run/${N}_$k.done
done
