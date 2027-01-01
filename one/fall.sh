#!/bin/bash
# lets the steps of the learner become smaller ; argv: SECONDS_A_STAGE STEPS.. ; each is written where the learner reads it
S=/tmp/claude-0/s/727497978870/scratchpad; T=$1; shift
for k in "$@"; do echo $k > $S/one/k3/keen; echo "$(date +%H:%M:%S) steps of $k from lesson $(tail -n 1 $S/one/k3/learn.log | cut -d' ' -f1)" >> $S/one/k3/fall.txt; sleep $T; done
echo "$(date +%H:%M:%S) through" >> $S/one/k3/fall.txt
