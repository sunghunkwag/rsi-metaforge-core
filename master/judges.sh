#!/bin/bash
# argv: OUTDIR HANDS.. ; a judge for every practised hand, several of these side by side
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/master/here; O=$1; shift; mkdir -p $O
for f in "$@"; do b=$(basename $f); [ -e $O/stop ] && exit; [ -e $O/$b ] && continue; mkdir $O/$b.taken 2>/dev/null || continue
  ROUNDS=${ROUNDS:-6} timeout 900 /home/user/venv/bin/python -u -W ignore $S/master/judge66.py $S/ways/next55 $f $O/$b 2>&1 | grep -a "foretells\|Error" >> $O/log.txt; done
