#!/bin/bash
# argv: OUTDIR NAMES.. ; the judged ways with spans of 16, 32 and 64 moments ; env VISITS SPANS WAYS
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/master/here; O=$1; shift; mkdir -p $O
for name in "$@"; do f=$(echo $name | tr '/' '_'); for sp in ${SPANS:-16 64 32}; do [ -e $O/stop ] && exit; [ -e $S/master/judged/$f.pkl ] || continue; mkdir $O/$f.$sp.taken 2>/dev/null || continue
  SPAN=$sp timeout ${LIMIT:-1500} /home/user/venv/bin/python -u -W ignore $S/master/mix67.py $S/ways/next55 $name $S/master/judged/$f.pkl $O/$f.$sp.pkl ${WAYS:-bothV} 2>&1 | grep -a "visit\|Error" | sed "s/^/span $sp /" >> $O/visits.txt; done; done
