#!/bin/bash
# argv: OUTDIR TEACHERS.. ; visits with looks for every teacher, several of these side by side ; env VISITS FROM NET
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/one/here; O=$1; shift; mkdir -p $O
for f in "$@"; do [ -e $O/stop ] && exit; n=0; while [ ! -e $f ] && [ $n -lt 200 ]; do sleep 15; n=$((n+1)); done
  timeout ${LIMIT:-1500} /home/user/venv/bin/python -u -W ignore $S/one/gather67.py $S/ways/next55 $O $f 2>&1 | grep -a "whole looks\|broke\|Error" >> $O/log.txt; done
