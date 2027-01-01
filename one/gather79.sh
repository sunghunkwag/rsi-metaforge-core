#!/bin/bash
# visits led by the one hand of now, put down for its lessons ; argv: OUTDIR HOWMANY TEACHERS.. ; env FROM VISITS NICE BLIND PROGRAM
S=/tmp/claude-0/s/727497978870/scratchpad; D=/home/user/rsi-metaforge-core/runs/liquid_mind; cd $S/one/here; O=$1; N=$2; shift 2; mkdir -p $O
for i in $(seq 1 $N); do (LIQUID_MIND_DATA=$D/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 FROM=${FROM:-1300} VISITS=${VISITS:-8} NICE=${NICE:-0} setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/gather79.py ${PROGRAM:-$S/ways/loops87} $S/one/k3/net.pkl $O "$@" >> $O.log 2>&1 &); sleep 1; done
