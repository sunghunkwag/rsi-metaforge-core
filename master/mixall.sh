#!/bin/bash
# argv: HANDSDIR OUTDIR NAMES.. ; env VISITS WAYS PROGRAM
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/master/here; H=$1; O=$2; shift 2; mkdir -p $O
for name in "$@"; do f=$(echo $name | tr '/' '_'); [ -e $O/stop ] && exit; mkdir $O/$f.taken 2>/dev/null || continue
  timeout ${LIMIT:-1500} /home/user/venv/bin/python -u -W ignore $S/master/mix64.py ${PROGRAM:-$S/ways/next55} $name $H/$f.pkl $O/$f.pkl ${WAYS:-quick own four both} 2>&1 | grep -a "visit\|Error" >> $O/visits.txt; done
