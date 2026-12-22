# RSI-9: a learner that writes its own next part

Opened on 2026-12-22 by instructions 41 to 43 of [`rsi6/OWNER_DIRECTIVE.md`](../rsi6/OWNER_DIRECTIVE.md). RSI-7
and RSI-8 improved a vector of 171 numbers. RSI-9 is a general learner of byte streams, which is anything that
can be put into a file, and it is made of short programs that are themselves strings of bytes. So the one thing
it can do, predict what comes next, is also how it writes its next parts and how it judges them. A change that makes
it a better learner makes it a better author of the next change; that is the loop under test.

## The result in brief

One protocol ran on 2026-12-22: [`PLAN.md`](PLAN.md), pushed (commit `84e46bf`) before its runs. It tests the system on 22 kinds of
real data that no part of it had met, with sixteen lives of 128 days in each of four arms. An advantage is the per cent of bits saved
on the unseen half of a stream. Every number is in [`results/registered/README.md`](results/registered/README.md), written by code
from the records; a second program that shares no code with the first gives the same readings
([`recheck.txt`](results/registered/recheck.txt)).

> **A defect was found after this reading.** An author of more than 24 slots, which every learner of the arm `self` is from its fourth
> day on, lost its place in its record when it was asked or wrote. By the plan's own words the run is void as a test of the system it
> describes. The test is repeated with the repair and sixteen new lives ([`PLAN_2.md`](PLAN_2.md)). What follows is what the system with
> the defect did; the defect was on the first side of every comparison, so points 1 to 3 in particular may be its work.

**By the plan's rule the claim held (A1, B1 and B2), and the recursion paid (C1). It did not beat a rule a person wrote, and there was
no take-off.** What did not hold comes first.

1. **The learner's own writing does not beat hand-written variation; it is behind it** (C2 -0.8%, E1 -0.9%: behind in 15 and 14 of 16
   lives, on 15 and 16 of 22 kinds). One kind makes most of the mean, the log of an agent in a maze (-16.6%); the median kind is at
   -0.4%, and the test over kinds sees no difference (p 0.45). The plan had left the sign open, since in the rehearsals the learner was
   a little ahead (up to +0.9%). So the system reached, from nothing, about what a person's rule of crossing and mutating lines
   reaches, and not more. Why the rule is ahead is open. Given the record of a life with hand-written variation, the same author does
   as well as the rule (+0.3%), which points to the record and not to the author; but that comparison was made after the reading, most
   of it is the maze again, the development streams do not show it, and the two sorts of record are equally varied
   ([`after_reading.json`](results/registered/after_reading.json)).
2. **Growth goes on at an even pace, and that is no take-off.** Every doubling of its age made the system 0.3% better (D2 holds: +0.36,
   +0.21, +0.33, +0.27 and +0.36 from day 4 to day 128), and each doubling takes twice as many days as the one before. Its lead over the
   system with a frozen author does not widen (D3 does not hold: +0.07% a doubling, 9 of 16 lives).
3. **Two things are used up after four days.** The author's skill: a useful line of another life costs the author of birth 25 bits, the
   author of day 4 16.6 and the author of day 128 16.5. And the room: every learner is full, with 31 slots, on day 4 (three of the
   controls on day 5).
4. **A1 holds.** After its life the system acquires never-met kinds better than at birth: +8.8%, on 22 of 22 kinds, in 16 of 16 lives.
5. **B1 and B2 hold: the modified mechanism is better at producing the next modification.** The same learner to rewrite, the same record
   to read, the same computing; only the author differs. The learner of day 128 makes better copies than the learner of birth, +4.6%
   (22 of 22 kinds, 16 of 16 lives), and asleep better successors, +0.8% (21 of 22, 16 of 16). Asleep nearly all of it comes from the
   half-grown learner (+1.4%); a grown one can hardly be improved by either (+0.2%).
6. **C1 holds: the recursion pays, against an author that never changes.** +3.1%, on 22 of 22 kinds, in 16 of 16 lives.
7. **The council pays** (F1, instruction 43): parts that settle by exchanging vectors who joins and who leaves beat trying them one by
   one by 3.1% (20 of 22 kinds, 16 of 16 lives), with 0.6 of the CPU.

A1, B1 and C1 hold against the controls with a quarter more computing as well (+7.6, +4.2 and +2.8%), and B2 against an author of birth
that writes three times as many lines (+0.5%). Of the ten ranges the plan had predicted, eight hold the result; D1 (+0.19% for +0.2 to
+0.8) and D3 (+0.07% for +0.1 to +0.4) came out just below theirs. That there would be no take-off was predicted too.

For scale, in bits a byte of the unseen halves (geometric mean over the 22 kinds): the system at birth 1.536, after its life 1.407 and
with hand-written variation 1.396; the best of xz, bzip2, brotli and four PPMd orders for every single stream 1.740. Those programs
are far cheaper to run, and the strongest compressors, of the PAQ family, were not measured.

![Growth with age, and what the tests compare](results/registered/growth.png)

*a: per cent of bits saved against the same system at birth, on 22 never-met kinds, by age. Thin lines are lives (16 an arm), thick
lines their means; two arms were examined on the last day only. b: the readings kind by kind (22 dots a row, each the mean of four streams
and sixteen lives); large marks are means.*

## What it is

**A learner** (`engine.py`, `core/ulm.c`) reads a stream bit by bit and learns from it, from nothing. It is a list
of *lines*. A line is a program in a language of 35 one-character instructions for a stack machine: digits, "the byte k
places back", arithmetic, comparison, its own last result, "what followed the last time". Every string is a program,
so nothing the learner writes can be malformed. A plain line is a *slot*: before every byte it computes a context, and
under that context it keeps statistics of what came next (`0b1b`: the last two bytes; `p4%`: the place in a record of
four bytes; `0bl`: what followed this byte last time). A line that begins with `!` is a *selector*: it chooses which
set of weights the slots' opinions are mixed with. A learner has at most 31 slots and 4 selectors. **At birth it is one
empty slot and one empty selector**: it knows no structure at all.

**Awake** (`life.wake`). In a stream it has not seen, the learner rewrites a copy of itself, with a fixed amount of
computing:

1. it reads its record (the lines that helped before) and its own lines, the way it reads any stream;
2. it writes lines it finds likely to come next, and judges them: a second copy of it has read the lines that did not
   help, and a line is preferred when the first copy finds it likely and the second does not;
3. **the council.** Sixty new lines a round and the learner's own hold opinions on every bit of the stream: vectors of
   32,768 numbers. They exchange only inner products of these vectors, weighed by what the learner said, how it erred and
   how much of each bit is still open. In those numbers lies, to second order, what every team that could be formed of
   them would save, so they settle at once who joins and who leaves, without anybody being tried;
4. the team they agree on is tried and taken if it saves more bits than it takes to name the new lines. The lines that
   were not taken stay in the council, and the next round begins.

What came into the copy and stayed goes into the record, with about as many of the lines that did not help.

**Asleep** (`life.sleep`). The learner rewrites itself, by the same steps, on fresh streams of all sixteen train kinds:
the lines of the day and newly written ones meet its own in one council. A new team is taken only when it also helps on
twelve gate kinds the learner is never awake in.

**The arms** differ in one thing, who writes the lines: the learner of the day (`self`), the learner of birth for ever
(`frozen`), hand-written variation of the record (`hand`), nobody (`soup`: random programs). All arms of a seed live
through the same streams with the same computing.

**Computing** is counted by a deterministic meter (`engine.Meter`), so that a large learner and a small one get
the same amount and every life can be repeated exactly; CPU time is measured beside it.

## The data

Fifty kinds of real data, four excerpts of 16 KB each: 16 train kinds, 12 gate kinds, 22 sealed kinds that only
the registered test read ([`data/SOURCES.md`](data/SOURCES.md) lists sources and terms).

## Layout

| Path | What it is |
| --- | --- |
| `PLAN.md`, `PLAN_2.md` | the registered test, fixed before its runs; the same test with a defect of the core repaired |
| `core/ulm.c`, `engine.py` | the learner, the measuring of learners line by line, the council, the meter |
| `life.py`, `exam.py`, `world.py` | waking, sleeping, the record, the arms; the exam; the pools of data |
| `data/` | the streams, their sources, and the script that built them |
| `experiments/run_lives.py`, `experiments/exams.py`, `experiments/reading.py` | the lives, the exams, the reading |
| `experiments/foresight.py`, `experiments/report.py`, `experiments/pack.py` | how well an author foresees useful lines; tables and figure; packing of records |
| `experiments/meter.py` | what every operation costs beside what the meter counts for it |
| `experiments/recheck.py`, `experiments/after_reading.py` | the readings once more with other code; comparisons made after the reading |
| `runs/` | which seeds, days and pool a run on GitHub's runners takes (`.github/workflows/rsi9-runs.yml`) |
| `results/registered/` | the records, tables and figure of the registered test |
| `results/development/` | what was tried before it, what was left out, and why |
| `tests/` | the tests (`python -m unittest rsi9.tests.test_core`) |

## What follows for the hypothesis

The repository's hypothesis has two halves: a system that modifies its own mechanism of acquisition, adopting only what it has
checked, gets better at acquiring in kinds it has never met; and the modified mechanism is better at producing the next modification.
**Both halves hold here in one registered test**, at equal computing, on 22 kinds of data between maze logs, brain scans and Finnish
verse, from a start that knows no structure. RSI-8's second half had failed (B1, +0.016, p 0.069). What changed is the object: there a
vector of 171 numbers that could not look at itself, here a learner whose own parts are data of the sort it learns. By the
repository's rules this is not called recursive self-improvement: that name is kept for gate R3 of Track R, three successive levels each
found by an improver that had proved better than its parent. Here one level was tested, day 128 against birth.

Four things limit what this says.

* *The recursion is one way to a good improver, not the only one.* A rule written by a person gets there without recursion and is
  slightly ahead. What the system shows is that it can get from nothing to that level by itself, not beyond it.
* *The large steps were not its own.* Between the first rehearsal and the registered system the council and the larger learner were put
  in by the working session. The system can change every line it is made of; it cannot change the language, the way opinions are
  mixed, the size of a learner, the council or the gate.
* *What stops it is known better than before.* It is not computing alone: the author has learnt what can be learnt about useful lines in
  four days, and asleep nobody finds much for a full learner. A system that is to go on growing would have to be able to change what is
  fixed here.
* *The task is prediction, at a small scale.* Streams are excerpts of 16 KB and a learner has 31 small programs. A lower code length is a
  better prediction of the data and nothing else; acting, planning and long streams were not tested.

## Reproduce

Python 3.13, `numpy==2.5.3` and gcc. The core is compiled on first use.

```sh
python -m unittest rsi9.tests.test_core
python -m rsi9.experiments.run_lives --out lives --arms self frozen hand soup --seeds 1 2 --days 128
python -m rsi9.experiments.exams awake  --lives lives --seed 1 --neutral 2 --pool sealed --out exams/awake_1_0.json
python -m rsi9.experiments.exams asleep --lives lives --seed 1 --neutral 2 --pool sealed --out exams/asleep_1.json
python -m rsi9.experiments.exams others --pool sealed --out exams/others.json          # needs brotli and pyppmd
python -m rsi9.experiments.reading --root exams --seeds 1 2 --out reading.json
python -m rsi9.experiments.reading --root rsi9/results/registered --seeds $(seq 1 16) --out reading.json      # the registered reading, from its records
python rsi9/experiments/recheck.py rsi9/results/registered $(seq -s, 1 16)                                     # the same with other code
```

A life of 128 days takes about half an hour on one core and the exams of one seed about an hour. A life follows from its
seed bit for bit, also on another machine. Pushing a branch named `rsi9/run-<name>` with a file
`rsi9/runs/<name>.json` makes GitHub's runners do all of it.
