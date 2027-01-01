#!/bin/bash
# ends the learner of k3 right after it has saved, and begins it anew with other settings ; argv: settings for env (A=B ..)
S=/tmp/claude-0/s/727497978870/scratchpad; pkill -f "one/keep.sh"; sleep .2; K=$(pgrep -f "learn[78][0-9].py" | head -1); [ -n "$K" ] && m=$(stat -c %Y $S/one/k3/all.pkl) && for i in $(seq 1 80); do [ "$(stat -c %Y $S/one/k3/all.pkl)" != "$m" ] && break; sleep .5; done; sleep 1.5
for q in $(pgrep -f "learn[78][0-9].py"); do kill -9 $q 2>/dev/null; done; sleep .5; cd $S/one/here; (env LEARN=learn90 LED=$S/one/r76/near=300000 SHAKE=10 BODIES=2 "$@" setsid nohup nice -n -5 bash $S/one/keep.sh $S/one/k3 > /dev/null 2>&1 &)
