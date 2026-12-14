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

## Results

[Run 49326544373](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49326544373)
used frozen commit `06ad4869f56b072917d6f8c95f1970f56655f0f3`. All
six ZIP digests matched the [manifest](raw/run.json). Both checkers
accepted 14,228 proof occurrences in the fourteen raw screens and
the reference screen. The [complete reading](screens.json) reports
the paired differences from B0. Below, gains and losses refer to
each candidate's immediate parent on the same 252 cases.

| Builder | Parent | Change | Proved | Gained / lost |
| --- | --- | --- | ---: | ---: |
| 73ad3601 | 878f5bb1 | Size ordering | 170 | 4 / 3 |
| 195a7c06 | 878f5bb1 | All passes | 172 | 3 / 0 |
| 92909431 | 878f5bb1 | Higher bit limit | 169 | 0 / 0 |
| 7e478549 | 878f5bb1 | First-order features | 169 | 2 / 2 |
| 82ada058 | a39bffbd | Higher cost floor | 164 | 5 / 6 |
| 90fa7317 | a39bffbd | Fixed regularization | 151 | 2 / 16 |
| 1812cbb1 | a39bffbd | More observers | 165 | 0 / 0 |
| 73c71094 | a39bffbd | Lower exploration | 167 | 5 / 3 |
| 1252b07f | 3c66f8f4 | Decay | 170 | 0 / 0 |
| a6490288 | 3c66f8f4 | Fixed regularization | 168 | 1 / 3 |
| 4762c127 | 3c66f8f4 | Retry failures | 170 | 0 / 0 |
| 0c9a76c2 | 3c66f8f4 | Higher cost floor | 171 | 2 / 1 |
| e40eb226 | b5834eec | Shared effects (LM) | 171 | 0 / 0 |
| eaaa1060 | b5834eec | Support-based penalty (LM) | 171 | 1 / 1 |

| Group | Beat parent by at least nine | Best | Screening CPU seconds |
| --- | ---: | ---: | ---: |
| All proposals | 0 / 14 | 172 | 16,415.63 |
| Internal edits | 0 / 12 | 172 | 13,998.07 |
| Exclusively internal builder ancestry | 0 / 8 | 171 | 9,243.45 |

This is the second consecutive miss. No new development comparison
is due. Across four batches, one of 56 edits cleared both screening
margins, including one of 48 internal edits and one of 40 with
exclusively internal builder ancestry. That candidate subsequently
failed the comparison with the single-generation control.

## What accumulated

The [retention report](retention.json) follows parent hashes across
all four completed waves. The highest-scoring lineage follows B0
(160), `6471d40f` (167), `878f5bb1` (169) and `195a7c06` (172).
The last edit descends from the second wave, skipping the third.
The parent was a language-model edit. None of these three steps gained
nine. These are retrospective scores on a repeatedly used panel.

The last edit trained its second model on 2,798 events compared
with 1,587 for its parent. It kept all 169 parent solves. Of the
three gains, one recovered a case previously solved on this lineage
and two were new to the lineage. Other lineages had already solved
both. Across all earlier candidates and B0, 179 distinct cases had
been solved. Two more came from `73c71094`, including one also solved
by `82ada058`. This raises combined coverage to 181. No single model
solved that many.

The two language-model changes also illustrate why totals alone
can mislead. The shared-effects change preserved both fitted states
and the parent's solve set. The support-based penalty changed the
weights and exchanged one solve for another. On a separate branch,
retrying failures used 244 extra attempts and 4,863,425 additional
training units with no change in test solves.

Recompute the counts from the repository root. The reader compares
raw cases with recorded screens and measures novelty against all
prior waves before counting a new wave. It supplies no features,
labels or additional training events to the improver.

```sh
python -m rsi6.improver.retention --through 4
```
