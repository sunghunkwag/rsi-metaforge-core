# Track R meta-generation 4

The [previous batch](../mg03_20261214/README.md) had one consecutive
miss. The first full development comparison tied the one-generation
control and failed qualification. The [new plan](../../../runs/track-r-mg4.json)
uses only the 252-case screening procedure. It contains six jobs and
no confirmation. No 504-case comparison result entered the archive.

## What the improver could distinguish

I0 used the [verified archive](../archive.jsonl) at head
`3af50c58a2184ff9d8d4ec220d76f73b3337be2cd67c572d87bec3741a83a60b`.
The highest screened score was 171 for the language-model proposal
`b5834eec`. This builder trained the edit model from the one eligible
winning group. It selected zero observers. With one group there is
no training and validation split with data on both sides.

The [replay](ranking.json) recorded every cost returned to I0 before
selection. All 16 offers for each of the three parents cost 4 bits.
Thus all nine rank-selected slots were resolved by draw order. Three
more slots used exploration. The [actual proposal hashes](internal.json)
match the audited replay with the same seed. Masking edit features
in a separate preview removed the ranker. The same parents were
sampled and one of the twelve novel hashes overlapped. The random
draws change when the sampling path changes. The second preview
was never screened and says nothing about relative performance.

Reproduce the [cost trace](../../../improver/proposal_audit.py) from
the repository root. Preview CPU times will vary. The replay checks
the frozen archive, incumbent, parents and novel hashes. Its extra
recording is disabled during actual proposal generation.

```sh
python -m rsi6.improver.proposal_audit rsi6/results/track_r/mg04_20261215/internal.json
```

## Candidates

| Parent | Score | Minimum to clear both margins | Four internal changes |
| --- | ---: | ---: | --- |
| 878f5bb1, selective replay | 169 | 178 | Order by size, train on all passes, increase the bit limit, restrict feature order |
| a39bffbd, empty observer start | 165 | 174 | Raise cost floor, fix regularization, allow more observers, lower exploration |
| 3c66f8f4, stronger selection penalty | 170 | 179 | Discount older passes, fix regularization, retry failures, raise cost floor |

The first four edits inherit a language-model builder. Eight follow
internal builder ancestry back to B0. The incumbent that fitted the
edit model and the archive also reflect language-model proposals.
These provenance counts cannot isolate outside influence. Decay
has no effect when training uses only the latest pass. All proposals
remain in the evaluation, including potentially inert ones.

Two independent proposers used I0's brief, the same incumbent and
the screened archive. Each change must reach 180 of 252 to clear
both margins. B0 and the 42 earlier proposals solved 179 distinct
cases in total. Even retaining all of those would require a new
solve. No individual theorem labels or proofs went to the proposers.

* [Shared effects](../../../improver/versions/B/e40eb22640adbd31.py)
  tests an additional fit with shared main effects for candidate
  features embedded in interaction tables. If the held-out gain
  clears the existing threshold, it folds those effects back into
  the tables without adding features at search time.
* [Support-based regularization](../../../improver/versions/B/eaaa1060581a62f9.py)
  counts distinct training theorems on which each feature value
  distinguishes competing choices. Cells with little support receive
  up to four times the original penalty. The builder retains the
  adjustment only if held-out likelihood improves.

All fourteen sources passed the audit. The builders also processed
a synthetic seven-event edit history in the sandbox. Each separated
costs in that fixture. Synthetic checks supply no evidence of learning
from real edits. Language-model generation cost is unmeasured.
