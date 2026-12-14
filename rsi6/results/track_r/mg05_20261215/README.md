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
