# Track R meta-generation 1

This is the first screening batch after the calibration in
[run 1](../run01_20261214/README.md). The work uses the
[registered protocol](../../../registry/track_r.json) and
[qualification rule](../../../registry/track_r_qualification.json).
No confirmation or sealed panel is part of the [plan](../../../runs/track-r-mg1.json).

[Hosted run 49209219690](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49209219690)
uses the frozen commit `bdc17fb5671e78d5f985c1ce260ae677c5a7b459`.
The feedback reader checked all fourteen screens before recording the batch.

## Outcome

**Zero of 14 proposals beat their parent by the registered margin.**
The best internal proposal solved 167 of 252, two short of the required
169. It added nine solutions and lost two relative to B0. This was the
first consecutive miss. No development comparison or sealed confirmation
was triggered. There were no qualifying wins for training I0's edit ranker.

| Builder | Change | Training proofs, G1 / G2 | Test | Gained | Lost | CPU seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 88ef9a79 | Penalty grid | 192 / 194 | 154 | 0 | 6 | 1,225.47 |
| 884b2b7a | History decay | 192 / 193 | 160 | 0 | 0 | 1,226.62 |
| a0d3f517 | Maximum bits | 192 / 193 | 160 | 0 | 0 | 1,277.33 |
| 0496166e | 40,000 training units | 194 / 195 | 160 | 4 | 4 | 1,489.47 |
| fe1e8d8d | Exploration mass | 192 / 179 | 165 | 7 | 2 | 1,228.82 |
| 6471d40f | Include pool examples | 489 / 503 | 167 | 9 | 2 | 1,387.85 |
| 4d7c0eb4 | Retry at 10,000 | 192 / 193 | 160 | 0 | 0 | 1,686.88 |
| a2fb5e6f | Keep multiple passes | 192 / 193 | 165 | 6 | 1 | 761.50 |
| 230a64a3 | 10,000 training units | 175 / 176 | 165 | 7 | 2 | 730.32 |
| 5c6c2be7 | Retry at 20,000 | 192 / 193 | 160 | 0 | 0 | 2,127.78 |
| 7ae34f4e | Observer gain | 192 / 205 | 161 | 5 | 4 | 1,240.82 |
| 4ac05d70 | Bit weighting | 192 / 194 | 160 | 5 | 5 | 787.98 |
| 96a41eba | LM, calibration | 192 / 193 | 160 | 0 | 0 | 1,233.18 |
| 538c86d2 | LM, shrinkage | 192 / 193 | 158 | 0 | 2 | 1,232.47 |

The pool proposal trained on 708 theorems per pass, including 354
additional earlier theorems, within the original 7,080,000-unit cap.
Training counts therefore have a different denominator. Its 167 is
an exploratory maximum across candidates. It supplies one possible
parent for further search. The two LM edits scored 160 and 158.
The 12 internal candidates used 15,170.84 CPU seconds in total. All
14 used 17,636.49. These sums describe cost across different machines.

The [artifact manifest](raw/run.json) stores the six verified ZIP
digests. Both checkers accepted 8,222 proof occurrences for the
proposals and 545 for the reference, including training and test
proofs. [Screen details](screens.json) include every gained and lost
label, origin and parent. The verified archive ends this generation
at `1365ff1da495f62391c96123efea4156a3b0d917b0948c31f599323a5c51a2d6`.

## Repaired R1 calibration

Neither development null passed. Each comparison below uses its own
CPU match. The first adjustment sufficed in all three pairs that
required one. The other pair started inside the band. Both checkers
accepted all 7,284 proof occurrences. All four Holm-adjusted p-values
were 1.0. These observations establish that the procedure can fail.

| Null | F vs B0 | F vs one generation with the chain budget |
| --- | ---: | ---: |
| Different fold salt | 316 vs 314 | 317 vs 314 |
| Random edit | 314 vs 315 | 315 vs 316 |

Run `python -m rsi6.results.track_r.mg01_20261214.verify_nulls` to
rebuild the [independent reading](null_audit.json) from the raw rows,
certificates, unit budgets and CPU measurements.

## Before launching

The previous two development nulls completed in
[run 49178056959](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49178056959).
The [check](prior_null/check.json) accepted all 6,517 archived proof
occurrences with both checkers. **Both null readings are void.**
The random edit inherited the retry issue recorded in ledger entry
9921. Both jobs ran arms sequentially. When F used less CPU, the
harness could skip a required comparison at matched cost. It could
also discard a match on the last allowed step. The original files
[for the salt](prior_null/null_50218011910df255.json) and
[for the edit](prior_null/null_0bfd117f069a763c.json.gz) are kept
to make the diagnosis reproducible.

Four regressions failed on the previous code in `f7b13d8`. The repair
in ledger entry 9924 interleaves training by generation with independent
histories, matches the cheaper arm separately in each comparison and
checks the last allowed adjustment. Each control names the arm it
actually adjusted. The previous calibration of the screening margin
uses a different runner path and stands. Both nulls run again.

## Candidates and budget

The first twelve [internal candidates](internal.json) came from
I0, seed 1, on the 19-record archive. Their hashes exactly match
the first parent stream in the [proposal replay](../paired_proposals/).
B0 was the only eligible parent. There were zero ranking events.
The recorded proposal CPU is the sandboxed worker time. It excludes
process startup and language-model time.

Two separate language-model proposers received I0's brief and the
same eligible history. One fits the score scale and regularization
jointly under the exploration mixture and cost floor
([`96a41eba5ca578b4`](../../../improver/versions/B/96a41eba5ca578b4.py)).
The other uses disagreement between two training folds to shrink
unstable coefficients
([`538c86d25caaad30`](../../../improver/versions/B/538c86d25caaad30.py)).
They count only in the all-candidate analysis. Their generation
cost is separate and unmeasured. All fourteen sources passed the
source audit. The archive identifies each origin, parent and diff.

Four independent jobs screen these versions in groups of 4, 4, 3
and 3. Two jobs repeat the nulls. Each screening starts at M6,
trains for two generations with 354 times 20,000 units each, and
tests on the same 252 development theorems at 20,000 units each.
The margin is strictly greater than 8 against the parent. For B0
at 160 this means at least 169. Never infer efficiency by comparing
CPU time across jobs.

## Reading the run

Keep the complete raw artifacts. Check every proof with both checkers
and verify membership against the plan before entering any screens
in the archive. Report wins, losses and CPU costs for all candidates
and separately for internal proposals. A screening win requires a
full development comparison before any confirmation can be registered.
Six consecutive meta-generations with no candidate beating its parent
stop generation for diagnosis under instruction 35.

### Feeding the next proposal round

From the repository root, with all four screening artifacts extracted
under `raw`, run the following commands. The first checks the complete
batch and the B0 calibration with both checkers. Append `--record` to
enter every result in the archive. Repeating the same import is safe.
The second command writes local proposals and a plan for the next
generation. It refuses an incomplete generation or six consecutive
misses. It does not launch a run. Wait for the current plan to end
and reconcile any concurrent proposals before publishing another.

```sh
python -m rsi6.improver.feedback check --generation 1 --plan rsi6/runs/track-r-mg1.json --folder rsi6/results/track_r/mg01_20261214/raw --run-id 49209219690
python -m rsi6.improver.feedback propose --improver ca054502e2e6c79d8a85ec1e8085aeb4560cc6cce965c4dd91ed4b5b45810fae
```

I0 considers screened versions when choosing parents. Only groups
with an eligible winning edit supply examples to the edit ranker.
The feedback code preserves losses as well as wins. A generation
with no such group does not manufacture a positive training label.
