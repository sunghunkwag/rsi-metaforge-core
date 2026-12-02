# Can a proof learner improve for consecutive generations?

Starting from the frozen design-p M3, each parent finds proofs, and the kernel checks them. The learner fits an additive correction to the parent's premise scores from the choices those proofs made, with a fixed ridge penalty of 4. Each child inherits the feature vocabulary and the parent's weights. It can therefore carry earlier learning forward while fitting the current block. Every model uses the same filtered search with 3,000 units per target.

## Study 1: admit updates on a separate selection block

Four rounds used 32 training, 16 selection and 32 audit theorems each. A candidate advanced if it solved more selection theorems, or tied and used at least 5% fewer meter units. The initial model and all four deployed generations also took one common 48-theorem test on uniqueness. The [advance plan](PLAN.md) fixed the panels and success criteria.

| Round | Training choices | Selection parent / candidate (of 16) | Candidate admitted | Audit parent / candidate (of 32) | Candidate gained / lost |
| --- | ---: | ---: | --- | ---: | ---: |
| 1 | 71 | 11 / 11 | Yes | 22 / 25 | 4 / 1 |
| 2 | 54 | 13 / 13 | No | 22 / 24 | 3 / 1 |
| 3 | 61 | 5 / 5 | No | 12 / 15 | 3 / 0 |
| 4 | 46 | 12 / 12 | No | 14 / 15 | 1 / 0 |

Every selection block tied on solved targets. Only the first candidate cleared the efficiency threshold, using 16,155 units against 17,378. The last three candidates beat the same deployed parent on their respective audit blocks. Their gains cannot be added along a lineage. The deployed models scored **26, 27, 27, 27, 27 of 48** on the common test. The last model gained two proofs over the seed and lost one. Both prespecified consecutive-gain criteria failed.

The [gated archive](chain.json) contains every proof, meter reading, candidate digest and adoption decision. Its [audit](audit.json) rechecked the proofs and reproduced all four candidate digests by replaying the 128 training searches.

## Study 2: inherit every update

The three rejected candidates in Study 1 motivated a separate [follow-up protocol](SHADOW_PLAN.md). We restarted from M3 and let each candidate produce the proofs for training the next generation. Each round used 16 training and 16 audit theorems. All 176 targets, including a common test of 48 set-theory theorems, were disjoint from Study 1. The follow-up was specified after seeing Study 1 and before measuring this lineage.

| Round | Training choices | Audit parent / child (of 16) | Child gained / lost |
| --- | ---: | ---: | ---: |
| 1 | 21 | 4 / 6 | 2 / 0 |
| 2 | 36 | 8 / 8 | 0 / 0 |
| 3 | 18 | 5 / 5 | 0 / 0 |
| 4 | 16 | 6 / 6 | 0 / 0 |

The five generations scored **37, 37, 37, 36, 35 of 48** on the common set-theory panel. Comparing G4 directly with G0, the last model lost two proofs and gained none. Both consecutive-gain criteria failed. Advancing the models did produce a chain of inherited updates, but enabled no new round-audit successes after G1. These studies used historical development sections and different training sizes. Their final scores do not estimate the causal effect of the selection rule. Neither protocol supports adoption for repeated improvement or a claim about human-level performance.

The [second archive](shadow.json) stores all attempts. Its [audit](shadow-audit.json) checks disjoint targets, replays all 64 training examples, reproduces the four candidates and verifies the stored proofs.

## Reproduction

Use the repository's pinned set.mm corpus and Python dependencies. Set `OPENBLAS_NUM_THREADS=1` and run from the repository root. Choose new output paths for the two searches.

```sh
python -m rsi6.fetch setmm
python -m rsi6.experiments.dev_anchored_chain --out gated-replay.json
python -m rsi6.experiments.audit_anchored_chain gated-replay.json --replay-training
python -m rsi6.experiments.dev_shadow_lineage --out shadow-replay.json
python -m rsi6.experiments.audit_shadow_lineage shadow-replay.json
```
