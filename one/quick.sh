#!/bin/bash
# today's way alone in visits that the one hand has led (gather77.py), to be set beside it ; argv: OUTDIR HOWMANY NAMES.. ; env FROM VISITS NICE
S=/tmp/claude-0/s/727497978870/scratchpad; D=/home/user/rsi-metaforge-core/runs/liquid_mind; cd $S/craft/here; O=$1; N=$2; shift 2; mkdir -p $O
for i in $(seq 1 $N); do (LIQUID_MIND_DATA=$D/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 FROM=${FROM:-1300} VISITS=${VISITS:-8} WAYS=quick NICE=${NICE:-0} setsid nohup /home/user/venv/bin/python -u -W ignore $S/craft/visit85.py $S/ways/loops87 $S/one/k3/net.pkl $O "$@" >> $O.log 2>&1 &); sleep 1; done
