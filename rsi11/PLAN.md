# RSI-11: finding laws of nature, and getting better at it. The registered test

Written on 2026-12-23 (KST), after the development recorded in [`results/development/README.md`](results/development/README.md) and before any run of
this plan. The code that runs it is the code of the commit that adds this file; the runs are made from that commit. Instructions 46 and 47 of
`rsi6/OWNER_DIRECTIVE.md` are what it answers. The decision rules are those of `rsi6/RESEARCH_PLAN.md`, section 14.

## What is tested

RSI-7 to RSI-9 improved a search rule, an improver and a learner of byte streams. Each time the loop ran for a while and came to rest at a level that the
frame had set; RSI-9's analysis was that its world had only 3 to 4% to give to anybody. RSI-11 looks for the leap where there is much to find, much of it out of
reach at first, and where what has been found says something about what has not: among the laws of nature that people have published.

The system is given no formula, no name and no unit. A law is something it can ask: it names values for the variables, inside the published ranges, and is
told the quantity. It has found the law when it says a sentence, an expression in the variables, that gives the quantity on rows it has never seen.
At birth it can do one thing: say sentences, the short ones first, every symbol as likely as every other, and compare. Two things improve, both by its own work:

* **its tongue** (`tongue.py`): which symbols it says where, and *operations of its own*, put together out of others when that shortens the record of what it
  found. It is learnt from the sentences that held, never from a published formula;
* **its way** (`inquiry.py`): which experiments it makes. It can hold variables at a value, or move some to make up for others, and use what the quantity is then as
  a *word* in a sentence. A sentence with such words says how the whole hangs together with its parts; what the parts are is asked next, in the same way.
  Which experiments pay, and how a whole hangs together with its parts, nobody tells it.

What was learnt on one day is used on the next to find, to learn and to judge. The life takes place among the rate laws of living cells, and nowhere else.

**The hypotheses.**

1. **The leap.** What a life makes of the system lets it find laws that are out of reach for the system as it was born, not by some per cent but by a factor, with the
   same or far less computing, and not only among laws like those around it but in another science that it has never met.
2. **The recursion pays.** A life in which what was learnt is used to learn ends better than the same amount of work done with the mind of birth and learnt from once.
3. **Take-off.** The growth does not slow down: the second half of a life brings at least what the first half brought.

## The laws

2,155 published equations ([`data/laws.json`](data/laws.json), built by `data/build.py` and `data/biology.py`; sources in [`README.md`](README.md)):

| Field | What it is | open | sealed |
| --- | --- | --- | --- |
| `biology` | the rate laws of the curated models of BioModels, every form once, 2 to 10 variables | 909 | 851 |
| `physics` | the equations of the AI Feynman data base | 56 | 63 |
| `dynamics` | the Strogatz equations | 5 | 9 |
| `formulas` | regression benchmarks gathered by Petersen et al., most of them made up by people or machines | 124 | 144 |

A hash of the name decides the half. All development used the open half. The sealed half is refused by `laws.pool` unless `RSI11_REGISTERED=1`; no search was run on it. While
the data were being built the formulas of the 14 dynamics laws, about 40 of the most frequent rate laws and samples of the others were printed on a screen, sealed ones
among them; nothing was designed on them. A law that cannot be sampled is left out by a rule (`laws.pool`): 3 of the open rate laws, for instance.

## The runs (fixed)

[`runs/registered.json`](runs/registered.json) names all numbers. The runs are made on GitHub-hosted runners by `.github/workflows/rsi11-runs.yml`, started by pushing this
commit as the branch `rsi11/run-registered`. A job that fails for a reason outside the code is run again with the same arguments. If the code fails, the run is void
and the repair is recorded here before the next one.

**Lives.** Ten seeds, ten days. The world of a life is a random 80% of the open rate laws (725). A day (`life.py`): it inquires into the laws around it with 100,000 units a
law in all, small purses first, and what it saves on the laws that have become easy goes into the others; it learns a new tongue; it looks for a better way: 240 single steps on
16 laws that it did not find, the best quarter on 60 more, and up to ten ways made of the best, each of which is judged by what it makes of the system after
learning with it from 150 laws, on 200 others. The arms of a seed have the same laws:

| Arm | What improves |
| --- | --- |
| `self` | the tongue and the way, day after day, each with the help of what was learnt |
| `once` | both, but once: at least the units that `self` spent on its laws and on its way in ten days, all of them with the mind of birth: it looks for a way as `self` does on its first day, again and again, takes the best, and learns one tongue from everything it found |
| `tongue`, `way` | one of the two, day after day |
| `hand` | the tongue; the way is one that the session wrote by hand from the same kinds of steps, after trying several on the open laws |
| `ready` | the tongue; the way is written by hand around a step that the system does not have: the rule by which the parts of a law are put together is ready-made in it |

**Exams.** All sealed laws, a purse of 1,000,000 units a law, for the mind of the last day of every arm and for every day of `self`; and the mind of birth with a purse of
100,000,000. The outcome for a law is the number of units at which it was found, or that it was not. A law counts as found if the sentence gives its value on 128 rows
kept back to one part in 100,000 (`life.right`). A unit is one elementary operation on a list of 32 values or one look-up; asking for a list costs 128 and beginning a search
2,048, which is what they cost in time, so that a unit is about 0.1 microseconds for every arm.

**An outside tool.** Operon, on the 256-row tables of the sealed laws of physics and dynamics and of 100 rate laws, with 500,000 evaluations (`outside.py`), judged by the same rule.

**The repository's own earlier task.** `rsi6/environments/regression.py`, 118 laws of physics from 256 given rows, no asking, scored by the coefficient of determination on 128
queries; the recorded score of the learner that stood there is 0.41 (`rsi6/RESULTS.md`). The tongue of the last day of every life, and that of birth, get the same rows and the
same score, with 10,000,000 units a law (`passive.py`).

## The readings (fixed; `read.py`)

What is compared is the share of sealed laws found with 1,000,000 units a law.

| Reading | First | Second | Laws |
| --- | --- | --- | --- |
| **A1** | `self`, last day | birth | rate laws |
| **A2** | `self`, last day | birth | physics and dynamics |
| **B1** | `self`, last day | `once` | rate laws |
| B2, B3 | `self` | `tongue`, `way` | rate laws |
| B4 | `self` | `once` | physics and dynamics |
| C1, C2 | `self` | `hand`, `ready` | rate laws |

**Decision rule.** Every reading has two tests. Over laws: a law's advantage is averaged over the lives, and the laws are the items of a two-sided sign-flip test (200,000
resamples). Over lives: a life's advantage is averaged over the laws, and the lives are the items of the exact sign-flip test. A reading holds when its advantage is
positive, its test over laws, corrected by Holm's procedure within its family, is at most 0.05, and its test over lives is at most 0.05. CPU is measured for every exam and
every life. If the exams of the first side took more than 1.15 times the CPU of the second's, its purse is made smaller by that ratio before the two are compared. For A1 and A2 the
mind of birth has its larger purses as a control. B1 does not hold if `once` spent fewer units on its life than `self`, or `self` more than 1.15 times the CPU of `once`.

**Families.** The deciding family holds A1, A2 and B1 and the 22 deciding tests of the protocols RSI-7 to RSI-10 (`rsi10/PLAN.md` on its branch counts them), each of which is
taken to stand before these. B2 to C2 form the second family.

* **The leap** (hypothesis 1) holds when A1 and A2 hold, `self` finds at least twice as many rate laws as birth, and in at least three quarters of the lives the mind of the
  last day finds more rate laws with 100,000 units a law than the mind of birth with 10,000,000, a hundred times as many.
* **The recursion pays** (hypothesis 2) when B1 holds.
* **Take-off** (hypothesis 3) holds when the days 6 to 10 of `self` bring at least as much as the days 1 to 5, tested over lives.

**Reported without a decision:** every arm at every purse in every field; the course of the lives; the units that birth needs for as many laws; the operations and the ways
that the lives made; the outside tool; the earlier task; the CPU.

## What the system did not make itself

The elementary symbols, the search and its order, the shape of the tongue and the rule by which it is learnt, the kinds of steps, the values at which a variable can be held,
the course of a day and the amounts in `runs/registered.json` were made by the working session, with the open laws in view. That a question about a part is answered in the
same way as the whole was built in as well. What the system made is every cost in its tongue, every operation of its own, every step of its way and every sentence
it found, including the rules by which it puts a law together from its parts.

## Predictions

From the rehearsal: six lives of ten days on the open half, read by the same program ([`results/development/rehearsal/`](results/development/rehearsal/),
[`reading.json`](results/development/rehearsal/reading.json); the code was that of commit `cf25b8f`). Its exam for the rate laws were the 181 that a life had not had around it. There
`self` found 77% of them, birth 18%, `once` 60%, `tongue` 58%, `way` 41%, `hand` 77%, `ready` 86%; of the physics and dynamics it had never met 79%, birth 51%, `once` 74%. The arm
`once` had only half the units there; one life with all of them brought it from 59% to 61%.

* **The leap holds.** A1 between +52 and +66 points of 100 (four times as many rate laws as birth), A2 between +18 and +36 points. All ten lives find more with 100,000 units a law
  than birth with 10,000,000, and in most of them more than birth with 100,000,000.
* **The recursion pays.** B1 between +8 and +22 points. B2 and B3 hold, +12 to +25 and +25 to +45. B4 is open: +1 to +9.
* **There is no take-off.** The first five days bring at least five times what the last five bring. The last five still bring something, 2 to 9 points.
* C1 is open, between -7 and +8 points: a way that the system finds by itself is about as good as the one the session wrote. C2 does not hold: the ready-made rule for the parts stays ahead
  by 5 to 14 points with the full purse, and falls behind with 10,000 units.
* A life ends with 3 to 15 operations of its own.
* The outside tool finds a third to a half of the physics laws to one part in 100,000 and fewer of the rate laws than `self`, with about a hundred times the CPU.
* On the repository's earlier task the tongues of the last day score between 0.65 and 0.80 on average, that of birth between 0.55 and 0.62; the record is 0.41.

## What will not be claimed

A law that people published is found again, from exact values; nothing new about nature is found here, and real measurements have noise, which this system does not
handle. It may choose what it asks, which a table of measurements does not allow. That sentences look strange is no sign of depth. A leap without B1 would be learning, not
recursive self-improvement; B1 without the third hypothesis is a recursion that comes to rest. The frame is fixed, so nothing here is open-ended.

## Record of the runs

* **First run** (2026-12-23, 01:17 KST, commit `bb87579`): **void.** Two of the ten jobs with lives (seeds 14 and 11) were lost while they were living the arm `way`: every process kept what it had
  worked out about every tongue it had used, about 25 MB each and more than 300 tongues a job, until the machine's memory was used up. The run was stopped at 01:53. By then the jobs of the seeds 12
  and 19, of birth and of the outside tool had ended, and the end of `self`, `once` and `tongue` of seed 14 had been read in the log of its job, as had the course of seed 11. The repair: a
  process keeps what it worked out about the last three tongues (`life._worked_out`, with a test). It changes no number of any life. Nothing else was changed: the plan, the seeds and the
  criteria are the same, and the whole run is made again from the commit that adds this record.
* **Second run** (2026-12-23, 01:52 to 02:26 KST, commit `b5d4896`, workflow run 51115118466): every job ended well. This is the registered run. Its outputs and its reading are in
  [`results/registered/`](results/registered/).
* **A fault in a control, seen at the reading.** The mind of birth has one way, which is one search of at most 2^24 units. So in its exam "with a purse of 100,000,000" it could never spend more than
  16.8 million on a law; the last one was found at 16.2 million. The decisions do not use that purse: the comparison with "a hundred times as many units" is that of 100,000 with 10,000,000. But nothing may be said
  from it about 100,000,000. An additional exam ([`runs/newborn.json`](runs/newborn.json), branch `rsi11/run-newborn`) lets that one search take the whole purse and keep four times as many
  lists. It is made after the reading, by the commit that adds this record, and it decides nothing. Expected: 33 to 45% of the rate laws (29% with 10,000,000), still less than any of the ten
  minds of the last day finds with 100,000 (56 to 68%). **Its outcome** (workflow run 51124521537, commit `b55df9c`, 38 minutes, 8 seconds of CPU a rate law; [`results/newborn/`](results/newborn/)): 40% of
  the rate laws and 76% of physics and dynamics. All ten grown minds are still ahead on the rate laws with a thousandth of the units (100,000); in physics and dynamics they find 81% with a hundredth
  (1,000,000).
* **The printing of sentences** (`engine.write`) left out the brackets of a product under a fraction line or a square. It was repaired after the reading, with a test; the texts in the raw files of the registered
  run are as they were printed. `recheck.py` was added after the reading as well: it counts A1, A2 and B1 without `read.py` and compares what the grown minds say, as text, with the published text.
