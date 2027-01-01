#!/bin/bash
# looks out of pools for every teacher that is ready and has none yet, in the order in which they are given or come ; argv: OUTDIR DIRS.. (judged, new) ; env ROUNDS=4 NICE ; stop file OUTDIR/stop
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/one/here; out=$1; shift; mkdir -p $out/took $out/near
while [ ! -e $out/stop ]; do
  did=0
  for d in "$@"; do for p in $(ls -tr $d/*.pkl 2>/dev/null); do
    f=$(basename $p); case $f in visit_*) continue;; esac; [ -e $out/stop ] && exit; [ -e $out/near/$f.size ] && continue; [ -e $out/took/$f ] && continue
    if [ "$(basename $d)" = new ]; then tail -n 1 ${p%.pkl}.log 2>/dev/null | grep -q "^end" || continue; fi
    [ -e $out/broke/$f ] && continue
    timeout 1500 /home/user/venv/bin/python -u -W ignore $S/one/looks68.py $S/ways/next55 $out $p >> $out/run.txt 2>&1; did=1; [ -e $out/near/$f.size ] || { mkdir -p $out/broke; touch $out/broke/$f; }
  done; done
  [ $did = 0 ] && sleep 10
done
