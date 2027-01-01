#!/bin/bash
# the looks of new visits go to where the learner reads them, all at the same moment ; argv: POOLDIR=OFFSET
S=/tmp/claude-0/s/727497978870/scratchpad; A=$S/one/g67/looks; B=$S/one/g67/looks_new; rm -rf $B; cp -al $A $B || exit 1; rm -f $B/*.tmp; N=$(ls ${1%%=*}/looks/*.pkl | wc -l)
timeout 300 /home/user/venv/bin/python -u -W ignore $S/one/merge72.py $B $1 > $S/one/merge.log 2>&1 & P=$!
for i in $(seq 1 280); do [ "$(grep -c ' + ' $S/one/merge.log 2>/dev/null)" -ge "$N" ] && break; sleep 1; done; kill $P 2>/dev/null; sleep .3
for f in $B/*.pkl; do g=$A/$(basename $f); [ "$f" -ef "$g" ] || mv $f $g; done; rm -rf $B; grep -c ' + ' $S/one/merge.log
