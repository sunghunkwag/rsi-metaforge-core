# Design w in the proof form: result (2026-11-29)

Development only. The design is `DESIGN.md`; the plan, committed and pushed before the runs it
reads, is `PLAN.md`. The numbers are read from the run records by
`python -m rsi6.experiments.read_proof_w` into `reading_part1.json` and `reading_part2.json`;
the records are `rsi6/runs/dev-proof-w-*.json`. Every run is one run on one machine, made with
the code of commit `fd92749`, the commit that holds the plan. The option that writes proofs out
(`--proofs`) and the reading script were added after the runs; the option does not change a
search (the first 215 theorems come out identical, unit for unit).

## What missed, and what does not count

* **The second half did not hold** (part 2). A model made from an improved generation's proofs
  acquires five theorems more than the first model on 1417, where fifteen were needed, and seven
  more than a model made with the same total budget in one generation. As the plan said
  beforehand: one step holds what this model can know.
* **The way to spend sank most of the budget.** In the main run 248 million of 324 million units
  went to retries that did not prove their theorem: four failures took 34 million each. The four
  retries that did prove one used 7 million. The rule that chooses a retry is this package's
  designer's, and it is not a good one.
* **The first two sections were development.** The design was written looking at the first 215
  theorems and checked on the first 392, and the gate is among them. What is new in part 1 is
  what comes after the first two sections.
* **Units are matched, CPU is not.** On this machine a unit of design w's search costs 12.6
  microseconds, a unit of the same search with nothing learned 8.7, and a unit of the prover of
  the form 4.8.
* **The first sketch missed** (`DESIGN.md`): observers keyed by names made the search worse than
  no model.
* The proofs of the main runs are not in their records. Each was accepted by the kernel's checker
  when it was found, and no proof uses a theorem the run had not proved earlier in the database
  (checked from the records). The first two sections, with the gate, were run a second time with
  every proof written out (`proofs_first_two_sections.json`; record
  `rsi6/runs/dev-proof-w-bank-observers-392-again.json`): the same 302 theorems, the same units
  on every first attempt and the same 21 retries as the main run, and
  `python -m rsi6.experiments.check_proofs_w` accepts all 302 proofs with the checker alone, none
  using a theorem that is not in the file or not earlier. The whole pool was run again the same
  way on GitHub-hosted runners (`rsi6/runs/dev-proof-w-repeat.json`; `hosted_repeat.json`): both
  arms are identical to the runs here, every row, every retry and, for WD, the model it ends with;
  the checker alone accepts all 1016 proofs of WD and all 156 of the arm with nothing learned
  (`proofs_whole_pool_WD.json`, `proofs_whole_pool_W0D.json`), none using a theorem that is not in
  its file or not earlier.
* Nothing here is a registered result, and nothing bears on the hypothesis of the README beyond
  what part 2 says in development.

## Part 1. Through the gate, at arm D's total

Every theorem brings 200,000 units; first attempts have 100,000; arm D's bank and retries, with
the choice of the retry changed as the plan says. 1619 readable theorems.

| | B | D | W0D: nothing learned | **WD: observers** | C: the database's lemmas |
| --- | ---: | ---: | ---: | ---: | ---: |
| implication and negation (202) | 98 | 103 | 153 | **195** | 167 |
| logical equivalence (190) | 4 | 19 | 2 | **107** | 109 |
| conjunction (458) | 0 | 0 | 0 | **346** | 242 |
| disjunction (106) | 0 | 0 | 0 | **71** | 76 |
| mixed connectives (110) | 0 | 0 | 0 | **16** | 51 |
| every later section (553) | 1 | 0 | 1 | **281** | 308 |
| **proved, whole pool (1619)** | 103 | 122 | 156 | **1016** | 953 |
| units spent (million) | 304.2 | 323.6 | 323.8 | 323.1 | 147.5 |
| CPU seconds, this machine | | | 2811 | 4056 | |

B, D and C are from their records (`rsi6/runs/dev-proof-depth-{B,C}.json`,
`rsi6/runs/dev-proof-gate-D.json`), run on another machine; C is the prover of the form with every
earlier theorem of the database as its library, one attempt at 200,000 units.

* **Validity: holds.** Every proof accepted by the checker (0 rejected in each arm); the total
  spent within the allowance.
* **The gate: holds for WD.** `impbi` on a retry at 400,000 units (126,955 used). `biimp` on its
  fourth retry: 400,000, 1.6 million and 6.4 million failed; with 25.6 million it was found at
  6,546,817. In all its retries took 14.9 million units, 4.6% of the allowance. W0D proves
  neither: it spent 34.0 million on `impbi` in four retries and did not find it.
* **What the gate opens: holds for WD.** 816 theorems after the first section that B does not
  prove; 100 were needed. W0D: 1.
* **What is learned: holds.** WD proves 860 theorems more than W0D with the same search, the
  same way to spend and the same units, and loses none; 81 were needed.

What happened after the gate. Of the 1016, 983 were proved on a first attempt, 29 on the one
further attempt after a retry had opened something, and 4 by a retry. A first attempt that
succeeded took 391 units at the median; all of them together took 3.3 million. Once `biimp` was in
the library, the sections after it were open to a search that costs a few hundred units a
theorem: the gate was the obstacle, as the depth measurement said.

The library is deep. Every proof uses only theorems the run proved earlier; 11 theorems are
proved from the axioms alone; the longest chain of the run's own theorems behind one proof has
67 links (`simp-11l`), the median 42. Arm B's longest was 16.

With its own library the run proves more of the pool than the prover of the form does with the
database's lemmas (1016 against 953), and 231 theorems C proves it does not.

Where it stops. In the equivalence section 83 theorems stay unproved: `pm5.74` and its
variants, and the deductions that chain biconditionals (`bitrd`, `bitr2d`, `bitr3d`, `bitr4d`
and those built on them). Nothing found them at 6.4 or 25.6 million units. Mixed connectives,
which lean on them, stay almost closed (16 of 110). They are the next gate, and the rule sank
the bank into four of them instead of finding out which one the others need.

The retries, by what they asked for: 75 at 400,000 units, 25 at 1.6 million, 12 at 6.4 million,
5 at 25.6 million. Four proved a theorem (`impbi`, `biimp`, `norbi`, `orim1i`). `pm5.74`,
`pm5.74i`, `pm5.74ri` and `dfifp2` took 34.0 million each and were not proved.

**The changed choice alone** (D2: the prover of the form unchanged, the same way to spend, the
first two sections): 130 and 26, against D's 103 and 19. It proves `impbi` and not `biimp`,
whose one retry above 400,000 units had 1.6 million; it spent 77.0 of its 78.4 million units. The
changed choice helps the prover of the form and does not get it through the gate.

## Part 2. Does what the model learns carry, and does it compound?

Train part: the first section (202 theorems). A generation searches it with the model it is
handed, frozen, at 50,000 units a theorem, and makes a model from its own proofs.

| on the train part | searches with | proved of 202 | units (million) | events |
| --- | --- | ---: | ---: | ---: |
| generation 1, makes M1 | nothing learned | 138 | 3.42 | 265 |
| generation 2, makes M2 | M1 | 192 | 0.81 | 387 |
| generation 3, makes M3 | M2 | 192 | 0.75 | 387 |
| control Q, makes MQ | nothing learned, 150,000 units | 173 | 5.73 | 342 |

Test part: the 1417 readable theorems after the first section, none of whose connectives the
train part contains. A frozen model, one attempt at 20,000 units, the library of arm C.

| on the test part | proved of 1417 | units (million) | CPU seconds |
| --- | ---: | ---: | ---: |
| T0: nothing learned | 528 | 22.5 | 191 |
| Tdepth: the prover of the form (reference) | 633 | 18.2 | 93 |
| **T1: M1** | **1077** | 8.8 | 140 |
| T2: M2 | 1082 | 8.6 | 144 |
| T3: M3 | 1083 | 8.6 | 147 |
| TQ: MQ | 1076 | 8.8 | 151 |

* **Validity: holds.** Every proof accepted.
* **First half (development): holds.** T1 proves 549 test theorems more than T0 (550 gained, 1
  lost; 29 were needed). It also proves 444 more than the prover of the form with the same
  library and units (463 gained, 19 lost), in 1.5 times its CPU. A model made from 265 events in
  a section that has implication and negation only raises what the search acquires in sections
  about the biconditional, conjunction, disjunction and everything after, at the same units.
* **Second half (development): does not hold.** T2 proves 5 more than T1 (11 gained, 6 lost; 15
  were needed). T3 is 1 above T2. T3 proves 7 more than TQ (20 gained, 13 lost; 15 were needed).

What the plan expected and what came. It expected the first half by a wide margin and no second
half: both came. It expected M2's ratios to be close to M1's: they are not (the largest
difference between a ratio of M1 and of M2 is 2.30, between M2 and M3 0.27), and still what the
two models acquire differs by five theorems. Generation 2 proves 54 more theorems of the train
part than generation 1 with a quarter of the units, so a better searcher does make more proofs
to learn from. The model has no use for them: six tables of ratios are already as good after 265
events as after 387.

By section of the test part:

| | equivalence (190) | conjunction (458) | disjunction (106) | mixed (110) | later (553) |
| --- | ---: | ---: | ---: | ---: | ---: |
| T0 | 116 | 246 | 41 | 18 | 107 |
| Tdepth | 86 | 191 | 62 | 41 | 253 |
| T1 | 166 | 388 | 80 | 54 | 389 |
| T3 | 165 | 388 | 82 | 55 | 393 |

## What it says

In the proof form a search that learns, from its own accepted proofs, which relations between a
goal and a candidate matter gets its own library through the gate and through most of the pool,
at the units arm B had: 1016 theorems where the fixed order reached 103 and an allocation rule
122, and where the same search with nothing learned reaches 156. What it learned on one section
carries to sections whose connectives it never saw. That is the first half of the hypothesis in
development, for one step, and it is by a wide margin the largest effect this package has
measured.

It is one step. The model is six tables; a second generation finds nothing more in them, and the
recursion the hypothesis asks for was not there to see. The model also does not modify itself in
any sense beyond counting: its relations, its constants and the way they are combined were
written by this package's designer.

What a second step would need is now specific. The search fails at a named place (the deductions
that chain biconditionals) while it proves their neighbours in a few hundred units; and the
budget rule spends three quarters of the units without learning from any of it. Two things
could change with the system's own record: the set of observers (a relation added where the
consensus is most often wrong about the proofs the system then finds), and where the units go
across theorems (the same kind of model, of retries instead of candidates). Each would be a
modification the system makes to its own acquisition, and each has a measured gap to close. Neither
is built.

## What this is and is not

A development reading on one pool of one database, one run of each arm, with two of its six
sections looked at while the design was written. Not recursive self-improvement, not a registered
result, and no evidence about artificial general intelligence. A registered test needs sections
of `set.mm` no search has read; opening one is the Owner's decision.

## Reproduce

    python -m rsi6.fetch setmm
    python -m rsi6.tests.test_design_w
    python -m rsi6.experiments.dev_proof_w bank --model observers --out WD.json --proofs WD-proofs.json   # about 70 minutes
    python -m rsi6.experiments.dev_proof_w bank --model none --out W0D.json                               # about 50 minutes
    python -m rsi6.experiments.dev_proof_w bank --model depth --limit 392 --out D2.json
    python -m rsi6.experiments.check_proofs_w WD-proofs.json          # the kernel's checker alone, no search
    python -m rsi6.experiments.read_proof_w part1 --wd WD.json --w0d W0D.json --d2 D2.json

    python -m rsi6.experiments.dev_proof_w_gen train --out chain.json
    python -m rsi6.experiments.dev_proof_w_gen control --out control.json
    python -m rsi6.experiments.dev_proof_w_gen test --chain chain.json --key M1 --budget 20000 --out t1.json
    python -m rsi6.experiments.dev_proof_w_gen test --key none --budget 20000 --out t0.json
    python -m rsi6.experiments.read_proof_w part2 --chain chain.json --control control.json --t0 t0.json --t1 t1.json ...
