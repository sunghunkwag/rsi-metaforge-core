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

## Checked results

[Run 49668807089](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49668807089)
finished all six screening jobs at `d1e72e8`. Each ZIP matched its
[GitHub digest](raw/run.json). The job, hash directory, file name
and full builder hash in each payload matched the plan. The raw
files preserve the original bytes under the artifact name with the
two inner directories removed. Both checkers accepted all 17,449
candidate proof occurrences and all 545 from B0.

| Group | Proposals | Beat parent by at least nine | Best of 252 | CPU seconds |
| --- | ---: | ---: | ---: | ---: |
| All | 15 | 0 | 173 | 19,121.80 |
| Internal edit | 12 | 0 | 173 | 15,824.92 |
| Internal edits back to B0 | 8 | 0 | 173 | 10,263.73 |

The [audit](screens.json) compares the candidates with B0 and
their parents. The table below uses each candidate's own parent.
The last column counts regained cases solved by an earlier ancestor.

| Builder | Origin | Parent | Parent count | Gained | Lost | Proved | Recovered |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 4e08032d | internal | 476b0212 | 172 | 2 | 1 | 173 | 0 |
| 6c2ed1b6 | internal | 745ce08b | 170 | 2 | 0 | 172 | 1 |
| d6be1562 | lm | 195a7c06 | 172 | 2 | 1 | 173 | 0 |
| 1ac58520 | lm | 195a7c06 | 172 | 1 | 1 | 172 | 1 |
| 44018234 | internal | 476b0212 | 172 | 1 | 3 | 170 | 1 |
| 91534db8 | internal | 745ce08b | 170 | 2 | 3 | 169 | 1 |
| 267e4a26 | lm | a24a75de | 172 | 0 | 0 | 172 | 0 |
| 6c2a36c4 | internal | eaaa1060 | 171 | 1 | 2 | 170 | 1 |
| 9398169f | internal | 476b0212 | 172 | 1 | 2 | 171 | 0 |
| 4caf7788 | internal | eaaa1060 | 171 | 2 | 10 | 163 | 1 |
| 7c1853c6 | internal | 476b0212 | 172 | 0 | 0 | 172 | 0 |
| 5c643a40 | internal | 745ce08b | 170 | 4 | 4 | 170 | 1 |
| a8d56758 | internal | eaaa1060 | 171 | 1 | 8 | 164 | 1 |
| 26785443 | internal | 745ce08b | 170 | 3 | 2 | 171 | 1 |
| dc3639d7 | internal | eaaa1060 | 171 | 2 | 3 | 170 | 1 |

Two builders gained two and lost one to reach 173. They shared
171 solves and each had two solves the other missed. The [retention
audit](retention.json) shows that all four gains over their
respective parents were new to those lineages but already solved
elsewhere. The union stayed at 182 of 252.

The internal leader `4e08032d` lowered the exploration mixture from
0.05 to 0.02. Its path from B0 scored 160, 161, 166, 170, 168, 172
and 173. This path includes a regression. The other leader
`d6be1562` came from a language model. It tied rare feature values
during fitting. The largest net gain in this batch was two, from
`6c2ed1b6`. No candidate qualifies for the full comparison.

One of 85 proposals has cleared both screening margins so far. It
was one of 72 internal edits and one of 60 with exclusively internal
builder ancestry. It failed the development comparison in batch 3.
The current miss streak is four. No sealed evaluation has run.

## Separate exploratory self-edit replay

After the sixth plan was frozen and before its scores were available,
the [paired proposal reader](../paired_proposals/README.md) ran on
the prefix ending after batch 5. This is an exploratory follow-up
to the preregistered 19-record rehearsal. Two calls to I0's self-edit
operator produced a [data mutation weight of 2](replay_20261214.json)
and an [observer mutation weight of 0.5](replay_20261216.json).
The original value was 1 in both cases.

Using seeds 1 and 2, each program proposed 24 distinct parent and
genome pairs. Each modified program shared seven with I0 and
proposed 17 different pairs. The parent lists were identical across
arms. A fresh replay reproduced every ordered candidate excluding
CPU times. The archive, stored versions and screening plan were
unchanged. No scores were collected for this comparison. It cannot
establish better proposals or an R2 result.
