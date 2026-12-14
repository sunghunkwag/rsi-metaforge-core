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
