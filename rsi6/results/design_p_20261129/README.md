# Design x in predicate calculus: the account (2026-11-30)

Development only. The plan (committed and pushed before the runs, commit `7fe945c`, on 2026-11-30
at 00:28 UTC; the directory carries the date the work began) is `PLAN.md`; the reader
(`rsi6/experiments/read_proof_p.py`, committed with it) wrote `reading.json`. Records:
`rsi6/runs/dev-proof-p-*.json`. One run of each, one machine with two cores.

**By the plan's reading, both halves of the hypothesis hold in development, at both test budgets,
on sections no design had read before instruction 24.** Every proof was accepted by the checker
and every generation spent within its allowance.

## The generations

Each goes through the 354 theorems of Tarski's system S2 with the model it was handed, frozen, by
design x's bank (100,000 units a theorem, a first attempt of 50,000), its library the propositional
pool's statements, the axioms as they come, and what it proved itself.

| generation | searched with | proved of 354 | units | CPU s | events | observers of the model it made |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | nothing learned | 36 | 33.3 M | 2106 | 52 | 12 |
| 2 | M1 | 75 | 33.3 M | 4586 | 156 | 18 |
| 3 | M2 | **124** | 33.3 M | 5008 | 312 | 24 |
| Q | nothing learned, three times the allowance | 37 | 98.3 M | 6912 | 54 | 12 |

Each generation proves every theorem the one before it proved and more (39, then 49). Every proof
of the chain came from a first attempt; the retries, half of each generation's units, proved
nothing. Three times the allowance with nothing learned proves one theorem more than generation 1,
on a retry. The search found and the kernel refused 15,832 proofs in generation 2 and 11,151 in
generation 3 before the ones it accepted (distinct-variable conditions on what the search had
filled in); a refused proof costs CPU and no units.

## The tests

Each model frozen, one attempt per theorem of the 504 of the auxiliary axiom schemes (379) and
uniqueness (125), every earlier statement except the kept section's as library.

| model | 20,000 units | auxiliary | uniqueness | 100,000 units | auxiliary | uniqueness |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T0, nothing learned | 71 | 59 | 12 | 122 | 98 | 24 |
| T1 (M1) | 235 | 189 | 46 | 271 | 219 | 52 |
| T2 (M2) | 277 | 226 | 51 | 316 | 256 | 60 |
| T3 (M3) | **306** | 248 | 58 | **333** | 265 | 68 |
| TQ (MQ) | 250 | 202 | 48 | 281 | 228 | 53 |

## The reading

| | 20,000 units | 100,000 units | needed |
| --- | --- | --- | --- |
| First half: T1 − T0 (gained / lost) | +164 (168 / 4) | +149 (149 / 0) | 11, more gained |
| Second half: T2 − T1 | +42 (48 / 6) | +45 (51 / 6) | 6, more gained |
| T3 − T2 | +29 (33 / 4) | +17 (21 / 4) | not below 0 |
| T3 − TQ | +56 (62 / 6) | +52 (58 / 6) | 6, more gained |

* **First half: holds.** What the model learned from 36 proofs of S2 raises what the same search
  proves on two sections it never read by 164 and 149 theorems.
* **Second half: holds.** The model made by a search that used the first model is better than the
  first, and the model made by a search that used the second is better again, at both budgets, in
  both test sections; the third is better than the model made by one generation with the chain's
  whole train budget by 56 and 52. On the test theorems both prove, the third model needs fewer
  units than the second (median 135 against 213 at 20,000 units, 184 against 304 at 100,000).
* The steps are larger than in the propositional pool (there +12 and +20, then nothing), and larger
  than the differences seen there between two models of similar quality.

## What missed, and what the reading does not settle

* **Development, not registered.** The plan was fixed before the runs and the test part was not
  touched before them, but nothing here is in the ledger. What would decide is a registered test on
  the sections kept for it, which the Owner decides.
* **Matched in units, not in CPU.** A unit of the search with a model costs about ten times one with
  nothing learned in the deep tests (2588 CPU seconds for T3's 18.9 million units at 100,000 units a
  theorem; 557 for T0's 41 million). The comparisons of the second half are between models of the
  same form, whose CPU per test is close (2588 to 3012 seconds at 100,000 units).
* **The bank's retries prove nothing here,** and half of every generation's units go to them; the
  rule is design x's, unchanged.
* **The kernel refuses many proofs** the typed search finds (distinct-variable conditions on filled
  variables): the search's own check of those conditions is incomplete. Only accepted proofs count.
* **One change after the plan:** the first control run was stopped by the machine for memory; the
  search's memo was bounded (`learner/typed.py`, `CACHE_MAX`), which changes nothing it computes,
  and the chain and the control were run again from the start with it. The two tests of the model
  with nothing learned had run with the earlier code; one of them run again with the bound is
  identical row for row.
* The allowance per theorem is half of design x's, set in the plan for the CPU a unit costs here.
* Every proof is in `proofs_chain.json` and `proofs_control.json`; the checker alone accepts all of
  them (36, 75, 124 and 37), none uses a development theorem its generation had not proved earlier,
  and none uses an assertion of the kept sections.
* One run of each; the search and the improver are deterministic.

## What the reading says and does not say

In development, on sections of `set.mm` no design had read: a search whose model's form its own
record chooses, in generations that each go as far into their train part as the model they were
handed allows, makes three models each better than the last on sections none of them read, at two
budgets, and better than one generation given the chain's whole compute. That is both halves of
the README's hypothesis in development, for three generations, in one domain. It is not a
registered result, it is not recursive self-improvement without bound, and nothing in it is
evidence about artificial general intelligence.
