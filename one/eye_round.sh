#!/bin/bash
# eye_round.sh PROGRAM(both..) FOLDER NAME UPDATES VARIANT [--tongue] : the eye alone learns; then what it says in common through other wires in worlds never seen, and what a visit teaches with it, and what one body could hand on to another
echo 955 > /proc/self/oom_score_adj; S=/tmp/claude-0/s/727497978870/scratchpad; C=$S/straight/check; PY=/home/user/venv/bin/python; D=$S/$2; mkdir -p $D; cd $S/ways/hands
NICE=${NICE:-5} $PY -u -W ignore $S/visit/eye_only.py $S/ways/$1 $C/ck11_small.pkl $S/run/way_hands_57_p.pkl $D/eye_$3.pkl $4 $5 $6 > $D/eye_$3.txt 2>&1
$PY -W ignore $S/one/graft.py $S/run/way_hands_57_p.pkl $D/eye_$3.pkl $D/graft_$3.pkl > $D/graft_$3.txt 2>&1
$PY -W ignore $S/one/common.py $S/ways/hands $D/graft_$3.pkl $C/a3.pkl $D/common_$3.pkl > $D/common_$3.txt 2>&1
$PY -W ignore $S/one/count.py $D/common_$3.pkl > $D/count_$3.txt 2>&1
NICE=6 $PY -u -W ignore $S/one/across.py $S/ways/hands $C/ck11_small.pkl 60 $3=$D/eye_$3.pkl > $D/across_$3.txt 2>&1
rm -f $D/common_$3.pkl; echo done >> $D/across_$3.txt
