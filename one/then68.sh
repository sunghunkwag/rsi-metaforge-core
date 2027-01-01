#!/bin/bash
S=/tmp/claude-0/s/727497978870/scratchpad; while pgrep -f "one/pool68.sh" > /dev/null; do sleep 2; done; rm -f $S/one/p68/stop
for i in 1 2; do (ROUNDS=3 SKIP="Racecar\|Doggo\|Mjlab\|SafetyCar\|FadingEasy" setsid nohup bash $S/one/pool68b.sh $S/one/p68 $S/master/new $S/master/judged > /dev/null 2>&1 &); sleep 3; done
(setsid nohup /home/user/venv/bin/python -I $S/one/merge68.py $S/one/p68 $S/one/g67/looks >> $S/one/merge68.log 2>&1 &)
