# RSI-11: a system that finds laws of nature, and gets better at it by its own work

**The leap holds, the recursion pays, and there is no take-off.** The system is given numbers and nothing else, and it has to find laws of nature that people have published. After ten days
among the rate laws of living cells it finds 78% of 848 sealed ones with the computing with which it found 20% when it was born; with a hundred times that computing the system as it was born
finds 40%. Of 72 laws of physics and dynamics, a science that it had never met, it finds 81% where it found 53%. A life that uses what it learnt in order to learn ends 12 points of 100 ahead of
the same amount of work learnt from once. Most of the growth comes on the first day, and after ten days it has nearly come to rest.

* [`PLAN.md`](PLAN.md): what was tested, the criteria and the predictions, committed before the runs.
* [`results/registered/`](results/registered/): the outputs of the registered runs and their reading.
* [`results/development/README.md`](results/development/README.md): how it came about, with what failed.

## How it works

A law is something the system can ask: it names values for the variables and is told the quantity. It says that it knows a law when it has a sentence, an expression in the
variables, that gives the quantity; it is then checked on rows that it has never seen. Nobody shows it a formula, a name or a unit.

* **The search** (`core/seek.c`) says sentences in the order of a *tongue*, cheapest first, from both ends. From inside it builds expressions and keeps their values on 32 rows; from
  outside it takes the quantity apart (if the law is `x * (...)`, what stands in the brackets is the quantity divided by x). The ends meet when one list is a straight line in
  the other, which one look-up settles, however many lists there are. What looks like a law is proved in double precision on 96 rows.
* **The tongue** (`tongue.py`) is a table of costs, what it takes to name each symbol in each place of another, and a list of *operations of its own*. After a day it is learnt anew from
  the sentences that held: a pair of symbols that keeps coming back becomes a new symbol if that shortens the whole record by more than its definition costs, and again, so
  that operations are made of operations.
* **The way** (`inquiry.py`) is a list of experiments. In one it holds some variables at a value, asks what the quantity is then, and may use the answers as words in a sentence. The words
  that a sentence mentions are the next questions; they have fewer variables. How a whole hangs together with its parts is said in the same tongue as the laws, so it has to be
  found, and what is found once becomes a habit.
* **A day** (`life.py`): inquire, learn the tongue, look for a better way. A new way is not judged by what it finds at once but by what it makes of the system: the system learns with it
  from some laws and is then tried on others. What was learnt is used the next day to find, to learn and to judge.

## Results

The registered run: ten lives, on GitHub's machines, from commit `b5d4896`. The numbers are those of [`results/registered/reading.json`](results/registered/reading.json), made by `read.py`, and of
[`beside.json`](results/registered/beside.json), made by `beside.py`, both from the raw outputs beside them. What is compared is the share of sealed laws found with a purse of 1,000,000 units a law,
about a tenth of a second.

| Reading | First | Second | Advantage | p over laws, corrected | p over lives | Holds |
| --- | --- | --- | --- | --- | --- | --- |
| **A1** `self` over birth, rate laws | 78.0% | 19.6% | **+58.5** | 0.0001 | 0.002, 10 of 10 | yes |
| **A2** `self` over birth, physics and dynamics | 80.8% | 52.8% | **+28.1** | 0.0001 | 0.002, 10 of 10 | yes |
| **B1** `self` over `once`, rate laws | 78.0% | 66.3% | **+11.7** | 0.0001 | 0.002, 10 of 10 | yes |
| B2 `self` over `tongue`, rate laws | 78.0% | 61.9% | +16.1 | 0.00002 | 0.002, 10 of 10 | yes |
| B3 `self` over `way`, rate laws | 78.0% | 43.4% | +34.7 | 0.00002 | 0.002, 10 of 10 | yes |
| B4 `self` over `once`, physics and dynamics | 80.8% | 81.9% | -1.1 | 0.57 | 0.35, 4 of 10 | no |
| C1 `self` over `hand`, rate laws | 77.6% | 78.9% | -1.3 | 0.003 | 0.38, 5 of 10 | no |
| C2 `self` over `ready`, rate laws | 76.7% | 87.4% | -10.7 | 0.00002 | 0.002, 0 of 10 | no |

Where the exams of `self` took more than 1.15 times the CPU of the other arm (C1 and C2), its purse was made smaller by the ratio, as the plan says.

**1. The leap holds.** Four times as many rate laws with the same computing. In every one of the ten lives the mind of the last day finds more with 100,000 units a law (56 to 68%) than the mind of
birth with 10,000,000 (29%), a hundred times as many. An additional exam, made after the reading because the largest purse of the plan could not be spent (`PLAN.md`, record of the runs), gave the
mind of birth 100,000,000 units a law and room for four times as many lists: it finds 40% of the rate laws, still fewer than each of the ten grown minds with a thousandth of that. In physics and dynamics
a hundred times the computing nearly makes up for a life: the newborn mind finds 76% with it, the grown ones 81% without. The exams do not count
what the life itself took, 6.7 thousand million units. Shared among the 848 rate laws that is 8 million a law, and with 10 million a law the newborn mind finds 29%, so the life has paid for itself within one
exam. By the number of variables in a rate law, with 1,000,000 units:

| Variables | Laws | birth | birth, 100 times the units | `once` | `self` | `ready` |
| --- | --- | --- | --- | --- | --- | --- |
| 2 and 3 | 118 | 87% | 93% | 94% | 94% | 92% |
| 4 and 5 | 276 | 23% | 72% | 92% | 94% | 96% |
| 6 and 7 | 241 | 0% | 12% | 65% | **80%** | 93% |
| 8 to 10 | 213 | 0% | 0% | 19% | **46%** | 68% |

**2. The recursion pays**, at equal computing (`once` spent 7.1 thousand million units and 924 seconds of CPU a life, `self` 6.7 and 1,036). What it brings lies among the laws with six and more
variables. It brings nothing in the science that the system had never met (B4): there one day of learning is as good as ten.

**3. There is no take-off.** The share of rate laws found, from birth to the tenth day: 20, 63, 69, 72, 72, 74, 75, 77, 77, 78, 78%. The first five days bring 54 points, the last five 4. Single lives
stand still for days and then jump: seed 17 from 64 to 80% on its sixth day, seed 14 from 72 to 81% on its fifth, seed 13 from 68 to 79% on its seventh. Each time a new way took
the place of the old one, and each of the three goes about a law one variable at a time, where the old one had also held two, three or four at once. The way that the session wrote by hand from the same steps
ends at the same height (C1), which suggests that it is these steps, and not the search among them, that set it.

**What a person put there is as good, or better.** The system's own way of asking is level with the hand-written one (C1). A step with a ready-made rule for how a
law is put together from its parts, which the system does not have, stays 11 points ahead (C2); with the smallest purse, 10,000 units, it is 12 points behind.

**The made-up formulas** of the regression benchmarks, a field that is only described: birth 31%, `self` 44%, `once` 40%, `hand` 45%, `ready` 46%.

**Beside other tools and earlier work, on the same laws or rows.**

| What | Laws | The other | `self` |
| --- | --- | --- | --- |
| Operon 0.6.2, 256 rows, 500,000 evaluations, 9 to 14 seconds of CPU a law; right to one part in 100,000 | 63 of physics | 26 (50 with a coefficient of determination above 0.999) | 49.7 |
| | 9 of dynamics | 5 (9) | 8.5 |
| | 100 rate laws | 26 (59) | 74.8 |
| The repository's own task `regression` (SRSD-Feynman): 256 given rows, no asking, mean score | 118 of physics | 0.41 (the learner recorded in `rsi6/RESULTS.md`) | **0.75** (0.72 to 0.77 over the lives; 84 to 91 laws recovered); at birth 0.64 (76) |

`self` took 0.02 to 0.05 seconds of CPU a law. It may choose what it asks, about 800 rows for a law of physics, and Operon had to take the rows it was given; that favours `self` in the first three
lines. In the last line nobody asks: the tongue learnt from rate laws gets tables of physics as they are. Most of the distance to the earlier learner is the search
that the session built (0.64 at birth); what a life adds is 0.11. The earlier learner was a general one, its score is the mean over the fresh laws of its runs and not over all 118, and its computing
was not matched.

**The predictions.** Right: A1, A2, B1, B2, B3, C1, C2, all ten lives ahead of birth with a hundred times the units, no take-off, the shares of the outside tool. Wrong: B4, expected between +1 and +9
points, is -1; one life ended with 17 operations of its own, where 15 was the most expected; the outside tool took 200 to 500 times the CPU, not about a hundred; and on the
earlier task the tongue of birth scored 0.64, not 0.55 to 0.62 (those of the last day, expected between 0.65 and 0.80, are at 0.72 to 0.77).

## What it made

* **Operations of its own**, 3 to 17 at the end of a life. In all ten lives `1 + A` and `A*B + C`. In nine `log(A)*B`, which inside `exp` is A to the power of B: the elementary symbols have the square, the
  square root and the reciprocal and no other power, and the laws are full of them. In two `log(A/B)*C`, with which a life says the saturation curves that biologists call Hill functions.
* **Its own way of asking.** Every life found that it pays to hold one variable at 1 and ask for the rest: a factor of 1 and a power of 1 drop out of a law, and what is left has a variable less. Nobody told it that 1 is
  a better place than the other six. One life, seed 14, arrived at both steps of the way that the session had written by hand: one variable at 1 and at 2; and the same with
  all the others held as well while that one moves.
* **Its own rule for putting a law together.** Four lives (seeds 14 to 17) ask for a law with a variable held at two values and join the two answers by a straight line, `(x - 1)*(B - C)/k + D`; in two of them this
  has become one operation, `((A - 1)*(B - C) + D)` and `((A - B)*(C - 1) + D)`. It is what the step `ready` does by a rule that the session wrote; here it is a habit of speech, learnt because sentences with it
  held. The other six do nothing of the kind. They get along with one value at a time, which enters the law mostly as a factor or a term.
* **Forms that people do not write.** The Lorentz factor as `1 / cos(asin(u/c))`; the light behind a grating as `(cos(n*t) - 1) / (cos(t) - 1)` where the textbook has squares of sines; Planck's law with
  `sqrt(exp(z/pi))` for `exp(z/(2*pi))`. They are equal to the published laws, not better: strange, and not beyond what a person can follow.

In the exams on rate laws, physics and dynamics the ten minds of the last day said 7,208 times that they knew a law. They were wrong 8 times.

**Checked once more** ([`recheck.json`](results/registered/recheck.json), made by `recheck.py`, which uses neither the reader nor the package's own arithmetic). A1, A2 and B1, counted again from the raw files, are the
same. The ten minds, read back from what the run recorded of them and examined again on another machine, find the same laws, 9,198 of 9,200 times with the same number of units and twice with 8 more. What they say, taken as
plain text and evaluated at 400 new points a law, agrees with the published text in all 7,201 cases. (In the raw files of the registered run the texts lack the brackets of a product under a fraction line or a square; the
printing was repaired after the reading. No number rests on it.)

## Limits

* **The frame is the session's.** The symbols, the two-ended search, the kinds of steps and the shape of a day were built by the working session with the open laws in view. The system found out which of
  the steps pay, and how parts belong together; it did not find out that one can hold a variable still. `PLAN.md` says what was given.
* **It is not called recursive self-improvement.** By this repository's rule only gate R3 may be (three levels in a row, each found by an improver that had been shown to improve better than the one before).
  That was not tested. B1 says that it pays to learn with what was learnt.
* **It comes to rest.** With equal units the ready-made rule finds 9 laws of 100 more, almost all of them with six and more variables; and `ready` itself misses 13.
* **What it learns about learning does not carry to another science** (B4). What carries is what it learns on the first day.
* **Exact values.** It asks a formula and gets sixteen digits. Measurements have noise, and one cannot always choose what to measure. Nothing new about nature was found.
* **The rate laws of the exam are like those of the life**: every form stands in the collection once, but the forms are related. Physics is the harder test, and there the effect is half as large.
* Seven of the 72 laws of physics and dynamics were found in no life: three with distances between two points, two with squared sines over squares, the relativistic Doppler shift, and the orbit of a planet.

## Reproducing it

```sh
python -m unittest rsi11.tests.test_core                                       # the search, the tongue, inquiries, laws, lives
export RSI11_REGISTERED=1                                                      # the sealed laws are refused without it
python -m rsi11.run lives --seed 11 --plan rsi11/runs/registered.json --out out/seed_11     # one seed, all arms, with the exams (20 to 30 minutes on 4 cores)
python -m rsi11.run birth --plan rsi11/runs/registered.json --out out                       # the mind of birth with large purses
python -m rsi11.outside --plan rsi11/runs/registered.json --out out                         # the outside tool; needs pyoperon
python -m rsi11.passive out passive.json                                                    # the repository's earlier task; fetches its data
python -m rsi11.read out                                                                    # every number of the reading
python -m rsi11.run birth --plan rsi11/runs/newborn.json --out newborn                      # the newborn mind with 100,000,000 units a law; needs 10 GB on 4 cores
python -m rsi11.beside out newborn                                                          # the other numbers of this page
python -m rsi11.recheck out                                                                 # the check from the raw files and the texts
```

On GitHub's runners: push a branch `rsi11/run-<name>` that holds `rsi11/runs/<name>.json` (`.github/workflows/rsi11-runs.yml`). A life follows from its seed and the plan: the job of
seed 19 was made twice, on two machines (the void first run and the registered one), and all its lives and exams agree to the last unit. A C compiler is needed (`gcc`), and nothing beside NumPy.
