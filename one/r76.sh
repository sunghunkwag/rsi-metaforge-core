#!/bin/bash
# waits until the first visits are merged, then lets the learner go on with them
S=/tmp/claude-0/s/727497978870/scratchpad
while [ "$(wc -l < $S/one/r76/log.txt 2>/dev/null || echo 0)" -lt 3 ]; do sleep 3; done; sleep 12
bash $S/one/again76.sh BATCH=48 MANY=24
