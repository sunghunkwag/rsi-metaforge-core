#!/bin/bash
# keeps the learner of the one hand going: if it breaks it is begun anew from what it saved last. argv: DIR ; env LEARN (program)
S=/tmp/claude-0/s/727497978870/scratchpad; cd $S/one/here; export NEAR=$S/one/g67/near:$S/one/p68/near:$S/one/p72/near OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for i in 1 2 3 4 5 6 7 8; do
  [ -e $1/stop ] && exit
  /home/user/venv/bin/python -u -W ignore $S/one/${LEARN:-learn70}.py $S/ways/next55 $1 >> $1/learn.log 2>&1 && exit
  echo "the learner broke, begun anew ($i)" >> $1/learn.log; sleep 5
done
