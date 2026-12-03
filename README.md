# RSI MetaForge Core

[![CI](https://github.com/sunghunkwag/rsi-metaforge-core/actions/workflows/ci.yml/badge.svg)](https://github.com/sunghunkwag/rsi-metaforge-core/actions/workflows/ci.yml)
[![RSI-6 tests](https://github.com/sunghunkwag/rsi-metaforge-core/actions/workflows/rsi6-tests.yml/badge.svg)](https://github.com/sunghunkwag/rsi-metaforge-core/actions/workflows/rsi6-tests.yml)

An experiment on **recursive improvement of a capability-acquisition mechanism**: one
learner enters every environment with the same code, modifies its own learning mechanism,
and keeps a modification only when it passes a gate on kinds of environment the search did
not see. The environments are published benchmark families from operations research and
prediction, fetched as data and scored against their published references. A third form, formal
proof, reads the Metamath database `set.mm` and decides every proof by the checking rule of its
language (development only, since 2026-11-28).

**Status: two registered tests show both halves of the hypothesis, for six generations of one mechanism, in one form; no domain-independent mechanism has shown them. In the heterogeneous families a modification written by a language model now passes a development gate on four kinds it was not shown; that it acquires more, and not only answers better, is shown on two of the four; the second half is untested there.** The chain of amendment 7, taken on unchanged for three more generations, is still better at its sixth than at its third on the same 1178 theorems (735 against 716 of 1178 at 20,000 units, 807 against 779 at 100,000), each generation not below the one before, and better than both controls matched in compute (amendment 8, recorded before its tests; below). That mechanism runs in the proof form and in no other environment of this package, so it is not the directive's domain-independent mechanism; two attempts to upgrade it (designs m and u) failed their rules; and the work is back in the heterogeneous families, with a language model as the proposer of modifications (process L, by the Owner's instructions 28 and 29). Its first generation is read: of three proposals written from one learner's record on five kinds, the one chosen on those kinds answers better than the incumbent on four kinds no proposer was shown (acquired score +0.030 on the deciding seeds and +0.028 on the confirmation seeds, 50 of 64 paired runs above, 0.89 of the CPU), and passes every clause of its plan; but the clause added to tell what is learned from a way of answering passes only by a defect found on reading it (with the baseline it should have had, the learned change is -0.016), so the first half is shown as better answers on unseen kinds and, as better acquisition, on two kinds of four. Nothing there is recursive yet, and nothing there is registered (below). In formal proof (the Metamath database `set.mm`), a search whose model's form is chosen from its own record, in generations that each reach further into a train part, made three models each better than the last on 1178 theorems no search had read — alternative axiom systems and set theory — at two budgets, and better than one generation given the chain's whole budget (amendment 7, recorded in the hash-chained ledger before those sections were opened; below). It is not a result on the reserves and sealed targets of the original registration; the mechanism's primitives and its way to spend are its designer's; nothing here is evidence about artificial general intelligence. One modification of the learner
has passed a registered gate on four categories no learner had run on (process d, generation
1; below). That is the first half of the hypothesis for one step, and it rests on one of the
four categories. A design built to exercise the second half, in which the improver is the
learner's own acquisition procedure (design s; below), did not show it in development, and
its tables show that no improver had a second step to find. A different learner, in the
prediction form (design t; below), shows the first half in development on kinds it was not
made on, and not the second: its space of programs has no second step either. A learner that
searches instead of constructing once (design v; below) acquires far more on some kinds, by
its designer's change and not its own, and shows the same: what a kind needs is found on the
kind, and what carries between kinds is known after one pass. The third form of the protocol,
formal proof, was built to ask whether depth exists anywhere in this package (below, "The proof
form"). In development it does: every theorem the search's own library gained over the axioms
rests on a chain of at least four of its own theorems, up to sixteen. The library then stops at a
gate of two theorems that the rest of the pool depends on (`impbi`, `biimp`), which the same
search finds when it spends more there; an acquisition that allocates its own budget by what it
is failing on gets through half of the gate at the same total budget. A search that learns from
its own accepted proofs (design w; below) gets through all of it: with a model of which relations
between a goal and a candidate its proofs used, its own library reaches 1016 of the pool's 1619
theorems at the same total budget, where the fixed order reached 103 and the same search with
nothing learned 156. What that model learned on one section carries to sections it never read,
which is the first half of the hypothesis in development, for one step. A second generation of
the model adds nothing, so the second half is not there. A search whose observers its own record
chooses, each generation going through the same three sections with its own library (design x;
below), reaches further with every model it is handed — 155, 235 and then 672 of 850 theorems,
through the gate in the third generation, where three times the compute with nothing learned
stays at 155 — and its second model is better than its first on sections none of them read, at
both test budgets. Its third model is not better than its second at the larger budget, and three
other improvers applied to the same record (designs y, z and k; below) do no better: one step of
the second half shows in development, a further step does not, and nothing of it is registered.
Five designs had read that pool's test part, so the proof form was extended to the typed language
of `set.mm` and design x moved, unchanged, to predicate calculus, on sections no design had read
(instruction 24; below). There **both halves hold in development, for three generations, at both
test budgets**: each model takes the next generation further into Tarski's system S2 (36, 75, 124
of 354 theorems, where three times the compute with nothing learned proves 37), and each model is
better than the last on the auxiliary axiom schemes and uniqueness, which none of them read (235,
277, 306 of 504 at 20,000 units; 271, 316, 333 at 100,000; the same search with nothing learned 71
and 122; one generation with the chain's whole compute 250 and 281). It is a development reading:
one domain, one run of each, matched in units and not in CPU. The Owner then moved the start of set
theory to development to check class variables (instruction 25), and a registered test was run on
the sections kept for it (amendment 7): on 1178 theorems no search had read, the same search with
nothing learned proves 186 and 309 at 20,000 and 100,000 units, the first model 596 and 679, the
second 679 and 757, the third **716 and 779**, and the model made with the chain's whole budget in
one generation 610 and 696. By the registered rules both halves hold at both budgets. Every
registered number is in the hash-chained ledger
[`rsi6/ledger/main.jsonl`](rsi6/ledger/main.jsonl); the full account, misses first, is
[`rsi6/RESULTS.md`](rsi6/RESULTS.md).

## The hypothesis

> A system that modifies its own capability-acquisition mechanism, and adopts only
> independently validated modifications, becomes better at acquiring capabilities in kinds
> of environment it has never met, at matched compute; and the modified mechanism is also
> better at producing the next modification.

It fails if the modified mechanism is not better on unseen kinds of environment, or is
better only by what extra compute, retained solutions, better uninformed search or chance
explain. The protocol is [`rsi6/RESEARCH_PLAN.md`](rsi6/RESEARCH_PLAN.md); the directive it
answers is recorded verbatim in [`rsi6/OWNER_DIRECTIVE.md`](rsi6/OWNER_DIRECTIVE.md).

## What has been measured

| Process | What could be modified | Outcome |
| --- | --- | --- |
| Rounds 1 and 2 (first design) | a version record of 38 fields written by the experimenter | 4 nominees (the learner's own and a random proposer's, in each round); none passed its gate |
| Round b1 (second design) | the same kind of record, redesigned | 2 nominees; none passed. At equal counted units the redesign acquired no more than the first design and cost 1.3 to 3.8 times the CPU |
| Process c (four techniques in turn) | the 38-field record | generation 1 adopted one version provisionally (7 fields; gate +0.0176 with lower bound +0.0066, confirmation +0.0035). Generation 2, from the adopted version: three nominees did not pass; the fourth has no registered gate yet, and computed outside the ledger it costs at least 2.6 times the incumbent's CPU where the rule allows 1.15. Stopped there; six generations are registered |
| Open design | the learner's representation and its learning principle, as programs of a small vector machine; in the recursive arm each accepted mechanism re-learns how the next candidates are generated | 152 discovery steps, 912 candidates, 18 confirmations, **0 accepted** in every arm. The recursion was never exercised |
| Relay (design r) | the discovery machinery, rebuilt at every acquisition from the learner's own record | development only. Its second development check is negative: on a category it had not met, the learner carrying the relay's memory acquired 0.0078 less than the learner carrying nothing (24 chains, 80% interval −0.0147 to −0.0010). Not registered, not run |
| Scan of generation 0 (development, 2026-11-22) | one field of the 38-field record at a time, every change measured on every category of the pool, the few it picks out measured again on new seeds | development only. The change the scan put first did not hold on new seeds. One did, twice, the second time fixed before the run: `model.batch` 4 → 2 adds +0.0246 to what is acquired over the nine categories (5 % point +0.0154) at 1.04 times the CPU, +0.0066 (5 % point +0.0009) with set covering, which carries most of it, left out, and is above zero on the three categories it was picked without. The statistic by which the continued process ranks candidates in its search (amendment 2: no category counts for more than +0.01) puts it at +0.0037; the registered gate, which decides an adoption, counts the plain mean. A candidate for a registered test, not a result: [`rsi6/results/dev_landscape_20261122/`](rsi6/results/dev_landscape_20261122/) |
| Design v (development, 2026-11-24, instruction 20) | a learner whose capability is a search (a greedy construction, then generic moves that share the units by what each gained); a way to search is six settings, 729 ways, all measured on the training problems of six kinds; three ways to carry something from kind to kind simulated on those tables | **it acquires more, and there is no second half.** Knapsack 0.918 against 0.840 for the first design at the registered budget (quadratic assignment 0.371 against 0.472: the generic way is the wrong one there). One setting decides, with opposite signs in two groups of kinds, so the way that is best on the other kinds is 0.081 worse than the generic way on a kind left out. A memory of ways keyed by what a problem looks like gains +0.004 on a kind left out; a memory made by a learner that started from memory is no better than one made by generation 0 again (+0.0005, standard error 0.0017). Settings of the acquiring race are worth what their trials buy and nothing carries over. [`rsi6/results/design_v_20261124/`](rsi6/results/design_v_20261124/) |
| Design t (development, 2026-11-24, instruction 20) | a different learner, in the prediction form: a capability is a few small programs, and a version is what the learner knows about its own programs (a library, a memory, and a model of them that it acquires itself); three ways of making a step from the learner's own runs, each with a chain made by the current version, by generation 0 and by a shuffled control; six kinds of prediction problem added; one kind left out in turn | **the first half shows in development, the second does not.** Knowledge made on three kinds raises what is acquired on the fourth (+0.044, +0.043, +0.008, +0.015 at a training budget of 12). A chain whose steps the current version makes ends below one whose steps generation 0 makes (unordered kinds, generation 3: 0.6585 against 0.6829). The modified learner models its own programs more accurately (rank correlation 0.57 to 0.63 becomes 0.68 to 0.74), and nothing follows: with library and memory equal, whose model it is changes what is acquired by +0.0014 on average. The space of programs is flat; one step holds what can be known about it. Nothing registered; compute matched in the learner's units, not yet in CPU. [`rsi6/results/design_t_20261124/`](rsi6/results/design_t_20261124/) |
| Design s (development, 2026-11-23 to 24, instruction 19) | one search procedure that is the learner's acquisition and, with the fields of the improving version, the improver of versions; two steps that adapt inside a search; all 324 mechanisms of its list measured on eight categories (36,864 runs), chains of self-modification run on those tables from every mechanism, read by rules fixed beforehand | **none of the three statistics holds.** On categories the chains did not read they end +0.0011 above their starts (0.005 was needed); a chain whose improver is the current version ends where one ends whose improver stayed the start (+0.0000); a uniformly drawn nominee does as well (+0.0002). Mechanisms that acquire more are not better improvers (rank correlation −0.28). With every table in hand, the best version chosen on seven categories is −0.0070 against the adopted version on the eighth: the list holds no second step. The registered stage was not run. [`rsi6/results/design_s_20261124/`](rsi6/results/design_s_20261124/) |
| After the adoption (development, 2026-11-23) | the same scan one step on, and the recursion question asked with the learner's own acquisition loop as the improver | no second step: of the five changes the scan around the adopted version picked out, none held on new seeds (largest mean +0.0015, 5 % point −0.0025), while settings that help one category hurt another. The recursion run gave no answer: no improver, changed or not, produced a next step. [`G1.md`](rsi6/results/dev_landscape_20261122/G1.md), [`rsi6/results/dev_recursion_20261122/`](rsi6/results/dev_recursion_20261122/) |
| Process d, generation 1 (amendment 6) | one field, `model.batch` 4 → 2, the change the scan left standing; put once through the registered gate against generation 0 on four categories no learner had run on, 32 seeds at the gate and 32 at the confirmation | **passed, narrowly.** Gate +0.0195 (10 % point +0.0135, CPU 1.04 times generation 0's); confirmation +0.0009. With both halves, quadratic 0-1 is up by 0.055, weighted tardiness by 0.005, project scheduling is flat and maximum clique is down by 0.018. Adopted as generation 1 of process d. Not recursion: as an improver the adopted learner is generation 0 exactly. [`rsi6/results/gate_d1_20261122/`](rsi6/results/gate_d1_20261122/) |
| The proof form: depth (development, 2026-11-28, instruction 21) | nothing: one search, three libraries (the axioms; the axioms and its own theorems; the axioms and the database's theorems), 200,000 units per theorem, the 1619 theorems of propositional calculus in `set.mm`, read by rules committed before the run | **depth, and a gate.** 59, 103 and 953 proved. Each of the 57 theorems the search's own library gained over the axioms rests on a chain of 4 to 16 of its own theorems. The library stops after the first section, at the definition of the biconditional: `impbi` and `biimp` are not found, and nearly every later theorem depends on them. All 1115 proofs accepted by the checker. [`rsi6/results/dev_proof_depth_20261128/`](rsi6/results/dev_proof_depth_20261128/) |
| The proof form: arms D and E (development, 2026-11-28) | how the search's units are spent, by a rule written before the run: what each theorem leaves of its allowance is banked and spent on the failures whose constructs are most blocked (D), or on the failure whose statement, assumed for a moment, lets most later failures through (E) | **half of the gate.** At B's total budget D proves 122 (B: 103): `impbi`, and 15 more theorems of the equivalence section; not `biimp`, because none of its 413 retries went past four times a first attempt. E's development check on the first two sections came out below D (109 against 122): its probes found `biimp` once and the investment stopped at half of the bank; E was not run on the full pool. [`rsi6/results/dev_proof_gate_20261128/`](rsi6/results/dev_proof_gate_20261128/), [`rsi6/results/dev_proof_leverage_20261128/`](rsi6/results/dev_proof_leverage_20261128/) |
| Design w, part 1: through the gate (development, 2026-11-29, instruction 22) | the order in which the search of the proof form tries its candidates, and what bounds it: six observers count, over the search's own accepted proofs, relations between a goal and a candidate (never a name); their consensus is a cost in bits, and the search is bounded by the cost of a proof; arm D's bank, with the retry going deeper on one failure; the same search with nothing learned as the control | **1016 of 1619, and the gate is passed.** B 103, D 122, the control 156; the prover of the form with the database's lemmas 953. `biimp` on its fourth retry (6.5 million units); after it 983 theorems fall to a first attempt at a median of 391 units, and the library is 67 of its own theorems deep. 248 of the 324 million units went to retries that proved nothing, and the run stops at a second gate (the deductions that chain biconditionals). Matched in units, not in CPU (2.6 times the prover's per unit). The first two sections were looked at while the design was written. Run again on GitHub-hosted runners with every proof written out: identical, and the checker alone accepts all 1016 proofs. [`rsi6/results/design_w_20261129/`](rsi6/results/design_w_20261129/) |
| Design w, part 2: the two halves (development, 2026-11-29) | which model the search carries: a generation searches the first section with the model it is handed and makes a model from its own proofs; each model is tested, frozen, on the 1417 theorems after that section (connectives it never saw), with the database's lemmas as the library, 20,000 units a theorem | **the first half holds in development, the second does not.** Nothing learned 528; the prover of the form 633; the first model 1077 (+549; 29 were needed). The model made by a search that used the first model: 1082 (+5; 15 were needed), and +7 over a model made with the same total budget in one generation. A better searcher makes more proofs to learn from, and six tables have no use for them. |
| Design x: generations that reach further (development, 2026-11-29, instruction 23) | the model of the search and its form: a conditional logit over observers (relations between a goal and a candidate, alone or in pairs; 95 in the grammar, none a name) that the improver adds one at a time by what raises the likelihood of held-out proofs of its own record; each generation goes through the first three sections (850 theorems) with its own library, arm D's allowance and the model it was handed, frozen, and makes the next model from what it reached; each model tested, frozen, on the 769 theorems from "Logical disjunction" on, arm C's library, at 20,000 and 100,000 units | **the reach compounds; the second half is not shown.** The generations prove 155, 235 and 672 of the 850 (the gate in the third); three times the allowance with nothing learned proves 155 and makes the same model as the first generation. Tests at 20,000 / 100,000 units: nothing learned 166 / 396, the first model 574 / 628 (first half +408 / +232), the second 586 / 648 (+12 / +20 over the first; 8 were needed), the third 596 / 645: at 100,000 units 3 below the second, where the plan asked that it not be below. [`rsi6/results/design_x_20261129/`](rsi6/results/design_x_20261129/) |
| Designs y, z and k: three improvers for the third step (development, 2026-11-29, instruction 23) | only design x's improver: judging observers by whether a model fitted on earlier sections of the record predicts a later one, and removing what does not carry (y); that rule only for sections the record has proved at least half of (z); the same with every section weighed alike (k) | **not shown by any.** Design y's second model proves fewer test theorems than the first (567 / 611 against 574 / 628): judged on 36 theorems of a section it barely reached, its improver removed the observers that carried best. Designs z and k keep design x's first two models and make other third models from design x's third record: 591 / 646 and 584 / 642 against the second model's 586 / 648 (design x's own: 596 / 645). Every third model makes the common proofs cheaper and loses a few of the hardest theorems of the furthest sections at 100,000 units. [`rsi6/results/design_z_20261129/`](rsi6/results/design_z_20261129/) |
| Design x in predicate calculus (development, 2026-11-30, instruction 24) | design x unchanged, in the typed language of `set.mm` (setvar and class variables, distinct-variable conditions): generations through Tarski's system S2 (354 theorems) with their own library and the pool's statements; each model tested, frozen, on the auxiliary axiom schemes and uniqueness (504 theorems no design had read), at 20,000 and 100,000 units | **both halves hold in development, at both budgets.** Train reach 36, 75, 124 (three times the compute with nothing learned: 37). Tests at 20,000 / 100,000 units: nothing learned 71 / 122; first model 235 / 271 (first half +164 / +149); second 277 / 316 (+42 / +45); third 306 / 333 (+29 / +17 over the second, +56 / +52 over the model made with the chain's whole compute in one generation). Every proof accepted by the checker; none uses a kept assertion. Matched in units, not in CPU; the bank's retries prove nothing; the kernel refuses many proofs the typed search finds before it accepts one. [`rsi6/results/design_p_20261129/`](rsi6/results/design_p_20261129/) |
| **Amendment 7: registered test in the proof form (2026-11-30, instructions 24 and 25)** | design x's four models from predicate calculus, frozen by the digests of their states, and the same search with nothing learned, on 1178 theorems of `set.mm` no search had read (alternative axiom systems of propositional and predicate logic, 203; set theory from class abstractions to proper substitution, 975), one attempt each with every earlier statement as library, at 20,000 and 100,000 units; registered in the ledger before the sections were opened | **both halves hold at both budgets.** Nothing learned 186 / 309; first model 596 / 679 (first half +410 / +370; 24 needed); second 679 / 757 (+83 / +78 over the first; 12 needed); third 716 / 779 (+37 / +22 over the second); the model made with the chain's whole budget in one generation 610 / 696 (the third +106 / +83 over it). Every proof checked again by the kernel alone before the counts were written to the ledger. One mechanism, one form; matched in units, not in CPU. [`rsi6/results/registered_proof_7_20261130/`](rsi6/results/registered_proof_7_20261130/) |
| **Amendment 8: the further generations, registered** (2026-12-01, instructions 26 and 27) | whether the chain of amendment 7 goes on improving: generations 4, 5 and 6, unchanged, from M3; controls matched in compute (R: one generation handed M3 with three times the allowance; Q6: nothing learned with six times the allowance, which makes the first generation's very model, so its test is T1); amendment 7's test on its 1178 theorems, recorded in the ledger before any test was run; no section opened | **by the registered rules the second half extends to six generations, at both budgets.** Proved of 1178 at 20,000 / 100,000 units: T3 716 / 779, T4 724 / 789, T5 725 / 801, T6 735 / 807; TR 722 / 785; TQ6 596 / 679. The sixth is above the third by 19 / 28 (needed 12), above R by 13 / 22 (needed 12: one theorem to spare at the lower budget), above Q6 by 139 / 128; one step is +1. The steps are a fifth of amendment 7's (+83, +37 then; +8, +1, +10 now at 20,000). In development, on 504 theorems, the same rules hold at 20,000 units and fail at 100,000 (the fourth is 4 below the third). Train reach 152, 184, 195 of 354. Every proof checked again by the kernel. One mechanism in one form: not a domain-independent mechanism. [`rsi6/results/registered_proof_8_20261201/`](rsi6/results/registered_proof_8_20261201/), [`rsi6/results/generations_20261201/`](rsi6/results/generations_20261201/) |
| Design m: a train part that moves on (development, 2026-12-01, instruction 27) | what a chain learns from and when: design x's search, model and improver, unchanged, in a chain that goes through the four development sections once, in the database's order (1015 theorems), and makes its model again after every 50 theorems from every proof it holds; measured by what it proves at first sight (one attempt of 20,000 units, every earlier statement as library), against its own model frozen after the first section and against a chain whose search uses nothing it learned | **the first half and the second half hold in development, and going on does not help.** First sight on the auxiliary schemes, uniqueness and the start of set theory: 274 / 66 / 124 (nothing learned 59 / 12 / 36; the control 231 / 62 / 119). The chain's own model frozen after its first section: 67 on uniqueness (the walking chain 66) and 120 at the start of set theory (124; sign test 0.06): 763 proofs made the model no better than 291 did. Beside the rules: with 17 million units in all the walk is above design p's third model (106 million on one section) on all three sections, by 26, 8 and 2; it has every earlier statement as library and no retries. All 2925 proofs accepted by the checker. [`rsi6/results/design_m_20261201/`](rsi6/results/design_m_20261201/) |
| Design u: a chain that remembers what its proofs used (development, 2026-12-01, instruction 27) | what the model can hold: design m's walk with one more candidate primitive, in how many of the chain's own proofs so far a statement was a step (a grammar of 110 observers); design x and the typed search run as second instances, the registered ones untouched | **two of its four rules fail: going on still does not help, and the memory does not help.** First sight on the three later sections 275 / 68 / 128 (design m 274 / 66 / 124; the chain's own model frozen after its first section 67 on uniqueness and 124 at the start of set theory). The memory was used (nine of the last model's 37 observers hold it; 704 statements, led by `bitri`, `syl`, `ax-mp`) and the search proves about the same theorems. The first half holds, and the second half holds more clearly than in design m (+44, +9, +7 over a chain whose search uses nothing it learned, each passing a sign test, for a quarter of the units). All 2983 proofs accepted by the checker. [`rsi6/results/design_u_20261201/`](rsi6/results/design_u_20261201/) |
| Process L, generation 1: a language model proposes the learner's code (development, 2026-12-01 to 03, instructions 28 and 29) | the learner's code itself, by three sub-agents of the working session that are handed the interface, the incumbent's source, its record on five train kinds and a brief, and nothing else; and the brief and tools each leaves for the next improver. An audit (automatic and by hand) before any score; adoption only by process d's gate on four kinds no proposer is shown, with a clause for the untrained score and, added before the gate was looked at, a clause and a control for what is learned as against a way of answering | **the nominee passes every clause of the plan and is adopted by its rule; the clause that was to show better acquisition is not robust.** On partitioning, quadratic 0-1, project scheduling and maximum clique: acquired score +0.030 (10% point +0.023; +0.028 on the confirmation seeds), every kind up on both sets of seeds, above the incumbent in 50 of 64 paired runs, 0.89 of the CPU, half the units of acquisition, no error. All three proposals had left the untrained answer to the incumbent's code, so the gain held a way of answering beside what was learned: a control (the nominee's way of answering with nothing learned) puts the learned change at +0.025 as the clause was written, carried by one kind on which the control answers far worse than the untrained answer, and at -0.016 with the better of the two subtracted (computed after the look). By kind, the modification learns more on partitioning and project scheduling; on maximum clique and quadratic 0-1 its improvement is further constructions that need nothing learned. On the five train kinds the three proposals changed the acquired score by +0.032, +0.025 and +0.006 from the same brief. The gate holds no prediction kind (the sets changed places when a publisher stopped answering); one hidden name leaked to the proposers through the audit; the proposer is a model that knows these benchmark families. The second half is not tested. [`rsi6/results/process_l_20261201/`](rsi6/results/process_l_20261201/) |

Not run yet: the external gate of process c, the recursion check, and the test on the
sealed target categories that decides the hypothesis. No learner has run on the two reserves
or the four sealed targets.

What limits the result, as measured (details in `rsi6/RESULTS.md`):

* Modifications found on one set of categories did not carry over to new ones. Every
  nominee the learner found by following its own measurements lost on the gate categories;
  the two that came closest were single-field changes proposed at random.
* In the open design almost every edit of a program made the learner worse (mean effect
  -0.018 against a one-seed noise of 0.009), and the few that looked better on the
  discovery seeds were not better on fresh seeds (+0.0080 against +0.0000).
* The versions of the first three processes are points of a closed list. The improver
  chooses among values; it cannot write a mechanism that is not on the list.
* Where the first design stands, what it acquires is bounded by what the weights of its
  policy can express, not by its search: 16 times the training budget adds about 0.02 where
  it was tried, and of 324 search mechanisms measured in full none beats the adopted version
  on a category it was not chosen on. A second step, and with it any recursion, needs a
  learner that can acquire more, not a better search for the same weights.
* Design t can acquire more, in the prediction form, and its knowledge carries to a kind it
  was not made on. But its programs are a flat space: the best program of one stage is as good
  as the best of three, a hundred random draws find what carries over, and a better improver
  has nothing further to find. Recursion needs a space in which one finding makes the next
  findable.
* Apart from the proof form, every environment is an assignment problem or a prediction
  problem in one generic form. Nothing is claimed about software, planning or judgement: they are
  not in the experiment.
* In the proof form, what an acquisition has to learn first is how to get through a gate: a few
  theorems that everything after them depends on, which the search finds only where it spends
  more. Design w gets through the first one because its search is cheaper, not because it knows
  where to spend: the rule that chooses a retry is still its designer's, it put three quarters
  of the units into failures that no budget opened, and it stops at the next gate.
* Design w's model is one step deep. Six tables of ratios hold after one section what they can
  hold, and a model made from a better searcher's proofs is no better. Its relations, its
  constants and the way they are combined are its designer's; what the system makes is the
  counts. A second step needs the set of observers, or the way units are spent, to be something
  the system changes from its own record.
* Design x's observers are chosen by its own record, and the reach of its generations compounds;
  but its improver judges an observer on folds of theorems from the same sections, so it keeps
  observers that help inside a section and not across sections, and cannot drop one it inherited.
  Its third model, made from three times the second's proofs, is no better on sections none of
  them read at the larger budget, and neither are the third models of three other improvers made
  from the same record (designs y, z, k). The third generation's record is mostly easy proofs of
  one section; what a third step would need is the hardest proofs of new kinds, which that record
  hardly holds. Between two models of similar quality the test's count at one budget moves by tens
  of theorems, more than the 1% the plan asks of a step, and how sharp a model should be depends on
  the budget it is searched with, which no improver here chooses. The primitives and the grammar
  are its designer's.
* In predicate calculus the same mechanism makes three steps, but the bank there spends half of
  every generation's units on retries that prove nothing, a unit with a model costs about ten times
  one without, and the typed search's own check of distinct-variable conditions is incomplete (the
  kernel refuses thousands of its proofs before it accepts one). Its train part was 35% covered
  after three generations; how far the steps go on is not measured.

## The learner and its interface

The learner (`rsi6/learner/`) sees no environment by name. The kernel
(`rsi6/kernel/problem.py`) presents every instance in one of two generic forms: an
*assignment* problem (variables take options; the published objective and constraints appear
as term groups with exact incremental totals) or a *prediction* problem (observed entities
with targets, query entities to predict). Entity order and labels are permuted on every run.
Compute is enforced in counted work units and measured in CPU-seconds. No code of the
experiment calls a language model or executes third-party code.

A third form, *proof* (`rsi6/kernel/metamath.py`), presents a theorem of `set.mm` with its
hypotheses and a library of earlier statements, never their proofs; an answer is a proof, and it
counts only if the checking rule of the Metamath language accepts it.

Three numbers are measured on fresh instances, never on training ones: *untrained* (the
learner's uninformed behaviour), *acquired* (after acquisition) and *gain* (the difference).

## Environments

Adapters exist for 19 published benchmark families. Data are not committed: `rsi6/fetch.py`
downloads each file from its publisher and pins it by SHA-256 in
[`rsi6/environments/manifests/`](rsi6/environments/manifests/).

| Role | Categories | Source |
| --- | --- | --- |
| source | bin packing, job shop, forecasting | OR-Library, JSPLIB, M4 |
| adoption sets 1 to 3 (used once as gates, then joined the pool) | quadratic assignment, p-median; multidimensional knapsack, regression; set covering, graph partitioning | QAPLIB, OR-Library, SRSD-Feynman, DIMACS |
| targets (sealed; no learner has run on them) | satisfiability, vehicle routing, facility location, generalised assignment | SATLIB, CVRPLIB, OR-Library |
| reserves (external gate of process c; no learner has run on them) | travelling salesman, graph colouring | TSPLIB, DIMACS |
| adoption set 5 (held out until 2026-11-22, used once as the gate of process d, then joined the pool) | weighted tardiness, quadratic 0-1, project scheduling, maximum clique | OR-Library, Biq Mac, PSPLIB, DIMACS |
| the proof form (development only; no role drawn) | the propositional calculus of `set.mm`: 1620 theorems before "Other axiomatizations related to classical propositional calculus"; the rest of the database is unread by any search | Metamath `set.mm` (CC0), pinned by commit and SHA-256 |

Learner runs recorded so far: 9,630: 9,118 on the nine source and adoption categories of
the first processes and 512 at the gate of process d.

## Reproduce

Python 3.13 and NumPy; nothing else.

```bash
pip install numpy
export PYTHONPATH=$PWD OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1

python -m rsi6.tests.test_kernel         # kernel, adapters and the learner's contract (fetches the data)
python -m rsi6.tests.test_fresh          # the adapter checks on the fresh categories
python -m rsi6.tests.test_design_q
python -m rsi6.tests.test_design_r
python -m rsi6.tests.test_relay
python -m rsi6.tests.test_design_s       # design s: the learner, its list of mechanisms, chains on tables
python -m rsi6.tests.test_design_t       # design t: programs, versions, acquisition, the model of its own programs
python -m rsi6.tests.test_design_v       # design v: ways to search, the search inside its meter, the learner
python -m rsi6.tests.test_proof          # the proof form: reader, checker, search (fetches set.mm)
python -m rsi6.tests.test_design_w       # design w: shapes, the observers' counts, the search they bound
python -m rsi6.tests.test_design_x       # design x: primitives, the conditional logit, the observers its improver chooses, the search
python -m rsi6.tests.test_design_y       # designs y, z, k: improvers that judge observers across the sections of their record (test_design_z, test_design_k)
python -m rsi6.tests.test_typed          # the typed search: predicate calculus of set.mm, distinct variables, the checker on every development proof

python -m rsi6.experiments.report        # every number of the rounds, from the ledger
python -m rsi6.experiments.replay        # every search again, from the ledger alone
python -m rsi6.open.report               # every number of the open experiment
python -m rsi6.open.diagnose --ledger rsi6/ledger/main.jsonl   # what limited its discovery

python -m rsi6.experiments.dev_proof_depth --arm B --out B.json   # one arm of the proof form's depth measurement (A, B, C)
python -m rsi6.experiments.read_proof_depth A.json B.json C.json  # its reading, by the rules of its plan
python -m rsi6.experiments.dev_proof_gate --out D.json            # arm D
python -m rsi6.experiments.dev_proof_w bank --model observers --out WD.json --proofs WD-proofs.json   # design w, part 1 (about 70 minutes)
python -m rsi6.experiments.check_proofs_w WD-proofs.json          # its proofs through the kernel's checker alone, no search
python -m rsi6.experiments.dev_proof_w_gen train --out chain.json # design w, part 2: the generations
python -m rsi6.experiments.dev_proof_x train --out x-chain.json --proofs x-chain-proofs.json   # design x: three generations (about two hours)
python -m rsi6.experiments.dev_proof_x control --out x-control.json                            # its control: three times the allowance, nothing learned
python -m rsi6.experiments.dev_proof_x test --chain x-chain.json --key M2 --budget 20000 --out t2.json   # one model on the test part
python -m rsi6.experiments.read_proof_x  # the reading, from rsi6/runs/dev-proof-x-*.json
python -m rsi6.experiments.dev_proof_z train --out z-chain.json   # designs y, z, k: design x's chain with another improver (dev_proof_y, dev_proof_k likewise)
python -m rsi6.experiments.read_proof_z  # their readings (read_proof_y, read_proof_k likewise)
python -m rsi6.experiments.dev_proof_p train --out p-chain.json --proofs p-chain-proofs.json   # design x in predicate calculus: three generations (about four hours)
python -m rsi6.experiments.dev_proof_p test --chain p-chain.json --key M2 --budget 20000 --out t2.json   # one model on the test part
python -m rsi6.experiments.read_proof_p  # the reading, from rsi6/runs/dev-proof-p-*.json
python -m rsi6.experiments.test_proof_registered run --test T3 --budget 20000 --part 0 --out out/T3-20000-0.json   # amendment 7: one half of one registered test (refuses to run unless the ledger holds the amendment)
python -m rsi6.experiments.test_proof_registered record --dir out   # every output checked again by the kernel; counts and reading to the ledger
```

## Layout

```
rsi6/
  OWNER_DIRECTIVE.md   the research directive and every later instruction, verbatim
  RESEARCH_PLAN.md     the protocol
  RESULTS.md           what was measured, misses first
  kernel/              problem forms, environment contract, measured runs, ledger, role locks; the proof form's reader and checker (metamath.py)
  learner/             the learner: first and second design, the open design (o), designs q, r and s; design t (prediction form); design v (a learner that searches); the search of the proof form (prover.py); design w, that search with a model of its own proofs (design_w.py); design x, observers its improver chooses (design_x.py); designs y, z and k, other improvers for it (design_y.py, design_z.py, design_k.py); the search in the typed language of set.mm (typed.py)
  meta/                the space of versions and the rounds of self-modification; chains of design s on tables of measured runs; the improver of design t
  experiments/         drivers of the registered rounds, process c, external gate, recursion check, target test; development tables (design s, design v); the proof form's depth measurement and arms D and E; design w's runs, generations, reading and proof checker; design x's generations, tests and reading; the drivers and readers of designs y, z and k; the sections of instruction 24 and design x in predicate calculus (pred_sections.py, dev_proof_p.py); the registered proof test of amendment 7 (test_proof_registered.py)
  open/                discovery of mechanisms for the open design; the relay driver and report
  environments/        adapters and data manifests of the 19 benchmark families, and of six kinds of prediction problem added for design t
  registry/            registrations, amendments, roles, corrections (written before the runs they govern)
  runs/                plans for long runs on GitHub-hosted runners (.github/workflows/rsi6-runs.yml)
  ledger/main.jsonl    append-only, hash-chained record of every run and decision
  results/             reports printed from the ledger, development records, the check on a second machine
  audit/               records of independent reviews and audits
  tests/
docs/                  governance records: work orders, a draft amendment, the outer-loop ledger
OUTER_LOOP_CONSTITUTION.md
```

## What is not claimed

* One registered test (amendment 7) shows both halves of the hypothesis for three generations of
  one mechanism in formal proof. That is not recursive self-improvement without bound, it is not a
  result on the reserves and sealed targets of the original registration, and the mechanism's
  primitives, grammar of observers and way to spend are its designer's: what the system changes is
  which observers its model has and their weights, from its own record.
* An adoption inside process c is provisional and is not evidence of improvement on unseen
  categories; that is decided once, on the reserves and the sealed targets.
* The thresholds are operating points chosen before the runs, not external facts.
* The proof form's results are development readings on one pool of one database, one run of
  each arm. Design w learns there from its own proofs; it does not rewrite its own mechanism, a
  second generation of its model adds nothing, and two of the pool's sections were looked at
  while it was written. Design x's improver chooses the form of its model from its own record;
  its generations reach further each time, and the plan's second half is not shown, by it or by
  three other improvers. The test part had been read by earlier development runs, five designs
  read it in all, and two of them reused models chosen knowing their tests. In predicate calculus
  the test part was fresh, and the reading is still development.
* Nothing here is evidence about artificial general intelligence.

## Governance

The repository is run under [`OUTER_LOOP_CONSTITUTION.md`](OUTER_LOOP_CONSTITUTION.md):
work orders are approved by the Owner, predictions are registered before final runs, and
misses are scored, not reinterpreted. The constitution and its two earliest drafts
(`docs/amendments/A1_learned_proposal_layer.md`,
`docs/work_orders/WO-1_phase_r_learned_proposal_layer.md`) were written for the earlier
runtime and still refer to it; they are kept unchanged because only the Owner amends them.

## Earlier work

Until 2026-11-22 this repository also held the earlier program-synthesis line of the
project: a stack-VM runtime on integer-list tasks (`rsi_levels_metaforge_unified.py`,
Phases 0 to P) and the packages RSI-2, RSI-3 and RSI-5 on DreamCoder's list tasks. They were
removed from the tree by the Owner's instruction of that date
(`rsi6/OWNER_DIRECTIVE.md`, instruction 15) so that the repository is about one question.
Nothing was rewritten: the complete earlier tree, with its results and its negative
findings, stays in the history.

* [`c4f0a86`](https://github.com/sunghunkwag/rsi-metaforge-core/tree/c4f0a8627a1c9f37dd3aa6291b0eee0c78648210):
  the unified runtime, `EVIDENCE.md`, the Phase 0 to P records under `docs/`, RSI-2 and the
  first two studies of RSI-3.
* [`572100d`](https://github.com/sunghunkwag/rsi-metaforge-core/tree/572100d05234b5d48f4ce01b34c28a87bc8ad0d0): the same, with
  the later studies of RSI-3, RSI-5 and the exploratory loops.

## Support

See [FUNDING.md](FUNDING.md).

---

<sub>Intelligence Research Project. A research artifact: results, terminology and
implementation are experimental and subject to revision.</sub>
