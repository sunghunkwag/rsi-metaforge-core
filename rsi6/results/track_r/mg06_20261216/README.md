# Track R meta-generation 6

[Batch 5](../mg05_20261215/README.md) left three consecutive
screening misses. This [plan](../../../runs/track-r-mg6.json)
screens 15 proposals in six jobs. Every version starts from M6 with
two training passes and the same allowance of 20,000 units per
theorem. The final model attempts the same 252 development cases.
A candidate must gain at least nine over both its own parent and
B0 to reach the full development comparison. This plan has no
confirmation job. The sealed panels stay closed.

## What the improver learned

I0 ran with seed 6 on the first 159 [archive records](../archive.jsonl)
through `77e7ee4d498132e187db1cc550bf2b2942f16c317e2750c5827536c015df8425`.
The [internal batch](internal.json) and its [replay](ranking.json)
agree on the three parents and all twelve new versions. The incumbent
`195a7c06` had one qualifying edit group to learn from. Its fitted
model chose no observers. All 48 offers cost four bits each. Nine
slots used the ranking but it could separate none of the offers.
Masking edit features preserved the parents and yielded one common
candidate. The random paths diverge, which prevents attributing
a difference in the proposals to useful learned preferences.

| Parent | Proved | Required | Four internal changes, tested separately |
| --- | ---: | ---: | --- |
| 476b0212 | 172 | 181 | Lower or raise the exploration mixture, allow more observers, change decay |
| 745ce08b | 170 | 179 | Cap the number of observers, reduce units per attempt, expand the regularization grid, change the selection penalty |
| eaaa1060 | 171 | 180 | Raise the gain threshold, order by size, raise units per attempt, use a longer training history |

The first eight edits have exclusively internal builder ancestry.
The last four have a language-model ancestor. Changing decay in
`7c1853c6` may be inert with one retained pass. It stays in the
denominator. Per-attempt allocations do not change total allowances.

## External proposals

The [proposal record](proposers.json) includes the brief, reconstructed
launch instructions, parents, overlap guidance and dispositions of
interrupted attempts. Its hash is in ledger entry 9926. The three
admitted versions retain their parents' genomes and public signatures.

| Builder | Parent | Required | Change |
| --- | --- | ---: | --- |
| d6be1562 | 195a7c06 | 181 | Tie rare levels on shortlisted new observers if the validation fit improves |
| 1ac58520 | 195a7c06 | 181 | Penalize rivals ranked above the accepted choice using predictions from held-out folds |
| 267e4a26 | a24a75de | 181 | Penalize weight differences for mutually similar levels learned within each training fold |

The first method estimates exposure using unlabeled alternatives
from both training folds. Ties apply to newly added observers in
that fit. Its description was reconstructed from the source after
interruption. The second reuses predictions and adds a pairwise loss
in the final fit. The third can incur extra fits. The external
generation cost is unmeasured.

In batch 3, two proposers initially considered removing observers.
One was asked to take a different approach. Its final `a6010c8e`
scored 170 against 169 for its parent. It has no descendants here.
The original prompt history is incomplete. This disclosure is
retrospective. In batch 6, the second proposer was asked to avoid
duplicating a pooling idea before any scores were available.
The common archive and outside guidance limit attribution even for
edits whose builder ancestry is entirely internal.

## Checks before launch

Every candidate passed the static audit and generated twelve proposals
from seven synthetic winning groups in a sandbox. All three external
models also returned finite costs after a JSON round trip on synthetic
choices with and without a guide. These are interface tests.
For the proposal replay, run the following from the repository root.

```sh
python -B -m rsi6.improver.proposal_audit rsi6/results/track_r/mg06_20261216/internal.json
```

Ledger entry 9925 covers the isolation repair. Each screen now runs in
a separate process and writes under its own hash prefix inside the job
directory. The file name and the unit and CPU accounting are unchanged.
The calibrated threshold is checked against the original ledger record.
This branch continues the PR experiment independently of the default
branch under instruction 36. No merge or success claim follows from a
development screen.
