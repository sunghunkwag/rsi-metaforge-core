#!/bin/bash
# when the older queues have ended, the practice goes on with hands of kin to begin with
S=/tmp/claude-0/s/727497978870/scratchpad; while pgrep -f "master/many2.sh" > /dev/null; do sleep 2; done; rm -f $S/master/new/stop
for i in 1 2; do (setsid nohup bash $S/master/many3.sh $S/master/lots.txt $S/master/new > /dev/null 2>&1 &); sleep 2; done
