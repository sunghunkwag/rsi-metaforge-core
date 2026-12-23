# RSI-12: a system that improves what it improves itself with

**Gate R3 is passed by the rule that was fixed before the run, and by no more than that.** In two of eight chains three rounds in a row hold, which is the least number that the plan had asked for: the system makes its own successor as an
improver, the successor is shown to be the better improver, and the best that it makes is shown to be better than everything before, on quantities that nobody had read. By this repository's definition that is recursive self-improvement. One of the two chains passes all of its comparisons by a wide
margin, the other one of them by a hair. The other six break off somewhere in the three rounds. **And it comes to rest:** after four levels hardly anything is added. There is no take-off.

![Share of the sealed quantities found out, by level](results/registered/growth.svg)

*How many of 7,994 sealed quantities the system finds out with 100,000 units each, about 3 milliseconds of computing. Thin lines: single chains.*

* [`PLAN.md`](PLAN.md): what was tested, the gates and the predictions, committed before the runs.
* [`results/registered/`](results/registered/): the outputs of the registered runs, their reading and its re-check.
* [`results/development/README.md`](results/development/README.md): how it came about, with what failed.
* [`data/SOURCES.md`](data/SOURCES.md): where the quantities come from, and who has seen what.

## What it does

It is given a quantity that it can ask for: it names values for the variables and is told the value. It has to find out what the quantity is made of, an expression that gives the value everywhere. The quantities are the rates at which
the substances of published models of living cells change, written out in full, with 2 to 300 variables. Nobody shows it a formula, a name or a unit, and nobody tells it how to go about it.

**The mind** (`engine.py`, `core/inquire.c`). A *question* is the quantity, or what is left of it. There are three things to do with a question:

* *say*: look for a sentence, an expression in all of its variables, that gives it. That is the search of RSI-11, two-ended and in the order of a tongue that was learnt. It works for few variables;
* *look*: change one variable, and look for something made of the quantity, of one variable `x` and of the quantity with `x` held at a place (0, 1, 2 or without bound) that **stays the same**. If there is such a thing, call it G, the quantity is `h(G, x, held)`, and
  the question has fallen apart into questions about G and about the quantity with `x` held, which have fewer variables. The expression is a **rule**, and it can be kept. A second kind of look finds *joins*, two variables that matter only
  together;
* *use a rule* that is known already: try whether it holds here for one of the variables. That takes a few values where a look takes a search.

At birth a mind knows no rule and expects the same of every act. What it learns is which rules there are, and for a question of every size, and of every way in which it can have come about, how much of the toil each act saves for what it takes. The first rules are found by accident, in
small questions. `G*x`, `G + Q[0]` and `G*x + Q[0]` are among them, then powers, saturation curves and rules that nobody writes down. With each of them larger quantities come within reach, and those teach more rules.

**The improver** (`chain.py`, `learn.py`, `improver.py`). It is the same mind, turned on its own improvement: it explores the world of life, and out of the *archive* of what it met, a new mind is made. How it explores and how it learns from the archive is up to 20 settings: how long to stay with a
question, how often to study rules out of turn, how far to trust thin evidence, how many rules to keep, and so on. In every level it makes 96 minds. For 64 of them it also changes its own settings a little, and it notes how good the mind was that
came out. The best mind explores from then on. From all its notes, older ones at half the weight, it works out which changes of its settings paid (a ridge regression over all 20) and takes one step in that direction. So each level leaves a mind
**and the next improver**, and the next improver is made by the one before out of itself.

**The gates** (`rsi6/OWNER_DIRECTIVE.md`, instruction 35; `PLAN.md` says how they are read here). A round holds if the new improver is shown to be a better improver than the one that made it, also when the old one gets everything on top that the change took, and if the best mind that it makes is then shown to
be better than the mind before and than one long generation with the whole budget, on quantities that nobody had seen. Three rounds in a row are gate R3, the only thing that this repository calls recursive self-improvement.

## Results

The registered run: eight chains, on GitHub's machines, from commit `747486f` (workflow run 51281381595). All numbers are those of [`results/registered/reading.json`](results/registered/reading.json), made by `read.py` from the raw outputs beside it.

**1. Three rounds in a row hold in chains 102 and 103.** In the columns R2(g) stand the tries, of 96, with which the new improver, the old one, and the old one with everything on top that the change had cost beat the parent. In the columns R1(g) stand the points by which the new mind is ahead of the
mind before it and of one long generation with the whole budget, on panel S1 (on panel S2). ✗: does not hold by the plan's rule.

| Chain | R2(1) | R1(2) | R2(2) | R1(3) | R2(3) | R1(4) | R3 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 101 | 57 / 2 / 14 | +15.4, +5.6 (+20.3, +10.5) | 58 / 0 / 0 | +13.1, +21.4 (+11.7, +25.0) | 31 / 0 / 0 | +0.4, +11.1 (+0.9, +8.3) ✗ | no |
| **102** | 74 / 30 / 52 | +17.0, +4.9 (+23.4, +6.5) | 38 / 0 / 3 | +13.2, +9.1 (+15.5, +9.5) | 35 / 0 / 0 | +4.8, +7.2 (+8.1, +5.6) | **yes** |
| **103** | 47 / 0 / 0 | +14.7, +6.4 (+15.7, +7.3) | 57 / 2 / 7 | +4.8, +10.5 (+3.8, +12.0) | 51 / 0 / 0 | +3.6, +5.7 (+3.4, +5.2) | **yes** |
| 104 | 50 / 1 / 14 | +16.3, +1.8 (+18.4, -2.4) ✗ | 56 / 0 / 1 | +18.1, +15.0 (+20.6, +16.1) | 49 / 0 / 0 | +7.8, +9.7 (+6.8, +10.1) | no |
| 105 | 38 / 2 / 20 ✗ | +24.5, +11.2 (+27.4, +15.4) | 47 / 0 / 0 | +12.7, +18.5 (+14.9, +25.8) | 39 / 0 / 0 | +2.3, +12.7 (+0.3, +11.3) ✗ | no |
| 106 | 62 / 4 / 10 | +15.2, +0.3 (+25.5, +1.7) ✗ | 63 / 1 / 8 | +4.3, +2.5 (+5.7, +5.3) | 1 / 10 / 7 ✗ | +5.4, +4.8 (+2.3, +4.7) | no |
| 107 | 37 / 2 / 3 | +14.1, +8.7 (+18.0, +10.0) | 43 / 13 / 29 ✗ | +5.1, +12.9 (+6.4, +16.3) | 35 / 69 / 62 ✗ | +6.1, +6.5 (+4.6, +5.5) | no |
| 108 | 42 / 0 / 0 | +11.8, +6.5 (+14.3, +6.9) | 44 / 0 / 0 | +10.6, +19.1 (+12.2, +29.4) | 41 / 10 / 11 | +3.5, +5.5 (+0.3, +4.4) ✗ | no |

Round 1 holds in five chains, round 2 in seven, round 3 in three. What broke the others:

* **One long generation was as good as mind 2** (104, 106). A chain spends more on looking at its first tries than on making them, and at the second level that is not yet paid back.
* **The old improver with everything on top was as good as the new one** (105 in round 1, 107 in round 2). There experience did as much as the change.
* **Mind 4 was hardly better than mind 3** (101, 105, 108). The chain was at rest already.
* **The improver made itself worse** (106 and 107 in round 3). In 107 the improver before it was clearly the better one, 69 tries against 35; one level on, improver 4 was better again (38 against none).

**How sure is it?** In chain 103 the weakest of the twelve deciding comparisons has a p of 1.4 in 10¹³. Chain 102 hangs on one: in round 1 the new improver beat the parent in 74 tries and the old one with everything on top in 52, p = 0.0013, which after the correction for 121 tests is 0.044. A test by the ranks of the same
tries gives 0.005. Its other eleven are at about 10⁻⁸ or below after the correction. Had that one comparison failed, one chain would have passed, and by the plan's rule nothing would be claimed.

**The nulls.** The gates can fail. The new improver against itself under other seeds, 32 times, and the old improver after a change by lot, 32 times: R2 never passed. A mind against itself under another seed, 24 times: R1 never passed. A mind after a change by lot: R1 passed once in 24 (chain 104, +1.7 points; the plan allows a tenth). So a change by lot can help a
little; in the two chains that pass, no step brought less than 3.4 points.

**2. The growth.**

| Found out, % of 7,994 | birth | mind 1 | mind 2 | mind 3 | mind 4 | mind 5 |
| --- | --- | --- | --- | --- | --- | --- |
| with 100,000 units, mean of the chains | 9.6 | 27.9 | 47.9 | 57.0 | 61.2 | 62.3 |
| lowest and highest chain | | 20.6 to 34.9 | 43.8 to 51.4 | 51.0 to 61.7 | 57.9 to 65.1 | 59.7 to 65.3 |
| one generation with the same budget | | | 40.8 | 44.4 | 52.2 | 53.1 |
| with 1,000,000 units, mean of the chains | 45.6 | 59.0 | 66.5 | 69.8 | 71.3 | 71.9 |
| one generation with the same budget | | | 62.4 | 64.0 | 67.6 | 69.3 |
| times as efficient as at birth | 1.0 | 3.3 | 12.0 | 21.7 | 29.2 | 29.8 |

With 100,000 units the last minds find out more than the mind of birth does with ten times as many. They take a thirtieth of the units to find out 30% of the quantities. What recursion adds to one long generation lies mostly among the large quantities:

| Variables | 2-7 | 8-15 | 16-30 | 31-50 | 51-100 | 101-300 |
| --- | --- | --- | --- | --- | --- | --- |
| sealed quantities | 1,953 | 2,888 | 1,789 | 717 | 483 | 164 |
| birth, 100,000 units | 30% | 6% | 0% | 0% | 0% | 0% |
| mind 5, 100,000 units | 78% | 64% | 57% | 43% | 41% | 33% |
| one long generation, 100,000 units | 76% | 60% | 50% | 17% | 0% | 0% |

**3. It comes to rest.** r, the growth of the efficiency over the growth of all effective units spent, was 0.54, 0.37, 0.14 and 0.04 in the four rounds. At 1 it would feed itself. At level 4, which decides nothing, the new improver was still the better one in four chains of eight.

**4. Another field.** Of 133 laws of physics and dynamics, which no mind met while it learnt, birth finds out 50%, mind 1 68%, mind 2 74%, mind 5 71%, and one long generation 75% (100,000 units). What the later levels learn about learning is about cell models.

**5. Beside other systems, on sealed quantities.** Of 400 with at most ten variables the minds that RSI-11 ended with find out 37, 49 and 50% with 100,000 units, the last minds here 69% (with 1,000,000: 54 to 63% and 79%). Of 200 of all sizes Operon 0.6.2 finds 16% to one part in 100,000 (26.5% to 0.1% of the variance), with 24 seconds of computing each and
256 given rows; the last minds find 66% with 3 milliseconds, but they may ask, about 4,800 values a quantity.

**6. Right and wrong.** In all exams on the sealed quantities with 1,000,000 units the minds gave 414,045 answers; 398 were wrong, one in a thousand.

**The predictions.** Right: that the claim holds; that R2 holds in at least six chains in every round and in half of them at level 4; that `once` is as good as mind 2 in one to three chains; no take-off, and all four values of r; the nulls; physics. **Wrong:** that three to six chains would pass (two did); that R2, where it fails, fails only against the
old improver with more (in two chains the old one was better with the same); that mind 5 would be 45 to 80 times as efficient as birth (30: the mind of birth finds out 9.6% of the sealed quantities and only 5.6% of the open ones); that the last minds would find out 80 to 92% of the quantities of at most ten variables (69%) and Operon 2 to 10% (16%). Several
of the single ranges for the steps were too narrow: mind 3 was only 4.3 to 5.1 points ahead of mind 2 in three chains, and mind 4 between 0.4 and 7.8 points ahead of mind 3.

## What the chains made

* **Rules.** 29 to 56 a chain, 136 different ones, 70 of them in one chain only. All eight have `G*x`, `G/x`, `G*(x - 1)` and `x/(G - x)`; seven each have `Q[0]/(1 + x/G)` and `Q[inf]/(1 + G/x)`, the two sides of a saturation curve; six say a power as `exp(G*log(x))`. `Q[p]` is the quantity with x held at p, and G what stays the same when x changes. Nobody told them that a
  variable can be split off by its value at zero or without bound.
* **Joins**, one to four a chain; six have the plainest, that two variables matter only as their product.
* **Concepts** in the tongue, four to seven a chain. `log(A)*B` and `1 + A` in all eight, `log(A/B)*C` in five, `1 + exp(A)` in three.
* **Changes of itself.** In five levels all eight went the same way in five of the 20 settings: they trust thin evidence more (`doubt` from 1 to between 0.11 and 0.33), study out of turn more (`curious` from 0.2 to between 0.37 and 0.68), wait less for a better split, spend less on one quantity, and ask more about small ones. In the others they went different ways. The
  session's first guesses for these were poor and had been left as they were. The session knew that from its labs, the system did not, and all eight found it out. They did not find a new way to learn.

## Checked once more

[`results/registered/recheck.json`](results/registered/recheck.json), made by `recheck.py` without the reader and its statistics: the 96 deciding tests, counted again from the raw files, are the same. The minds of the three rounds, read back from their files and examined again on another machine, give the same outcome with the same number of units in all 42,640 cases. The 7,926
answers that mind 4 of every chain gives on its first panel, taken as text and worked out at 400 new points each, agree with the published formulas in all cases. The first three levels of chain 105, made again on another machine, came out the same in all 288 tries.

## Limits

* **Two of eight, and one by a hair.** Three rounds in a row are something that this system can do, not something that it reliably does.
* **The three rounds had to be made to fit.** Between birth and rest there is room for about three. The sizes of the levels were chosen on open quantities so that three rounds lie there; with smaller levels, or later in a chain, the gate does not hold ([`results/development/README.md`](results/development/README.md)). The registered sizes themselves were not rehearsed.
* **The frame is the session's.** The kinds of acts, the four places, the way a mind is made out of an archive, and that an improver is 20 settings and notes about them. Within it the system changes itself; it does not rewrite the frame, and that is why it comes to rest: on the open quantities the last minds of the rehearsals find out, with 1,000,000 units, 99% of the plain ones
  (sums, products and single quotients) with up to 30 variables and 92% of the larger ones; of those with a quotient within a quotient and nothing else out of the ordinary 88% with up to ten variables, 60% with 11 to 30 and 11% above; and few with absolute values or roots. 22% of the sealed quantities were found out by none of the eight chains.
* **What it learns about learning stays at home** (4.).
* **Exact values, and it may ask for any.** Measurements have noise. The formulas were written by people; nothing about life was found out that was not known.
* **The sealed quantities are relatives of the open ones**, from the same collection, other models. They have now been read once; a further reading is a further protocol of the family.
* **It is no intelligence explosion.** r falls below a seventh in the third round.

## Reproducing it

```sh
python -m unittest rsi12.tests.test_core                                                                  # the core, learning, gates, world
export RSI12_REGISTERED=1                                                                                 # the sealed quantities are refused without it
P=rsi12/runs/registered.json
python -m rsi12.run chain --seed 103 --plan $P --out out                                                  # one chain (7 to 14 minutes on 4 cores)
python -m rsi12.run arms --seed 103 --level 2 --given out --plan $P --out out                             # the tries of R2 at one level (5 to 32 minutes)
python -m rsi12.run once --seed 103 --given out --plan $P --out out                                       # one long generation for every level (7 to 17 minutes)
python -m rsi12.run exams --seed 103 --given out --plan $P --out out                                      # R1 and all other exams (15 to 24 minutes)
python -m rsi12.run beside --plan $P --out out                                                            # RSI-11's minds and Operon (needs pyoperon 0.6.2)
python -m rsi12.read rsi12/results/registered                                                             # every number of the reading, from the outputs in this repository
python -m rsi12.recheck rsi12/results/registered                                                          # the re-check (5 minutes)
python -m rsi12.figure rsi12/results/registered/reading.json growth.svg
```

On GitHub's runners: push a branch `rsi12/run-<name>` that holds `rsi12/runs/<name>.json` (`.github/workflows/rsi12-runs.yml`); the registered run took an hour. A C compiler (`gcc`) is needed, and nothing beside NumPy. Of the tries of R2 and the long generations the repository keeps which quantities were found out, not how many units each took (`pack.py`).
