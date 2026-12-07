# Two-domain studies (2026-12-04 to 12-06): status of the record

**Studies 1 to 4 are void as evidence, and study 5 has not been run in this repository.** This
folder holds five plans and nothing else: no code, no outputs, no reading.

| file | what it is | committed |
| --- | --- | --- |
| `PLAN.md` | study 1: one conditional-override learner fitted separately in proof search and in M4 forecasting; a causal lemma-removal test | 2026-12-04 |
| `FOLLOWUP.md` | study 2: the same learner with other proof strategies and a fresh M4 cohort | 2026-12-04 |
| `SKELETON_PLAN.md` | study 3: an append-only bank of proof skeletons; M4 Yearly and Quarterly | 2026-12-05 |
| `RELATIVE_PLAN.md` | study 4: relative proof rules and partial forecast updates | 2026-12-06 |
| `RESIDUAL_PLAN.md` | study 5: two larger panels with frozen proof banks and a residual forecast learner | 2026-12-06 |

Plans 2 to 5 cite outcomes of the studies before them: study 1's selector "stopped gaining proof
successes after G1, while its M4 error improved on all four updates"; study 3 had "an empty
transfer result"; study 4 "improved at every proof transition but its forecast error rose by
0.00269 between G2 and G3"; and plan 5 reuses "the five ordered banks from relative.json". None of
the code that produced these outcomes (the conditional-override learner, the M4 forecasting
actions and features, the proof banks) and none of their outputs (`relative.json` among them) is
in the repository. Under `AGENTS.md`, rule 5, an outcome that is cited without its code and outputs
is void until both are committed. These four outcomes are therefore not evidence of anything, and
the plans that follow them cannot be checked against them.

## Whether the design could answer the directive

Even with the records complete, the joint milestone these plans test would not be evidence of the
directive's target. In every study, generation *g* is the **same, unchanged** fitting procedure
applied to a larger share of the training rows (plan 1: "at stage g reveal the next quarter of the
domain's calibration rows and retain earlier calibration rows"), or the same bank with more
entries appended. Held-out error that falls as training data grows is a learning curve. The
acquisition mechanism is never modified, so the directive's condition that "the improved mechanism
itself provides a measurable advantage in subsequent generations" is not tested
(`rsi6/OWNER_DIRECTIVE.md`, success criterion and section 1: "improving benchmark scores without
improving the mechanism responsible for acquiring new abilities").

The five plans were also written one after another, each after the failure of the one before
(plan 3: "the two prespecified shared-selector studies failed"; plan 4 "follows an empty transfer
result"; plan 5 follows study 4's failed forecast transition). Each was fixed before its own run,
but together they are a search over protocols until one passes. Under `RESEARCH_PLAN.md`,
section 14, such a sequence is one family, and a pass of its last member would be read with all
five counted.

## What would make the record whole

Commit the code and the outputs of studies 1 to 4 as they were run, with the commit each ran
from; or leave this notice standing. Study 5 should not be run as planned: by the decision rules of
section 14 it would be the fifth member of one family, and by the direction recorded in
`AGENTS.md`, section 7, the proof form needs an explicit instruction from the Owner.
