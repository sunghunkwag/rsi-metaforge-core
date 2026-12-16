# Track R meta-generation 2

This batch uses the [verified first generation](../mg01_20261214/README.md)
and the unchanged [screening protocol](../../../registry/track_r.json).
No sealed panel, R1 confirmation or R2 comparison is in the
[plan](../../../runs/track-r-mg2.json).

## What the first generation changed

After storing all 14 results, the archive head was
`1365ff1da495f62391c96123efea4156a3b0d917b0948c31f599323a5c51a2d6`.
I0 selected three different parents with the original score and novelty
rule. It generated four internal proposals per parent under seed 2.
I0 had no qualifying examples with which to train its edit ranker.
The observed counts influenced parent selection only. The highest
scoring builder supplied the incumbent but was absent from the three
sampled parents. See the [proposal trace](internal.json).

| Screened parent | Parent score | Minimum to beat parent | Internal variations |
| --- | ---: | ---: | --- |
| 4ac05d70, bit weighting | 160 | 169 | Pool examples, third-order observers, longer memory, start from no observers |
| 7ae34f4e, observer gain | 161 | 170 | Pool examples, bit weighting, ordering by size, exploration mass |
| fe1e8d8d, exploration | 165 | 174 | Two passes, smaller and larger allowances per attempt, unproved targets first |
| 6471d40f, pool examples | 167 | 176 | Two separate language-model proposals below, excluded from the internal-only counts |

The margin remains strictly greater than eight. Report every version
against its parent and against B0, including the matched gains and
losses. Exceeding both margins triggers the full development procedure
before eligibility for registered confirmation. The previous batch
contributed one consecutive miss toward the six-generation stop rule.

## Separate proposals from I0's brief

Two independent proposers saw the same parent and eligible archive.
Neither received development labels or test proofs. Both kept the
parent's curriculum.

* [Selective replay](../../../improver/versions/B/878f5bb10f9198c7.py)
  retains distinct earlier decisions missing from the new pass.
  It checks the theorem, goal features and chosen candidate features,
  and halves the replay weight when the theorem still has a proof.
* [Within-proof weighting](../../../improver/versions/B/d2eaa070a8d50996.py)
  uses predictions from the opposite training fold to emphasize
  accepted decisions assigned low probability mass. The final fit
  preserves the total weight of each proof.

All fourteen variants passed the source audit and exercised the separate
edit-model interface on a synthetic fixture. Only real screening results
can enter the archive. The six jobs screen groups of 3, 3, 2, 2, 2 and 2
on the 252 development targets. The proposal worker CPU is recorded
separately. Language-model generation cost is unmeasured.

## Screening outcome

[Run 49251787762](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49251787762)
completed at commit `0cf170bf5f87b508e08313f7489468c168097d1c`.
All six ZIP digests matched the [manifest](raw/run.json). The two proof
checkers accepted all 10,442 proof occurrences across the fourteen
records and the reference B0 screen. The [complete audit](screens.json)
includes every gain and loss against B0. All rows use the same 252
development targets. A positive delta alone is insufficient for selection.

| Builder | Parent score | Change | Proved | Delta vs parent | Gained / lost vs B0 |
| --- | ---: | --- | ---: | ---: | ---: |
| 90f59910 | 160 | Pool examples | **169** | **+9** | 12 / 3 |
| 1caeea59 | 160 | Third-order observers | 158 | -2 | 4 / 6 |
| b04d709b | 160 | Three passes of history | 157 | -3 | 2 / 5 |
| a39bffbd | 160 | Empty observer start | 165 | +5 | 8 / 3 |
| ffceadf7 | 161 | Size ordering | 147 | -14 | 1 / 14 |
| ef73b8fd | 161 | Less exploration | 164 | +3 | 4 / 0 |
| f6ffd03e | 161 | Pool examples | 166 | +5 | 9 / 3 |
| adf3d1f8 | 161 | Bit weighting | 163 | +2 | 5 / 2 |
| acf41d85 | 165 | Two passes of history | 160 | -5 | 3 / 3 |
| d2f2e140 | 165 | 10,000 units per attempt | 164 | -1 | 7 / 3 |
| 73ad9a48 | 165 | 40,000 units per attempt | 156 | -9 | 2 / 6 |
| 297ac537 | 165 | Unproved first | 162 | -3 | 4 / 2 |
| 878f5bb1 | 167 | Selective replay (LM) | 169 | +2 | 11 / 2 |
| d2eaa070 | 167 | Within-proof weighting (LM) | 168 | +1 | 10 / 2 |

The internal edit `90f59910` kept all 160 solves of its immediate
parent `4ac05d70` and gained nine. Against the earlier pool-only
builder `6471d40f` it gained three and lost one. The four observed
counts are 160 for B0, 160 with bit weighting alone, 167 with pool
access alone and 169 with both. There is little evidence here that
the combination explains more than pool access. The candidate used
708 attempts per pass and 9,466,974 total training units against
354 and 6,684,102 for its parent under identical caps.

One of 14 proposals cleared both margins, or one of 12 internal
edits. Across two batches the counts are one of 28 and one of 24.
This resets the consecutive miss count to zero. Screening cost
16,107.62 CPU seconds this batch, including 13,998.59 for internal
edits. Cumulative screening cost is 33,744.11 CPU seconds, including
29,169.43 for internal edits. Cross-job CPU totals describe cost only.
The [qualification rule](../../../registry/track_r_qualification.json)
now calls for a 504-theorem development comparison against B0 and
the one-generation control. The candidate has no sealed confirmation.
