# Track R meta-generation 3 and the first development comparison

The [plan](../../../runs/track-r-mg3.json) has one job for the
[second generation's only screening winner](../mg02_20261214/README.md)
and five separate jobs for 14 new screens. All concern the development
data. None reads a sealed panel or modifies the evaluation criteria.

## How the previous win affected proposals

I0 selected the earliest top scorer, `90f59910`, as the incumbent
builder. This version of B both builds proof search models and fits
I0's edit model. The verified archive provided one winning sibling
group. The edit model selected **zero observers**. It assigns equal
cost to every proposed edit. Although nine proposals have the flag
`ranked`, those slots were resolved in draw order. The other three
were sampled for exploration. There is no evidence yet that I0
learned to prefer good edits.

[Two previews](ranking.json) used the same seed, archive head,
incumbent and parent scores. For the second preview only, edit
features were withheld from a copy of the archive. This removed the
training event and switched I0 to random sampling. Both runs picked
the same three parents. Two of the 12 proposed hashes overlapped.
Changing the sampling path changes later random draws as well.
The preview without features was never screened or entered in the
archive. It cannot establish a difference in quality.

Reproduce both previews and check the hashes against the
[accepted proposals](internal.json) from the repository root.

```sh
python -m rsi6.results.track_r.mg03_20261214.replay_proposals
```

## Proposed modifications

| Parent | Score | Minimum to clear both margins | Four internal edits |
| --- | ---: | ---: | --- |
| 96a41eba, score calibration | 160 | 169 | Reset observers, increase observer limit, decay older passes, change search step |
| f6ffd03e, observer gain with pool | 166 | 175 | Order by size, stronger regularization during selection, change observer gain, allow third-order features |
| 90f59910, bit weighting with pool | 169 | 178 | Group size values, fix the regularization grid to one value, increase exploration, lower the per-attempt allowance |

Four internal edits descend from the first generation's language-model
builder `96a41eba`. The feedback report will distinguish all 14
candidates, the 12 internal edits by immediate origin and the eight
with exclusively internal builder ancestry back to B0. These counts
describe code provenance. They do not isolate the effect of other
proposals in the shared archive. Some parameter changes can be inert,
including decay when the builder uses only the latest pass. All scores
will count.

Two language-model proposers received I0's brief, the same incumbent
and the screened archive. Both initially proposed observer removal.
The second proposer was asked for a distinct approach after the
overlap was identified. Both final edits need at least 178 of 252.

* [Observer removal](../../../improver/versions/B/b5834eecf5affe14.py)
  estimates the effect of subtracting each inherited observer on
  held-out training folds. It removes at most one if a refit confirms
  an improvement beyond the existing gain threshold.
* [Repeated choices](../../../improver/versions/B/a6010c8eaadb1f15.py)
  reduces the weight of repeated combinations of goal and chosen
  candidate features. It counts repeats separately within each subset
  and restores the total weight of that subset.

All candidates passed the source audit and ran on a synthetic edit
history. The two new source edits also built models with inherited
features on a separate synthetic fixture. Neither fixture contributes
a screening outcome. Language-model generation cost is unmeasured.

## Development decision

The [runner](../../../improver/run.py) checks both screening margins
against the archive before running the existing [procedure](../../../improver/gates.py).
F and B0 each train for three generations from M6. QF uses F for one
generation with the full training allowance. The three arms are
interleaved in one job. The CPU band is 10% relative to F and the
cheaper arm is rerun when required. The candidate must win both
paired exact McNemar comparisons after Holm correction and gain at
least six theorems over B0. A missing CPU match invalidates the
decision. Track R jobs time out after 295 minutes including setup.
An incomplete job cannot qualify a candidate.

Use the [independent audit](../../../improver/development_audit.py)
with the frozen plan and the downloaded development file. It checks
candidate identity against the plan, panel order and membership,
budgets, recorded timing sums, stop rules, proof certificates and
the paired decision. It cannot authenticate the timer itself.

```sh
python -m rsi6.improver.development_audit --plan rsi6/runs/track-r-mg3.json FILE
```

The 504 cases include the 252 used in screening. Even a positive
decision here is exploratory. Only then would the
[qualification rule](../../../registry/track_r_qualification.json)
permit registering a separate R1 confirmation.

## Outcome on the full development panel

[Run 49265461194](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49265461194)
completed at `ea3b5c8516aa3bb63c50b8024da7a7a9353d275f`. The six
original ZIP digests matched the [artifact manifest](raw/run.json).
The [independent decision](development.json) checked 4,465 proof
occurrences with both checkers. Both comparisons were valid.
**The candidate failed the single-generation comparison.** No sealed
confirmation is due.

| Arm | Generations | Training units used | CPU seconds | Solved / 504 |
| --- | ---: | ---: | ---: | ---: |
| F, 90f59910 | 3 | 13,770,657 | 2,174.63 | 329 |
| B0, original | 3 | 10,053,028 | 1,945.14 | 314 |
| B0, first match at 1.10 times the scale | 3 | 11,019,028 | 2,208.46 | 315 |
| QF, 90f59910 given the whole allowance at once | 1 | 12,981,771 | 2,376.29 | 329 |

B0 was 10.55% cheaper than F, outside the permitted band. Its first
retry was 1.56% more expensive. QF was within the band at 9.27% more
than F. The four arms used 8,704.52 CPU seconds. The original training
allowance was 21,240,000 units per arm. The matched B0 allowance was
23,364,000.

| Comparison | Shared solves | F only | Other only | Net | Exact p | Holm p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| F vs matched B0 | 309 | 20 | 6 | +14 | 0.0093553 | 0.0187106 |
| F vs QF | 319 | 10 | 10 | 0 | 1 | 1 |

On the 252 screening cases, F solved 169 and QF solved 166.
On the other 252 cases, F solved 160 and QF solved 163. The small
advantage reversed. This split is descriptive only. The comparison
does not show a benefit from training repeatedly at this budget.
The 504 outcomes never enter the proposal archive.

## Third screening outcome

The two checkers accepted 14,221 proof occurrences including the
reference screen. The [screen report](screens.json) lists changes
against B0. The table below compares each solve set with the actual
parent's set on the same 252 cases.

| Builder | Parent | Change | Proved | Gained / lost vs parent |
| --- | --- | --- | ---: | ---: |
| 4b6cf398 | 96a41eba | Reset observers | 165 | 6 / 1 |
| df02ebe6 | 96a41eba | Higher observer limit | 160 | 0 / 0 |
| c27bc5df | 96a41eba | History decay | 160 | 0 / 0 |
| 8045db89 | 96a41eba | Larger search step | 166 | 7 / 1 |
| 1b617066 | f6ffd03e | Order by size | 169 | 5 / 2 |
| 3c66f8f4 | f6ffd03e | Stronger selection penalty | 170 | 5 / 1 |
| b1bf3b80 | f6ffd03e | Observer gain | 168 | 3 / 1 |
| 8e479913 | f6ffd03e | Third-order features | 168 | 3 / 1 |
| a8ec0147 | 90f59910 | Group size values | 169 | 2 / 2 |
| a97ca3e0 | 90f59910 | Fixed regularization | 166 | 0 / 3 |
| 89dde810 | 90f59910 | More exploration | 168 | 1 / 2 |
| 474039e5 | 90f59910 | Smaller allowance per attempt | 167 | 1 / 3 |
| b5834eec | 90f59910 | Observer removal (LM) | 171 | 4 / 2 |
| a6010c8e | 90f59910 | Discount repeated choices (LM) | 170 | 2 / 1 |

| Group | Beat parent by at least nine | Best | Screening CPU seconds |
| --- | ---: | ---: | ---: |
| All edits | 0 / 14 | 171 | 12,850.92 |
| Internal edits | 0 / 12 | 170 | 10,978.80 |
| Exclusively internal builder ancestry | 0 / 8 | 170 | 7,673.75 |

The largest gain over a parent was six. The consecutive miss count
is now one. Across three waves one proposal cleared both margins
among 42 overall, 36 internal edits and 32 with internal builder
ancestry. That proposal failed development qualification. Across
B0 and all 42 candidates, 179 distinct cases have been solved at
least once. Just two cases were new in this wave, one each from
`8045db89` and `1b617066`. This union uses hindsight and is not a
builder score. The edit model still has just one winning example.
