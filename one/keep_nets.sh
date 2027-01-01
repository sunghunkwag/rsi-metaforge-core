#!/bin/bash
# a copy of the newest net every so many seconds, for means over a longer time ; argv: SECONDS ; stop file one/ema/stop
S=/tmp/claude-0/s/727497978870/scratchpad
while [ ! -e $S/one/ema/stop ]; do cp $S/one/k3/net.pkl $S/one/ema/net_$(date +%H%M%S).pkl; ls -t $S/one/ema/net_*.pkl | tail -n +41 | xargs -r rm; sleep $1; done
