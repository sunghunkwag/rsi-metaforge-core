# Can proof-search capability accumulate?

Three historical development experiments compare different ways to preserve earlier successes. Each experiment has its own advance protocol and measured resource. The last experiment revisits the template panel after its failure became known.

## Routing among earlier specialists

We recovered all five models of the earlier shadow lineage by reproducing 64 training searches and their candidate hashes. Given a new theorem, a policy assigns at most 3,000 total unification units across one or two specialists. Schedules were fitted on 48 earlier set-theory targets, split evenly by presence of essential hypotheses. They were frozen before evaluating the remaining 109. All live contextual searches matched the proofs and units predicted by the truncated traces.

| Successes | G0 | G1 | G2 | G3 | G4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Contextual policy, calibration / 48 | 37 | 38 | 38 | 38 | 38 |
| Contextual policy, later targets / 109 | 76 | 75 | 75 | 75 | 75 |
| One pooled policy, later targets / 109 | 76 | 76 | 75 | 75 | 75 |
| Newest model alone, later targets / 109 | 76 | 76 | 74 | 78 | 78 |
| Retrospective union of all available full-budget models / 109 | 76 | 77 | 80 | 80 | 81 |

The contextual G4 lost `eqtrd` against G0 and gained nothing. It spent 133,649 performed units across the panel against G0's 125,953. The union uses information about which model actually succeeded, so its 81 proofs measure diversity only. The deployed selector did not exploit that diversity. The [plan](PLAN.md), [raw traces and learned schedules](record.json) and [independent audit](audit.json) are available.

## Rebinding complete proof programs

Four training cohorts supplied 24, 16, 18 and 15 kernel-verified proofs. The append-only bank mapped local variables and mandatory hypotheses to typed or positional slots. A target supplies its own bindings. Programs are tried oldest first, so an earlier success remains reachable with the exact same proof and spent token count.

The bank grew to 73 distinct templates and solved zero of 389 later theorems at every stage. G4 spent 165,673 proof-token steps across the panel. With zero initial successes, observed retention on this panel is vacuous. The real-kernel unit tests separately exercise nonempty retention. Token accounting here differs from the unification budgets used in the other studies. See the [plan](TEMPLATE_PLAN.md), [attempts](templates.json) and [audit](template-audit.json).

## Recombining premises from each successful proof

Each training proof generated a small immutable library containing its certified theorem plus the logical assertions used in that proof. An ordinary typed prover could assemble a different proof from those premises and the target's hypotheses. Every stage first ran frozen M3 for 1,000 units. On failure, it tried each learned library for up to 25 units in insertion order under the shared 3,000-unit cap. The 389 targets followed all training theorems in the database. They had already been scored in the template study.

| Measure on 389 common targets | G0 | G1 | G2 | G3 | G4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Learned libraries | 0 | 24 | 40 | 58 | 73 |
| Maximum usable units per target | 1,000 | 1,600 | 2,000 | 2,450 | 2,825 |
| Seed plus small libraries, solved | 194 | 194 | 194 | 194 | 194 |
| Ordinary M3 at the same stage ceiling, solved | 194 | 201 | 203 | 212 | 213 |
| Seed plus small libraries, performed units | 230,295 | 320,945 | 386,420 | 454,470 | 509,470 |

Appending libraries retained the exact proof and cost for all 194 initial successes at every stage. None of the other 195 targets acquired a proof. M3 alone at the full 3,000-unit allowance solved 214 targets in 598,967 units. G4 gained zero and lost 20 against that control. Both prespecified criteria failed. The extra 279,175 units above the seed prefix establish that the smaller provers did search. These results do not identify whether a larger per-library allowance or different premise selection would help.

The [advance plan](CAPSULE_PLAN.md), [per-target proofs and costs](capsules.json) and [independent replay](capsule-audit.json) contain the section breakdown and paired results. The strongest verified property here is retention for a fixed theorem and unchanged prefix. These studies provide no evidence of repeated acquisition across generations or of performance beyond a human baseline.

## Reproduce

From the repository root, set `OPENBLAS_NUM_THREADS=1`, use the repository's Python dependencies, and choose new output paths. The audit modules also accept the archived records linked above.

```sh
python -m rsi6.fetch setmm
python -m rsi6.experiments.dev_proof_portfolio --out routing-replay.json
python -m rsi6.experiments.audit_proof_portfolio routing-replay.json
python -m rsi6.experiments.dev_template_bank --out templates-replay.json
python -m rsi6.experiments.audit_template_bank templates-replay.json
python -m rsi6.experiments.dev_capsule_chain --out capsules-replay.json
python -m rsi6.experiments.audit_capsule_chain capsules-replay.json
```
