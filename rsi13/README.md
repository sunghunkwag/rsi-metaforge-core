# RSI-13: a system that keeps what it finds out

**Gate R3 is passed by the rule that was fixed before the run: in four of eight chains three or four rounds in a row hold, where two were asked for.** In every such round the improver that the system made of itself is shown to be a better improver than the one that made it, also when the old one gets everything on top that the
change had cost, and the best mind that it makes is shown to be better than the mind before and than one long generation with the whole budget, on quantities that no person had read. By this repository's definition that is recursive self-improvement. In RSI-12 it had held in two of eight, once by a hair; here the weakest deciding
comparison of the four chains has a corrected p of 3 in a million.

**It took two tests.** In the first, five of eight chains pass all comparisons, but the plan's own safeguard made the gate void, so nothing was claimed. The second one, with eight new chains and the same system, counts the safeguard where the gate decides.

**The system that remembers what it finds out gets further than the same system without a memory**, in all eight pairs, by 3 points of 100. **And it comes to rest again**, at 70% of the sealed quantities; RSI-12 had come to 62%. There is no take-off.

![Share of the sealed quantities found out, by level](results/registered/growth.svg)

*How many of 7,994 sealed quantities the system finds out with 100,000 units each, about 10 milliseconds of computing. Thin lines: single chains. First registered test; the second looks the same.*

* [`PLAN.md`](PLAN.md), [`PLAN_2.md`](PLAN_2.md): what was tested, the gates and the predictions, each committed before its runs, with the record of the runs.
* [`results/registered/`](results/registered/), [`results/registered-2/`](results/registered-2/): the outputs of the two registered tests, their reading and its re-check.
* [`results/development/README.md`](results/development/README.md): how it came about, with what failed.
* [`../rsi12/README.md`](../rsi12/README.md): the system that this one is built on.

## What is new

RSI-12 is given a quantity that it can ask for: it names values for the variables and is told the value, and it has to find out what the quantity is made of. The quantities are the rates at which the substances of published models of living cells change, with 2 to 300 variables. It takes a question apart by rules that it
has found itself, makes its own successor, and came to rest at 62%.

It kept the *steps* by which it finds things out, and forgot *what* it had found. A rate law with eleven variables cost it 20,000 units, and the next time, with other variables, 20,000 again. Yet that is what such models are made of: whole pieces that come back.

**The memory of wholes** (`core/wholes.c`, `core/recall.c`, `memory.py`). Every question that is found out, the quantity itself and every part of it on the way, is written down as a *form*: an expression over places instead of variables. To a form belongs a *print*: what its values do when one place after the other is
moved while all others stand alike. It does not depend on what the variables are called, nor on a factor or a term. A new question gets such a print for a few hundred units, and a table says whether anything known has the same. If so, the system finds out which variable stands at which place, and tries the form at sixteen
points where nothing is alike. To look something up costs the same with ten forms and with ten thousand.

So the frame is open at this one place. RSI-12 had three kinds of things to do with a question, and the session had written them. Here **everything that is found out is one more thing that can be done**, and nobody but the system adds to it. When a rule takes a question apart, the system first looks whether what is left is known, and
goes where that leads.

**An answer is tried before it is given**, at 16 to 64 new points. If it fails, only the parts that are wrong are given up.

Everything else is as in RSI-12: a mind explores the world of life; out of the archive of what it met a new mind is made; how it explores and learns is up to its settings, 21 by now, which it changes itself by its notes of what paid; the best of 96 tries explores next. At birth a mind knows no rule and no form.

**Four kinds of chains** are compared, with the same units, tries, seeds and panels. `open` remembers what it finds out; `closed` is the same program with the memory switched off. `open-small` and `closed-small` live in a sixteenth of the world of life, whole models drawn by lot.

## Results

The registered tests ran on GitHub's machines, the first from commit `ff559a8` (workflow run 51414950067), the second from commit `13744f0` (workflow run 51453659213). A run before them was void: the code failed after 40 minutes, before any exam. All numbers are those of the two `reading.json`, made by `read.py` from the raw outputs beside them.

**1. Three rounds in a row.**

The second registered test decides. In the columns R2(g) stand the tries, of 96, with which the new improver, the old one, and the old one with everything on top that the change had cost beat the parent. In the columns R1(g) stand the points by which the new mind is ahead of the mind before it and of one long generation
with the whole budget, on panel S1 (on panel S2). ✗: does not hold by the plan's rule.

| Chain | R2(1) | R1(2) | R2(2) | R1(3) | R2(3) | R1(4) | R2(4) | R1(5) | rounds in a row |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 201 | 60 / 26 / 60 ✗ | +19.4, +0.6 (+14.3, -0.3) ✗ | 58 / 1 / 0 | +4.9, +5.8 (+5.3, +5.4) | 50 / 0 / 0 | +1.9, +0.6 (+2.5, +1.1) ✗ | 59 / 41 / 57 ✗ | +1.2, +8.2 (+3.0, +7.8) | 1 |
| 202 | 42 / 3 / 14 | +18.5, +9.9 (+14.3, +7.5) | 45 / 5 / 6 | +0.4, +3.2 (+3.3, +6.1) ✗ | 41 / 0 / 0 | +6.4, +11.1 (+5.2, +10.0) | 52 / 2 / 4 | +2.0, +12.7 (+1.8, +10.0) | 2 |
| **203** | 44 / 16 / 22 ✗ | +7.4, -0.2 (+6.6, -1.2) ✗ | 51 / 0 / 0 | +6.9, +4.3 (+6.2, +1.8) | 48 / 0 / 0 | +2.9, +7.2 (+4.5, +6.0) | 46 / 1 / 1 | +1.6, +6.7 (+2.2, +5.1) | **3** (2 to 4) |
| **204** | 58 / 3 / 17 | +11.8, +3.2 (+11.1, +2.7) | 42 / 0 / 0 | +9.2, +9.2 (+7.8, +7.6) | 39 / 2 / 1 | +1.8, +13.4 (+1.8, +9.4) | 28 / 44 / 38 ✗ | +0.4, +7.3 (+1.2, +6.3) ✗ | **3** (1 to 3) |
| 205 | 49 / 0 / 2 | +10.5, +1.5 (+7.5, +0.1) ✗ | 36 / 10 / 21 ✗ | +7.1, +2.0 (+6.8, +2.1) | 43 / 2 / 4 | +3.1, +11.8 (+2.8, +7.8) | 52 / 0 / 0 | +2.2, +4.1 (+3.1, +3.5) | 2 |
| **206** | 69 / 1 / 8 | +11.9, +6.4 (+9.2, +4.1) | 55 / 0 / 0 | +9.2, +4.5 (+8.0, +1.9) | 44 / 1 / 0 | +1.7, +3.3 (+3.3, +3.9) | 33 / 1 / 0 | +1.9, +5.7 (+1.4, +5.3) | **4** |
| **207** | 50 / 1 / 9 | +19.8, +6.4 (+15.2, +5.2) | 50 / 0 / 0 | +2.5, +4.0 (+2.4, +2.8) | 57 / 1 / 1 | +3.4, +8.3 (+4.1, +7.1) | 64 / 7 / 4 | +0.4, +8.8 (+2.2, +7.6) ✗ | **3** (1 to 3) |
| 208 | 51 / 13 / 33 ✗ | +13.0, -1.3 (+9.9, -2.6) ✗ | 37 / 0 / 0 | +7.9, +6.6 (+7.2, +5.7) | 39 / 11 / 16 ✗ | +3.0, +9.6 (+2.8, +8.1) | 54 / 1 / 2 | -1.1, +8.2 (-0.3, +6.2) ✗ | 1 |

Of the 32 rounds 20 hold: 4, 6, 6 and 4 of 8. What broke the others:

* **At the first level experience is worth as much as a better improver.** One long generation came as far as mind 2 in four chains (201, 203, 205, 208), and in three the new improver is not shown to be better than the old one with everything on top (201: 60 tries to 60; 203: 44 to 22; 208: 51 to 33). Chain 203 passes all the same, by rounds 2 to 4.
* **A mind was hardly better than the one before it**: mind 3 in chain 202, and mind 5 in 204, 207 and 208, where little is left to learn. In 201 one long generation came as far as mind 4, too.
* **Later, too, the old improver was sometimes as good**: in round 4 of 201 with everything on top (57 tries to 59), and in round 4 of 204 even without (44 to 28). In round 2 of 205 and in round 3 of 208 the new one was ahead of the old one with everything on top, 36 to 21 and 39 to 16, but not by enough.

**How sure is it?** In the rounds that make up the claim the largest corrected p is 3 in a million (chain 203, mind 5 against mind 4), and the smallest lead 1.4 points, where the plan asks for one. The correction counts 393 deciding tests, those of all protocols since RSI-7.

**The nulls.** The new improver against itself under other seeds, 24 times, and the old improver after a change by lot, 24 times: R2 never passed. A mind against itself under another seed, 32 times: R1 never passed. A mind after a change by lot: R1 passed twice in 32, at level 2 (+1.6 and +1.4 points); a tenth is allowed.

**The first test, which claims nothing.** All its comparisons are here, because they say the same thing about eight other chains.

| Chain | R2(1) | R1(2) | R2(2) | R1(3) | R2(3) | R1(4) | R2(4) | R1(5) | rounds in a row |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **101** | 58 / 5 / 12 | +15.9, +7.5 (+13.2, +6.4) | 58 / 0 / 0 | +7.7, +4.5 (+6.8, +4.6) | 59 / 2 / 7 | +2.2, +13.7 (+2.0, +9.5) | 49 / 1 / 1 | +1.4, +7.7 (+3.0, +6.4) | **4** |
| **102** | 45 / 14 / 33 ✗ | +15.2, -4.0 (+11.6, -3.0) ✗ | 49 / 0 / 0 | +9.9, +6.1 (+9.7, +4.9) | 51 / 0 / 0 | +2.6, +8.8 (+3.0, +6.4) | 51 / 0 / 0 | +3.7, +9.2 (+4.0, +7.2) | **3** (2 to 4) |
| 103 | 38 / 0 / 8 | +17.1, +0.1 (+12.3, +0.1) ✗ | 56 / 2 / 4 | +2.9, +4.4 (+4.2, +2.6) | 70 / 0 / 0 | +6.4, +9.0 (+5.3, +6.5) | 9 / 0 / 0 ✗ | +1.1, +10.2 (+2.4, +7.4) ✗ | 2 |
| **104** | 36 / 1 / 0 | +15.9, +6.8 (+14.6, +6.4) | 33 / 0 / 0 | +3.8, +6.9 (+3.6, +6.6) | 37 / 2 / 1 | +3.2, +2.9 (+3.6, +2.7) | 32 / 4 / 5 | +0.2, +8.5 (+1.2, +6.2) ✗ | **3** (1 to 3) |
| **105** | 48 / 0 / 6 | +12.9, -1.5 (+10.2, -1.0) ✗ | 40 / 0 / 0 | +8.5, +4.0 (+6.5, +4.4) | 54 / 8 / 17 | +3.2, +5.2 (+3.9, +6.4) | 44 / 2 / 6 | +1.5, +10.4 (+2.3, +6.9) | **3** (2 to 4) |
| **106** | 48 / 3 / 19 | +19.1, +9.4 (+13.8, +5.4) | 47 / 0 / 0 | +5.7, +7.1 (+5.9, +5.2) | 33 / 0 / 0 | +3.0, +6.4 (+3.4, +5.1) | 51 / 10 / 10 | -0.0, +9.7 (+0.2, +6.9) ✗ | **3** (1 to 3) |
| 107 | 38 / 29 / 60 ✗ | +21.9, +5.9 (+16.1, +3.4) | 49 / 0 / 0 | +7.6, +2.7 (+8.6, +3.9) | 49 / 0 / 0 | +3.1, +9.2 (+3.1, +8.3) | 12 / 0 / 1 ✗ | +0.2, +6.3 (+0.1, +3.7) ✗ | 2 |
| 108 | 55 / 2 / 10 | +10.3, +0.7 (+9.5, +0.3) ✗ | 62 / 2 / 13 | +4.5, +10.7 (+5.5, +8.4) | 55 / 4 / 2 | +3.4, +15.7 (+3.4, +11.6) | 8 / 0 / 1 ✗ | +0.5, +9.4 (+0.8, +7.4) ✗ | 2 |

Five chains have three rounds in a row or four. But the plan said: a gate that passes one of its nulls in more than a tenth of the cases is void. "A mind after a change by lot" passed R1 in 9 of 40, seven times at level 1. There the mind before is the mind of birth, which knows no rule at all, and among as many rules by lot some hold: it gained 3 to 10
points by them. (In the second test this happened at level 1 in all eight chains; there it is reported and does not count, since no round needs mind 1 to be better than birth.) The session had written that null into the plan without thinking of this, and the program that read the test did not apply the rule and printed the claim. The session noticed when it held
the reading against the plan. Nothing of the system was changed between the two tests.

**2. The memory pays, and by less than expected.** The open system is ahead of the closed one in all eight pairs, by 1.6 to 5.3 points on S1 (corrected p at most 0.0003) and by 1.6 to 5.2 on S2. This and the next point are from the first test, which had chains without a memory.

| Found out, % of 7,994, mean of the chains | birth | mind 1 | mind 2 | mind 3 | mind 4 | mind 5 |
| --- | --- | --- | --- | --- | --- | --- |
| **open**, 100,000 units | 25.6 | 43.7 | 58.6 | 64.9 | 68.3 | **69.7** |
| the same, second test | 25.6 | 46.1 | 59.1 | 65.0 | 68.2 | **69.7** |
| lowest and highest chain, first test | | 38.0 to 51.6 | 53.6 to 61.7 | 61.2 to 66.5 | 66.2 to 69.9 | 68.6 to 70.5 |
| **closed**, 100,000 units | 25.6 | 38.9 | 55.4 | 62.3 | 65.1 | **66.5** |
| one long generation with the budget of the open chain | | | 55.5 | 59.3 | 60.1 | 61.6 |
| open, 1,000,000 units | 64.3 | 64.4 | 70.9 | 74.7 | 77.2 | 78.5 |
| closed, 1,000,000 units | 64.3 | 64.0 | 70.3 | 73.1 | 74.6 | 75.6 |

RSI-12 had come to 62.3% on the same quantities with the same purse, with a seventh of the units along its chains. Its mind of birth found out 9.6%, this one 25.6%: that much was changed in the program itself while the memory was built, and it is not the system's own work.

Where the memory pays is in what an answer costs. Within 1,000 units, too few for any search, the last open minds find out 9.7% of the sealed quantities and the closed ones 2.4%; within 10,000 units 44.5 and 40.4%. To find out 30% of all quantities the open minds need a 28th of what the mind of birth needs, the closed ones an 18th.

| Variables | 2-3 | 4-5 | 6-7 | 8-10 | 11-15 | 16-20 | 21-30 | 31-50 | 51-100 | 101-300 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sealed quantities | 336 | 717 | 900 | 1,278 | 1,610 | 913 | 876 | 717 | 483 | 164 |
| birth, 100,000 units | 67% | 65% | 57% | 41% | 19% | 2% | 0% | 0% | 0% | 0% |
| open, mind 5 | 88% | 84% | 83% | 78% | 71% | 71% | 58% | 49% | 53% | 16% |
| closed, mind 5 | 87% | 81% | 78% | 72% | 67% | 66% | 56% | 47% | 52% | 31% |
| open, mind 5, 1,000,000 units | 92% | 89% | 90% | 87% | 79% | 79% | 67% | 56% | 58% | 86% |

With more than 100 variables the closed system is ahead at 100,000 units. To look whether every part is known costs something for each, and there the purse is short.

**3. It is not simply the world that holds it back.** The plan had expected that the open system loses much more than the closed one in a world of a sixteenth of the size, and does so in at least three of four seeds. It does in two (101 and 102). In the small world the open chains end at 65.9%, 3.8 points lower than in the whole one, the closed ones at 65.1%, 1.4 points lower. In seed 104
the closed system lost more. So hypothesis 3 is not claimed.

**4. It comes to rest.** r, the growth of the efficiency over the growth of all effective units spent, is 0.58, 0.12, 0.09 and 0.03 in the four rounds of the first test and 0.47, 0.12, 0.09 and 0.02 in the second. At 1 it would feed itself. There is no take-off.

**5. Another field.** Of 133 laws of physics and dynamics, which no mind met while it learnt, birth finds out 77%, the last open minds 76%, the last closed ones 71%. What is learnt about cell models does not help there, and what is remembered does no harm.

**6. Right and wrong.** In the exams of both tests with 1,000,000 units the minds gave about 1.47 million answers; 131 were wrong.

**The predictions.** Those of the second plan all came true. Of the first plan's, right were: that the comparisons of R3 hold in two to five chains; those about R2 in rounds 1 to 3 and about every R1; no take-off, and all values of r; where the closed chains end; physics; that fewer than one answer in 500 is wrong. **Wrong:** that hypothesis 1 would hold in the first test, and that a
change by lot would pass R1 at most three times; that the open minds 3 to 5 would find out 67 to 84% (65 to 70); that the open system would be 5 to 14 points ahead of the closed one (3) and lose 6 to 17 points in the small world (4), and so hypothesis 3; that R2 would hold in at least six chains in round 4 (five).

## What the chains made

* **Forms.** 16,219 to 31,148 a chain, with one to more than 180 places; 2,562 to 6,169 of them were known again at least once, 47,000 to 92,000 times in all. 1,881 forms are the same in all sixteen chains. The most used are what one would write down first: `a*b`, `1/a`, `a*b*c`, `a/b`, then the saturation curve `a/(1 + b/c)`, `a*b*log(c/d)` (a voltage by Nernst's law), and
  `1/(1 + (a/b)^c)`, Hill's curve, which the system writes as `1/(1 + exp(log(a/b)*c))`. Among them is a rate law of ten variables, for a reversible reaction with two substrates and two products. To find it out took up to 313,000 units; to know it again takes some hundreds. All sixteen chains have it, and used it 118 to 645 times each.
* **Rules.** 72 to 162 in the last minds of the open chains, more than ever in RSI-12 (29 to 56), and up to 10 joins; 3 to 12 concepts in the tongue.
* **Changes of itself.** In all sixteen open chains thin evidence is trusted more (`doubt` from 1 to between 0.10 and 0.31) and the order of acts is shaken less (`noise`); in fifteen of them more rules are tried for one question (`most`), a split that is good enough is taken sooner (`good`), and less is spent on a single quantity (`purse`). The eight closed chains agree on
  three things: trust thin evidence, study rules out of turn more often, and ask more about small quantities. An open mind has less use for studies.

## Checked once more

`results/registered/recheck.json` and `results/registered-2/recheck.json`, made by `recheck.py` without the reader and its statistics: the 144 and 128 deciding tests, counted again from the raw files, are the same, and so are the nulls. The minds of all sixteen open chains, read back from their files with everything that they remember and examined again on
another machine, give the same outcome with the same number of units in all 71,120 cases. The 7,617 answers that the last minds give on another sealed part, taken as text and worked out at 400 new points each, agree with the published formulas in all cases. The first three levels of chain 105, made again on another machine, came out the same in all 288 tries but
for one unit in one of them: the linear algebra of the two machines gives settings that differ in the last bit.

## Limits

* **Four of eight.** Three rounds in a row are something that this system does in about half of its lives, not reliably. And they had to be made to fit: between birth and rest there is room for about four rounds, and the sizes of the levels were chosen on open quantities so that they lie there.
* **Two tests for one claim.** The second is a test of its own, with its own plan and chains, and all comparisons of both are counted in the correction. But it would not exist if the first had passed.
* **The memory lives on relatives.** None of the sealed quantities is the same function as an open one; 40,298 were left out for that reason. But pieces of them are, and that is what the memory finds. In a world where nothing comes back it is worth nothing: physics gains nothing.
* **The session's own yardstick was too kind.** The rehearsals were judged on other curated models. There the open system was 5 to 11 points ahead, on the sealed quantities 3. Curated models are closer relatives of one another than of the others. The predictions rested on that and were too high.
* **Two faults of the session.** A study within a study had spoilt the experience of all open chains for as long as they existed, and nothing had shown it until a run failed ([`results/development/README.md`](results/development/README.md)). And the first plan counted a null where it is none, and had to be followed all the same.
* **The frame is still the session's, but for one place.** What a form is, what its print is, that it is looked up first; the kinds of acts, the four places, 21 settings and notes about them. The system fills the memory, it did not invent it.
* **Exact values, and it may ask for any.** Measurements have noise. The formulas were written by people; nothing about life was found out that was not known.
* **The sealed quantities have been read three times by now**, by programs and by no person. Every reading is counted in the correction.
* **It is no intelligence explosion.** The memory has lifted the height at which the growth rests by three points, and it rests again: r falls below a seventh in the second round.

## Reproducing it

```sh
python -m unittest rsi13.tests.test_core                                                                  # the core, the memory, learning, gates, world
export RSI13_REGISTERED=1                                                                                 # the sealed quantities are refused without it
P=rsi13/runs/registered.json
python -m rsi13.run chain --kind open --seed 101 --plan $P --out out                                      # one chain (28 to 59 minutes on 4 cores); kinds: open, closed, open-small, closed-small
python -m rsi13.run arms --kind open --seed 101 --level 2 --given out --plan $P --out out                 # the tries of R2 at one level (12 minutes at level 1, up to 110 at level 4)
python -m rsi13.run once --kind open --seed 101 --given out --plan $P --out out                           # one long generation for every level (31 to 62 minutes)
python -m rsi13.run exams --kind open --seed 101 --given out --plan $P --out out                          # R1 and all other exams (6 to 22 minutes)
python -m rsi13.read rsi13/results/registered                                                             # every number of the first reading, from the outputs in this repository; registered-2: of the second
python -m rsi13.recheck rsi13/results/registered                                                          # its decisions and nulls, by other code; with a whole run, minds and all, also the exams and the answers as text
python -m rsi13.figure rsi13/results/registered/reading.json growth.svg
```

On GitHub's runners: push a branch `rsi13/run-<name>` that holds `rsi13/runs/<name>.json` (`.github/workflows/rsi13-runs.yml`); each of the two registered tests took a little over three hours. A C compiler (`gcc`) is needed, and nothing beside NumPy. The repository keeps, of the minds, the last one of the best chain of each test with everything that it remembers (`pack.py`).
