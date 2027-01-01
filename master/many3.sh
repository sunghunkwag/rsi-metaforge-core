#!/bin/bash
# argv: LIST DIR ; every body of the list practises until it has lived MOST (million) moments or SPELL seconds are over (ppo68: with its judge; begins with the best hand of its kin); several of these side by side ; env SPELL=420 MOST=1 ASK NICE ROOM
export KIN=/tmp/claude-0/s/727497978870/scratchpad/master/judged:/tmp/claude-0/s/727497978870/scratchpad/master/new; S=/tmp/claude-0/s/727497978870/scratchpad; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; cd $S/master/here; mkdir -p $2
while read -r name rest; do
  [ -e $2/stop ] && exit; f=$(echo $name | tr '/' '_'); [ -e $2/$f.pkl ] && continue; mkdir $2/$f.taken 2>/dev/null || continue
  while [ $(free -m | awk 'NR==2{print $7}') -lt ${ROOM:-2500} ]; do sleep 20; done
  MANY=${MANY:-16} ASKLAWS=4 SPELL=${SPELL:-420} ASK=${ASK:-0.5,1000} timeout $((${SPELL:-420}*3+900)) /home/user/venv/bin/python -u -W ignore $S/master/ppo68.py $S/ways/next55 $name $2/$f.pkl ${MOST:-1} > $2/$f.log 2>&1
  grep -a "a moment brings" $2/$f.log | sed -n '1p;$p' | tr '\n' '#' | sed "s/#/ ## /g" >> $2/told.txt; echo >> $2/told.txt
done < $1
