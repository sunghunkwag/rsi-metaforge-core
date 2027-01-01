#!/bin/bash
# what would the one hand come to if it had only this body to learn? argv: OUTDIR BODY(file without .pkl) ALL.pkl WIDE SECONDS_A_STAGE STEPS.. ; env NICE
S=/tmp/claude-0/s/727497978870/scratchpad; cd $S/one/here; o=$1; f=$2; all=$3; w=$4; T=$5; shift 5; rm -rf $o; mkdir -p $o; ln -s $S/one/k3/store $o/store; p=$S/master/new/$f.pkl; [ -e $p ] || p=$S/master/judged/$f.pkl; echo $p > $o/bodies.txt; echo 0 > $o/help; echo $1 > $o/keen
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /home/user/venv/bin/python -c "
import torch,sys; k=torch.load('$all',weights_only=False); k['opt']={}; f='$f.pkl'; k['sizes']={f:k['sizes'][f]}; k['heads']={f:k['heads'][f]}; torch.save(k,'$o/all.pkl')"
export NEAR=$S/one/g67/near:$S/one/p68/near:$S/one/p72/near LED=$S/one/r76/near=300000:$S/one/r77/near=400000:$S/one/r78/near=500000:$S/one/r79/near=600000 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 BATCH=48 MANY=24 CROSS=.5 BODIES=1 FAIR=0 WIDE=$w
/home/user/venv/bin/python -u -W ignore $S/one/learn93.py $S/ways/next55 $o > $o/learn.log 2>&1 &
P=$!; for k in "$@"; do echo $k > $o/keen; sleep $T; done; touch $o/stop; wait $P; echo done >> $o/learn.log
