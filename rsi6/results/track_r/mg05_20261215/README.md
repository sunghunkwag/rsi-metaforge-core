# Track R meta-generation 5

The [fourth batch](../mg04_20261215/README.md) ended with a second
consecutive miss. The [plan](../../../runs/track-r-mg5.json) tests
14 changes on the registered 252 development cases in six jobs. No
candidate qualified for a new 504-case comparison or sealed evaluation.

## Proposal inputs and provenance

I0 used the [archive](../archive.jsonl) through
`79bab3d38da21521f592f259f1144932e7dbeb33c04974ca1b310eb6789fae5f`.
At planning time the archive and main ledger on the remote default
branch at `e01ffec` were exact prefixes of the two files on this
research branch. The [parallel audit](https://github.com/sunghunkwag/rsi-metaforge-core/tree/e01ffec967ff6314f061ea674ba1df80beacec5f/rsi6/results/track_r/run02_20261215)
added no competing generation. This plan continues the existing PR
line. It changes neither the default branch nor the qualification rules.

The incumbent, `195a7c06`, trains on all available passes. It
descends from a language-model proposal. As in the previous wave,
the edit model had a single eligible training group, and selected
zero observers. The [replay](ranking.json) found a cost of four bits
for each of 16 offers per parent. The nine ranked slots were ties.
Masking edit features in a separate preview left parent selection
unchanged and produced just one overlapping hash. The random sampling
paths diverge, so no performance comparison follows from this overlap.

All twelve [internal proposals](internal.json) have exclusively
internal builder ancestry. They share an archive and an incumbent
with the language-model proposals. Each internal parent is a child
of `3c66f8f4`. Two of them retained exactly the same 170 solves as
that parent despite different changes to training. This limits the
diversity of the test. The original parent draw is retained.

| Parent | Score | Required | Internal changes |
| --- | ---: | ---: | --- |
| 1252b07f, decay | 170 | 179 | Fix regularization, raise observer gain threshold, change decay, group depth values |
| 4762c127, retries | 170 | 179 | Change selection penalty, weight by proof bits, group hypothesis counts, increase bit limit |
| a6490288, fixed regularization | 168 | 177 | Change selection penalty, increase search step, widen regularization grid, lower bit limit |

The decay change can be inert with one pass of history. Its result
will count regardless. The [retention audit](../../../improver/retention.py)
is for reporting only. Neither proposal stream receives case labels
or the list of previously unsolved theorems.

## Structural proposals

Two independent proposers used I0's brief, the screened archive and
the same 172-solve incumbent. Each needs at least 181 solves to
clear both screening margins.

* [Per-observer mixtures](../../../improver/versions/B/085dde601060cc34.py)
  fits a mixture across regularization strengths for each observer.
  It uses up to four rounds of optimization on held-out training
  predictions, penalizes departures from the best shared choice,
  and combines tables before search.
* [Relative frequency](../../../improver/versions/B/b48d5e8250e165d3.py)
  evaluates up to eight feature combinations. It groups alternatives
  into five frequency bins and adds a learned correction only if the
  held-out gain clears the existing threshold. This can add work at
  search time when enabled.

All 14 candidates passed the source audit and processed a synthetic
seven-event edit history in the sandbox. On a separate synthetic
example, both new models preserved costs under a permutation of the
alternatives. The mixture reproduced a single-penalty fit when given
a grid of size one. The frequency correction activated on repeated
alternatives. These checks do not contribute evidence for a gain.
Language-model generation cost is unmeasured.

Reproduce the proposal diagnostic from the repository root. Preview
CPU times depend on the machine.

```sh
python -m rsi6.improver.proposal_audit rsi6/results/track_r/mg05_20261215/internal.json
```

## Checked results

[Run 49415081935](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49415081935)
at `04e8d86` finished all six jobs. The six ZIP hashes match
[GitHub's digests](raw/run.json). The 14 raw files match those
archives byte for byte. Both checkers accepted all 16,387 candidate
proof occurrences and the 545 baseline occurrences. Replaying the
[screen audit](screens.json) and [retention audit](retention.json)
gave the same results. Ledger entry 9925 records the subsequent
sandbox repair and the limits of the retrospective check.

No candidate cleared both strict margins. Internal edits used
15,775.40 CPU seconds and all candidates together used 18,647.91.
All twelve internal edits have exclusively internal builder ancestry.
The comparison below uses each candidate's own parent. The last
column counts solves absent from B0 and every earlier batch.

| Builder | Origin | Parent | Parent count | Gained | Lost | Proved | New |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 085dde60 | lm | 195a7c06 | 172 | 0 | 3 | 169 | 0 |
| 95c2814d | internal | 4762c127 | 170 | 2 | 0 | 172 | 0 |
| 9b0acf27 | internal | 1252b07f | 170 | 1 | 3 | 168 | 0 |
| 745ce08b | internal | 4762c127 | 170 | 0 | 0 | 170 | 0 |
| ad7d2b87 | internal | 1252b07f | 170 | 0 | 0 | 170 | 0 |
| b48d5e82 | lm | 195a7c06 | 172 | 0 | 0 | 172 | 0 |
| c389721d | internal | a6490288 | 168 | 1 | 3 | 166 | 0 |
| feb6ee38 | internal | 1252b07f | 170 | 0 | 0 | 170 | 0 |
| 476b0212 | internal | a6490288 | 168 | 5 | 1 | 172 | 1 |
| a24a75de | internal | 1252b07f | 170 | 2 | 0 | 172 | 1 |
| 64ba8743 | internal | 4762c127 | 170 | 1 | 5 | 166 | 0 |
| ee19f273 | internal | a6490288 | 168 | 4 | 0 | 172 | 1 |
| 33032bcb | internal | 4762c127 | 170 | 2 | 3 | 169 | 0 |
| 8d0c821f | internal | a6490288 | 168 | 0 | 0 | 168 | 0 |

Five candidates matched 172. The largest net gain was four.
Three candidates solved the same previously unseen case. The union
grew from 181 to 182 of 252, a diagnostic across different models.
No one model reached that count. Neither the diagnostic nor theorem
identities enter the improver's training data.

After five batches, one of 70 proposals cleared both margins. It was
one of 60 internal edits and one of 52 with exclusively internal
builder ancestry. It failed the 504-case comparison in batch 3.
The current miss streak is three. No sealed panel was opened.
