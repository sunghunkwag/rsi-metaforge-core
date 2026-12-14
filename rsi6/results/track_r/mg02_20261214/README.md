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
