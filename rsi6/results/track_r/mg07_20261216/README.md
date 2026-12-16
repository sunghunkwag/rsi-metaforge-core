# Track R meta-generation 7

[Generation 6](../mg06_20261216/README.md) ended with a fourth
consecutive miss. The [seventh plan](../../../runs/track-r-mg7.json)
tests 14 candidates in six jobs, each with a separate process and
output directory. The two passes from M6, 20,000 units per theorem,
252 development cases and two strict margins are unchanged. No
candidate is due for a 504-case comparison or sealed confirmation.

## Records available to the improver

The [internal batch](internal.json) used I0 with seed 7 and the
first 189 [archive records](../archive.jsonl), ending at
`6616a4a35cf78101fc94d0b4715b72d4cd9a9b521db7800d8c5ac4391991d56a`.
Both leaders scored 173 in generation 6. The incumbent rule chooses
the earlier entry, `4e08032d`, an internal lineage.

The [group audit](evidence.json) counted 72 screened internal edits
in 16 groups sharing a parent and generation. Each group had a
score difference. Within those groups, 131 of 156 pairs had
different scores. All 131 also had different feature codes.
Of these pairs, 125 were in groups where no child beat the parent
by nine. I0 accepts just one group. The differences are descriptive
and dependent. They do not establish reliable preferences.

With a single accepted event, the incumbent cannot construct a
nonempty training and validation split for its observer selector.
The [proposal replay](ranking.json) found no fitted observer. The 48
offers all cost four bits. Nine slots used the ranking. A separate
preview with masked features kept the parents and shared three
novel hashes. The random draws diverge, so the overlap cannot
establish a benefit from the ranking.

## Internal draws

| Parent | Proved | Required | New children | Changes tested separately |
| --- | ---: | ---: | ---: | --- |
| 33032bcb | 169 | 178 | 3 | Unproved cases first, more units per attempt, higher observer gain threshold |
| 1812cbb1 | 165 | 174 | 4 | Retry failed cases, remove bit weighting, double the search step, unproved cases first |
| 7c1853c6 | 172 | 181 | 4 | Reduce pool share, retry failed cases, order by size, lower selection penalty |

All eleven have internal builder ancestry back to B0. A twelfth
draw removed bit weighting from `33032bcb`. It reproduced
`4762c12752a37af2992196fcd6226b335d3639486e492c678d865484ec2f7ccb`,
already screened in generation 4. The normal source-hash filter
excluded it. There was no redraw and no second use of its score.

## External proposals

The [proposal record](proposers.json) contains the input brief,
instructions, parents, source hashes and descriptions. Each proposer
received one request. All three were admitted without manual source
changes. Each must solve at least 182 of 252. The cost of language
model generation is unknown.

| Builder | Parent | Change to fitting |
| --- | --- | --- |
| 002a4b58 | 4e08032d | Try up to 32 threshold cuts in fitted interactions and fold a validated residual adjustment into the original table |
| f434045d | 4e08032d | Compare the full model with blends using up to four shorter prefixes refitted at the selected penalty |
| 25a0f2fb | d6be1562 | Test up to eight ways to condition a selected interaction on a second goal variable and require gains after joint refitting |

The last method uses unlabeled goal counts across both training
folds to identify supported contexts. It may add a three-axis lookup
outside the usual two-axis proposal grammar. The fixed search
allowance is unchanged. Actual CPU costs must be reported.

All 14 sources passed the audit and produced twelve proposals each
from a synthetic history of seven winning groups. Separate synthetic
fixtures activated the three new methods, including a two-goal XOR
choice for the last one. These tests measure compatibility only.

## Reproduction

The first command replays the proposal paths. The second reads only
the pinned archive prefix and checks the event count against the
saved batch. Neither command changes the archive.

```sh
python -B -m rsi6.improver.proposal_audit rsi6/results/track_r/mg07_20261216/internal.json
python -B -m rsi6.improver.proposal_audit --evidence rsi6/results/track_r/mg07_20261216/internal.json
```
