#!/bin/bash
# looks out of pools for the teachers named here, one after the other ; argv: OUTDIR DIR NAMES.. ; env NICE ; stop file OUTDIR/stop2
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/one/here; out=$1; from=$2; shift 2
for f in "$@"; do
  [ -e $out/stop2 ] && break; [ -e $out/near/$f.pkl.size ] && continue
  while [ -e $out/took/$f.pkl ]; do sleep 5; [ -e $out/near/$f.pkl.size ] && break; done; [ -e $out/near/$f.pkl.size ] && continue
  timeout 1500 /home/user/venv/bin/python -u -W ignore $S/one/looks68.py $S/ways/next55 $out $from/$f.pkl >> $out/run.txt 2>&1
done
echo end >> $out/run.txt
