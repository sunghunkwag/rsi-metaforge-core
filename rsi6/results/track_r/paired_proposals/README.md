# Track R paired proposal replay

**The improver changed what it proposed. Proposal quality is unmeasured.**
This is a test of the path from I0 through its own `self_edit` to a
second executable improver. It used no screening job or evaluation panel.
The [plan](PLAN.md) fixed the archive, mutation seed and proposal seeds
before running the comparison.

The source of [I0](../../../improver/versions/I/ca054502e2e6c79d.py)
itself produced one edit. It set `ops.data` from 1 to 2, changing the
relative weight of mutations to the builder's training data settings.
The proposed improver has source hash
`04fb338fca0d5a4efdff9c5fdd31debe0a33587bdfd29720378cc9948662a9f7`.
Its mutation was a random draw. No outcome selected it.

The [record](proposals.json) preserves the diff, genomes, features, parent
hashes, candidate hashes and CPU measurements. The replay uses the
verified 19-record archive prefix. Only B0 and I0 are eligible in that
snapshot. The archive contains zero eligible examples for training the
edit model. Both versions proposed edits without a learned ranking.

| Proposal seed | I0 distinct | Edited I distinct | Shared | Only I0 | Only edited I |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 12 | 12 | 5 | 7 | 7 |
| 2 | 12 | 12 | 4 | 8 | 8 |
| Across both seeds | 23 | 22 | 12 | 11 | 10 |

Distinct proposals are keyed by parent builder and canonical genome.
The last row includes overlap across different seeds. Both versions
returned 24 slots. One proposal recurred across seeds for I0 and two
for edited I. Both versions returned four data edits. A weight change
need not increase the observed count in a small sample.

The two first runs used 0.078125 and 0.093750 child CPU seconds in
total for I0 and edited I respectively. The self-edit used 0.015625.
These coarse timings exclude interpreter startup and replay. They
cannot establish matched meta-compute. Repeating each arm in a fresh
process reproduced its output exactly after removing CPU time.

## What remains untested

There are only 23 and 22 distinct proposals, with 12 shared across
arms. Counting repeated slots as independent successes would be
misleading. A registered [R2](../../../registry/track_r.json) comparison
still needs its null calibration, sufficient candidates, measured and
matched meta-compute, the additional control, checked screening outcomes
and R1 confirmation of the selected builder. This rehearsal contributes
no successes to those gates and does not consume an official generation.

## Reproduce

Run from the repository root with NumPy installed. The unit test
regenerates the recorded pair from the same prefix, verifies the
ordered proposals and tests a separate synthetic archive with ranking
events. To create another record, use a new destination.

```sh
python -m unittest rsi6.tests.test_paired_proposals
python -m rsi6.improver.paired_proposals --head 37170aadf61e94bf78293eba3deb73dfabb56fd7e7fffbdcb773c3c03d547ab6 --improver ca054502e2e6c79d8a85ec1e8085aeb4560cc6cce965c4dd91ed4b5b45810fae --edit-seed 20261214 --seeds 1 2 --out replay.json
```

Each version executes in a sandboxed subprocess. The fixed harness
checks the self-edit against the original genome, runs both arms with
the same incumbent and immutable archive view, and discards temporary
versions. No entries are appended to the active archive or ledger.
