# RSI-8: the improver is what gets improved

Opened on 2026-12-21 (UTC) by instructions 39 and 40 of [`rsi6/OWNER_DIRECTIVE.md`](../rsi6/OWNER_DIRECTIVE.md).
RSI-7 improved a search rule as a solver and found that the rule did not become a better improver.
RSI-8 makes the improver the object that is improved: a rule of the same 171 numbers, scored on
small fixed jobs of improving solver rules, that searches for its own successor on that criterion.
It runs on RSI-7's engine and C core ([`rsi7/`](../rsi7/README.md)) and adds no mechanism to the core.

## The result in brief (misses first)

One protocol ran on 2026-12-21 (UTC): [`PLAN.md`](PLAN.md), fixed and pushed (commit `f8ea0fe`)
before its runs. Every number below is in the tables of
[`results/registered/README.md`](results/registered/README.md), written by code from the records.
An advantage is in RSI-7's unit (the squashed difference of scores in family-scale units);
positive favours the first named.

**By the plan's rule the claim does not hold. It has two parts, both swap tests (the same job and
budget, only the improver exchanged): the first holds, the second does not.**

1. **B1, the improver as the maker of its successor, does not hold.** Given the same improver to
   improve and the same budget, the improver after six generations hands on a better improver
   than the starting improver does by +0.016. The sign is the same in each of the six loops
   (+0.006 to +0.026), but over the 18 cells of artifact and seed the exact test gives 0.069
   (0.138 after Holm's correction in the family that counts the earlier protocols). The six loops
   share the starting improver's 18 searches, so their agreement is not six independent
   confirmations; the test over cells is the one that accounts for that. The advantage lies in
   one artifact: +0.046 when the improver to improve is RSI-7's final rule (a poor improver),
   +0.008 from the designed rule and -0.007 from its degraded copy. The plan said beforehand
   that eighteen cells cannot show an advantage below about 0.02; +0.016 is such a case, so the
   test leaves open whether the advantage is real. It is not shown. Against separable CMA-ES as
   the searcher the same improvers do hold (B1b: +0.026, exact p 0.0024, 0.020 after Holm, six
   loops of six).
2. **A1, the improver at its job, holds.** After six generations of searching for its own
   successor the improver hands on better solvers than the improver it started from: +0.116 on
   400 improving jobs on sealed families that no search and no gate saw (item-level p below
   0.0001; six loops of six, each between +0.101 and +0.125), and +0.124 against separable CMA-ES
   as an improver (A1b holds). In RSI-7 the rule after eight generations was a slightly worse
   improver than the rule it came from (-0.0082). Here the improver is what is selected, on
   improving, and it gets better at it.
3. **Who searched made no difference, and every arm ended at the same level.** The arm in which
   the starting improver did all the searching ended at +0.124 over the starting improver, the
   arm in which separable CMA-ES searched at +0.121, the ternary arm at +0.124: all 24 loops lie
   between +0.09 and +0.16. The recursive arm is behind the frozen arm by 0.015 (A3: five loops
   of six negative; item-level p 0.0021) and level with the hand-written searcher (A4: -0.006).
   The gain comes from selecting the improver on improving. That the improver does the selecting
   itself added nothing that these tests can see.
4. **The gain went on after generation 2 and had stopped in the recursive arm by generation 6.**
   The recursive arm's advantage over its start was +0.054 after generation 2, +0.106 after
   generation 4 and +0.116 after generation 6; four of its six loops adopted a candidate in
   generations 4 to 6, and four of the six stood after generation 6 exactly where they stood after
   generation 4. In generation 6 none of its loops adopted a candidate: its candidates were then,
   on average, 0.007 better than the incumbent at the gate (0.043 in generation 1). In the other
   three arms 5 of 18 loops still adopted one in generation 6, three of them in the arm where
   separable CMA-ES searches; six generations do not show where those arms would stop. A_late (generation 6 against generation 2: +0.068, six
   loops of six, item-level p below 0.0001) passes both of its tests and **by the plan's rule
   does not hold**, because the reading took CPU from figures measured one improver after
   another while the machine's speed drifted (ratio 0.86). The supplement of
   [`PLAN_CPU.md`](PLAN_CPU.md) measured it interleaved: 1.009. The plan let the reading use
   figures that were not interleaved, which was the session's mistake; the registered verdict is
   left as it is and the supplement is reported beside it.
5. **The gain is bound to the size of job the improvers were selected on.** At RSI-7's full-size
   improver test (twelve times the budget, four times the dimension) the improvers of the
   recursive arm are level with the starting improver (C1: +0.0002, three loops of six), and the
   solvers they hand on there are no better on new instances of the sealed panel of other kinds
   (D1: -0.003). They are not worse either, which RSI-7's own rules were on the same test
   (-0.0082). That test, run again here, repeats RSI-7's recorded rows for the starting improver
   and for separable CMA-ES to the last digit.
6. **The ternary arm did what the continuous arm did.** With connections restricted to -1, 0 and
   +1 and one gain a unit, the improver reached +0.124 over the starting improver (A_tern holds,
   six loops of six); it is not ahead of the continuous arm by the plan's rule (+0.016, four
   loops of six). Its searches switched on 27 to 78 of the 152 possible connections (the start
   has 2). At full size it is level with the starting improver as well (C_tern: -0.0004).

Against the plan's predictions: A1 and A1b were predicted to hold and do (+0.116, inside the
predicted 0.05 to 0.15); A3, A4 and D1 were predicted not to hold and do not; B1 was expected not
to hold and does not, though its sign is positive in every loop; A_tern holds and A_tern_rec does
not, as predicted. One prediction was wrong: the gain did not stop after generation 2, as it had
on the development seed.

## What it is

**The object.** An improver is a search rule of RSI-7's frame: 171 numbers that set, from what a
search has seen so far, how its candidates are weighted and how far the next ones are sampled
(`rsi7/README.md`). RSI-7 scored such a rule on the problems it solves. RSI-8 scores it on another
job: improving rules.

**A level-1 episode** (`episodes.py`) is one small job of that kind, fixed in everything but the
improver: a solver rule to start from (a blank rule half of the time, otherwise a mixture of the
designed rule and a blank one), three problem families, six fresh problems for each of eight
generations, the random numbers of the search, and 30 further problems on which the product is
scored. The improver runs RSI-7's meta-step on it (10 candidate solvers a generation, 80 in all)
and hands on a solver. Two improvers given the same episode are compared by what they hand on: the
mean over the 30 problems of the squashed difference of scores in family-scale units (RSI-7's
unit; `versus`). Products are compared with each other and not with the episode's start, because
against a blank start every competent product looks alike (development, pilot 1). An episode costs
about 0.1 CPU-seconds.

**A level-2 search** (`loop2.l2_step`) looks for a better improver: 12 candidate improvers a
generation for 10 generations; a candidate's value is the mean, over three episodes that are the
same for every candidate of the generation, of its product against the incumbent improver's
product. The search is itself run by a rule, and in the arm `rec` by the incumbent improver: the
rule is applied to the problem of finding a rule that is better at improving rules. The search's
mean is the candidate.

**The gate** (`loop2.l2_gate`): the candidate's products against the incumbent's on 250 fresh
episodes, 150 on the train families and 100 on the two development families, which no level-2
search sees. The candidate replaces the incumbent when the mean of the two tiers' means is in its
favour with p < 0.05 (sign-flip test) and the development tier's own mean is in its favour.

**Arms.** `rec`: the current improver searches. `tern`: the same in the ternary frame. `fix_init`:
the starting improver searches at every generation and is never replaced as the searcher.
`hand:sepcma`: separable CMA-ES searches. The arms of a loop seed see the same episodes and random
numbers and make the same number of episode runs (390 of search and 500 of gate a generation).
Every loop starts from RSI-7's designed rule.

**The ternary frame** (`tern.py`; the reference of instruction 40). The matrix-multiplication-free
language model of Zhu et al. (arXiv 2406.02528; Nature Computational Science, 16 December 2026)
restricts the weights of its dense layers to -1, 0 and +1 with a scale. The same form is given
here to the improver's 152 connections: a connection is absent, excitatory or inhibitory, every
unit has one real gain (19 gains), and the 19 biases stay real. What a search moves is a vector of
190 latent numbers; a connection is on when its latent's size passes 0.5, so which connections
exist is part of what a search changes. The starting rule has two connections and computes
exactly RSI-7's designed rule. The core executes a ternary rule as the same 171 numbers, so the
arm tests the form of the connections, not a saving of compute. The other element of that model, a
recurrent state in place of attention, the frame already has (one leaky sum a coordinate).

## What follows for the hypothesis

**The first half is now shown at the level of the mechanism, from a competent start.** RSI-7
selected a solver and found a slightly worse improver. RSI-8 selects the improver, on improving,
and finds a better one: on families nobody searched on, in six loops of six, to nearly the same
level in each. What changed between the two is the object of selection and its criterion, not the
amount of search.

**The second half is not shown.** Three readings bear on it. B1 is positive, small and short of
its test. A3 is negative in five loops of six: the arm in which the improved improver did the
searching ended slightly behind the arm in which the starting improver did all of it. And the arm
in which a hand-written rule searched ended level with both. Were the improved improver a
materially better maker of improvers, the recursive arm would have ended ahead of the other two.
It did not.

**What the records point to as the limit.** The six loops of the recursive arm end within +0.10
to +0.125 and all 24 within +0.09 to +0.16, whoever searched, and in generation 6 the recursive
arm's searches no longer found what the gate could confirm. A level that four different searchers
reach in six generations, and that the recursive arm stopped moving from, looks like a property
of what is searched (a rule of 171 numbers, judged on jobs of 80 candidates) more than of who
searches. That would be RSI-7's finding one level up, the frame setting the level; six
generations do not prove it, since some loops of the other arms were still moving. If it is so,
a loop that can only move the same 171 numbers will not pass that level however the numbers are
selected, and a larger test of B1 alone would settle a verdict about +0.016 without changing the
picture. The step that would test more is to let the thing that sets the level change under the
same gates: the improver's own structure (what it reads, how much state it keeps), or jobs that
grow harder as the improver does. Neither is tried here.

## What it is and is not

* **One protocol, six loop seeds, one machine.** The claim's family counts the seven comparisons
  of RSI-7's three protocols (Holm's correction over nine). Nothing here is replicated on a
  second set of seeds.
* **A small object and a small job.** The improver is 171 numbers. Its job is to improve a solver
  rule with 80 candidates on six problems a generation, in dimensions up to 32, on analytic
  families. Reading 5 shows that what it learned does not carry to a job twelve times as large.
* **The sealed analytic families have now been test material four times** (RSI-7's three
  protocols and this one), never material of a search or a gate. The panel of other kinds was
  read here on new instances of the same categories.
* **Both changes are the working session's, not the system's** (`PLAN.md`, "What the system did
  not make itself"): the level-2 loop and its criterion, and the ternary frame, which the Owner's
  reference of instruction 40 proposed.
* **The ternary arm is not the language model it refers to.** It takes the form of that model's
  connections and tests it as a form for the improver; the core executes a ternary rule as the
  same 171 numbers, so no saving of compute is measured, and nothing here is a claim about
  language models or neuromorphic hardware.
* **Nothing here improves without bound**, and nothing here is evidence about artificial general
  intelligence.

## Reproduce

Python 3.13, NumPy 2.5.3, scikit-learn 1.9.1 (for the data sets it ships) and a C compiler.

```bash
export PYTHONPATH=$PWD
python -m unittest rsi8.tests.test_core                      # 13 tests, a few seconds

# the registered test (rsi8/PLAN.md), from a checkout of its commit f8ea0fe; two processes at a time,
# about three and a half hours on two cores
python rsi8/results/run_queue.py out CHECKOUT

python -m rsi8.experiments.reading --root out/rsi8_registered --seeds 1 2 3 4 5 6 --generations 6 --early 2 \
    --out out/rsi8_registered/reading.json
python -m rsi8.experiments.tables out/rsi8_registered/reading.json      # the tables of results/registered/README.md
python -m rsi8.experiments.plot_swap out/rsi8_registered/reading.json --out swap.png

# the supplement (rsi8/PLAN_CPU.md): the 38 improvers of the level-1 swap, interleaved, on its first 100 episodes
L=out/rsi8_registered/loops
IMP="m0=$L/loop_rec_seed1.json:0"
for s in 1 2 3 4 5 6; do IMP="$IMP rec$s=$L/loop_rec_seed$s.json:6"; done
for s in 1 2 3 4 5 6; do for g in 2 4; do IMP="$IMP rec${s}g$g=$L/loop_rec_seed$s.json:$g"; done; done
for s in 1 2 3 4 5 6; do IMP="$IMP tern$s=$L/loop_tern_seed$s.json:6"; done
for s in 1 2 3 4 5 6; do IMP="$IMP fix$s=$L/loop_fix_init_seed$s.json:6"; done
for s in 1 2 3 4 5 6; do IMP="$IMP hnd$s=$L/loop_hand-sepcma_seed$s.json:6"; done
for k in 0 1; do
  python -m rsi8.experiments.cpu_interleaved run --out out/rsi8_registered/cpu_interleaved_$k.json --pool sealed \
      --episodes 100 --key 1 --part $k --parts 2 --improvers $IMP --hand sepcma &
done; wait
python -m rsi8.experiments.cpu_interleaved read --parts "out/rsi8_registered/cpu_interleaved_?.json" \
    --registered out/rsi8_registered --seeds 1 2 3 4 5 6 --out out/rsi8_registered/cpu_interleaved.json
```

A run depends on its arguments only, not on the number of threads. Across machines a different
compiler or C library can change the last bit of a logarithm, and a search amplifies that, so the
committed records repeat exactly only where they were made; elsewhere a run is a replication.

## Layout

| Path | What it holds |
| --- | --- |
| `PLAN.md` | the registered test, fixed before its runs (commit `f8ea0fe`) |
| `PLAN_CPU.md` | the supplement that measures CPU with the improvers interleaved, fixed after the reading and before its run |
| `episodes.py` | a level-1 episode and the paired measure of two improvers' products |
| `loop2.py` | a level-2 search, its gate, the loop and its arms |
| `tern.py` | the ternary frame |
| `experiments/run_loops.py`, `swap.py` | the loops and the two swap tests |
| `experiments/reading.py`, `tables.py`, `plot_swap.py` | the registered reading, its tables and its figure |
| `experiments/cpu_interleaved.py` | the supplement's measurement and its check against the registered scores |
| `results/run_queue.py` | the commands of the registered test, as they were run |
| `results/registered/` | every record of the registered test, the reading, its tables and figure, the supplement |
| `results/development/` | what was tried before the plan was fixed (train and development families only) |
| `tests/test_core.py` | `python -m unittest rsi8.tests.test_core` |
