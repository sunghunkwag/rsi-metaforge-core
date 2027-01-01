#!/bin/bash
# every N seconds the newest net on the looks laid aside ; argv: SECONDS PREFIX HOWOFTEN
S=/tmp/claude-0/s/727497978870/scratchpad
for i in $(seq 1 $3); do sleep $1; nice -n 10 bash $S/one/held_read.sh $2_$i >> $S/one/held/course.txt 2>&1; rm -f $S/one/held/$2_$i.txt; [ $i -gt 2 ] && rm -f $S/craft/$2_$((i - 2)).pkl; done
