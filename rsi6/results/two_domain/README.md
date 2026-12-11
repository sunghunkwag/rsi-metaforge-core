# Two-domain studies, December 4–6, 2026

**Recovered development record.** The December 7 review found only the five plans on GitHub.
The experiment code and local run outputs are now archived alongside the plans. The first four
studies missed their joint endpoint. In the fifth, both disjoint panels showed three consecutive
increases in proof count paired with decreases in forecast error from G1 through G4.
[Full trajectories, controls and reproduction commands](RUNS.md) · [Joint scores](frozen-pairs.json)

| file | what it is | committed |
| --- | --- | --- |
| `PLAN.md` | study 1: one conditional-override learner fitted separately in proof search and in M4 forecasting; a causal lemma-removal test | 2026-12-04 |
| `FOLLOWUP.md` | study 2: the same learner with other proof strategies and a fresh M4 cohort | 2026-12-04 |
| `SKELETON_PLAN.md` | study 3: an append-only bank of proof skeletons; M4 Yearly and Quarterly | 2026-12-05 |
| `RELATIVE_PLAN.md` | study 4: relative proof rules and partial forecast updates | 2026-12-06 |
| `RESIDUAL_PLAN.md` | study 5: two larger panels with frozen proof banks and a residual forecast learner | 2026-12-06 |

Study 5 reconstructed the four updates from study 4's [training lineage](relative.json).
Both panels used the same frozen banks and forecast policies. Fixed M3 solved every theorem the
final bank solved and another 225 on panel A and 117 on B. The batch forecast control also
finished slightly ahead of the growing-prefix learner on both panels.

## Interpretation

Each generation uses the same fitting procedure on a larger training prefix or appends patterns
to an existing bank. This measures a learning curve. The [owner's directive](../../OWNER_DIRECTIVE.md)
requires evidence that a change to the acquisition mechanism itself improves later acquisition.
The five studies leave this question open.

The plans were fixed in sequence, with earlier outcomes informing later designs. Under
[section 14 of the research plan](../../RESEARCH_PLAN.md), all five attempts belong to one
exploratory family. The measurements lack family-adjusted tests and CPU-matched comparisons.
The two panels share training history, and the proposer previously saw historical development data.

## Certificate verification

The [kernel](../../kernel/metamath.py) and [independent checker](../../experiments/independent_check.py)
accepted 1,233 distinct certificates for 1,157 statements across 2,002 recorded occurrences.
After fetching the pinned database with `python -m rsi6.fetch setmm`, run
`python -m rsi6.experiments.check_two_domain_certificates` from the repository root.
CI compares this offline replay to the [archived counts and corpus digest](certificates.json).
The replay checks stored witnesses. New proof searches require explicit owner direction under
[section 7 of the repository rules](../../../AGENTS.md).
