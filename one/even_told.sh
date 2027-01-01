#!/bin/bash
# what the search in the arms has found so far
S=/tmp/claude-0/s/727497978870/scratchpad; for d in $S/one/even_mw/*/; do n=$(basename $d); grep -a -h "better word\|KEPT\|in the mirror\|nearly" $d/log 2>/dev/null | sed -E "s/^ +//; s/readings .* \| in the mirror/.. in the mirror/; s#^#$n: #" | cut -c1-330; done
