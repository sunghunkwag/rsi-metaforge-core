#!/bin/bash
# waits until a gatherer that runs already has ended, then goes on with the others, six visits each ; argv: PID TEACHERS..
S=/tmp/claude-0/s/727497978870/scratchpad; P=$1; shift; while kill -0 $P 2>/dev/null; do sleep 3; done; VISITS=6 bash $S/one/gather.sh $S/one/g67 "$@"
