#!/bin/bash
# looks out of pools for every teacher that is ready and has none yet: always the first one that waits, folder by folder ; argv: OUTDIR DIRS.. (new, judged) ; env ROUNDS=4 NICE SKIP=pattern ; stop file OUTDIR/stop
S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/one/here; out=$1; shift; mkdir -p $out/took $out/near $out/broke
while [ ! -e $out/stop ]; do
  next=""
  for d in "$@"; do for p in $(ls -tr $d/*.pkl 2>/dev/null); do
    f=$(basename $p); case $f in visit_*) continue;; esac; echo $f | grep -q "${SKIP:-nothing}" && continue
    [ -e $out/near/$f.size ] && continue; [ -e $out/took/$f ] && continue; [ -e $out/broke/$f ] && continue
    if [ "$(basename $d)" = new ]; then tail -n 1 ${p%.pkl}.log 2>/dev/null | grep -q "^end" || continue; fi
    next=$p; break 2
  done; done
  [ -z "$next" ] && { sleep 5; continue; }
  f=$(basename $next); timeout 1500 /home/user/venv/bin/python -u -W ignore $S/one/looks68.py $S/ways/next55 $out $next >> $out/run.txt 2>&1; [ -e $out/near/$f.size ] || touch $out/broke/$f
done
