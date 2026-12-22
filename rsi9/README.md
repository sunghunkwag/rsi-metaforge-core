# RSI-9: a learner that writes its own next part

Opened on 2026-12-22 by instructions 41 to 43 of [`rsi6/OWNER_DIRECTIVE.md`](../rsi6/OWNER_DIRECTIVE.md). RSI-7
and RSI-8 improved a vector of 171 numbers. RSI-9 is a general learner of byte streams, which is anything that
can be put into a file, and it is made of short programs that are themselves strings of bytes. So the one thing
it can do, predict what comes next, is also how it writes its next parts and how it judges them. A change that makes
it a better learner makes it a better author of the next change; that is the loop under test.

## The result in brief

Two registered runs were made on 2026-12-22. The first ([`PLAN.md`](PLAN.md), [`results/registered/`](results/registered/README.md))
is void: after its reading a defect was found in the core, by which an author of more than 24 slots lost its place in its record
whenever it was asked or wrote, and by the plan's own words a run whose code fails is void. The test was made again with the repair and
sixteen new lives ([`PLAN_2.md`](PLAN_2.md), pushed before its runs as commit `e7399c3`). Its records, tables and figure are in
[`results/repaired/`](results/repaired/README.md), written by code from the records; a second program that shares no code with the first
gives the same readings ([`recheck.txt`](results/repaired/recheck.txt)). An advantage is the per cent of bits saved on the unseen half
of a stream, on 22 kinds of real data that no part of the system had met.

**By the plan's rule the claim holds (A1, B1 and B2), the recursion pays (C1), and its lead widens with age (D3). The system does not
beat a rule a person wrote, and there is no take-off.** What did not hold comes first.

1. **The learner's own writing is level with hand-written variation, not ahead of it** (C2 -0.3%, E1 -0.4%; over kinds p 0.96 and
   0.97, over lives 7 and 5 of 16 in favour). One kind, the log of an agent in a maze, goes strongly to the rule (-17%); without it the
   learner is half a per cent ahead. Comparisons made after the reading point to the record
   ([`after_reading.json`](results/repaired/after_reading.json)): a life that writes its own lines keeps a narrower record (38% of its
   last 3,000 useful lines differ, against 56% in a life with hand-written variation), and the same author of day 128, given the record
   of a hand-written life instead of its own, does 1.2% better, and 0.8% better than hand-written variation (in 10 of 16 lives). These are
   not registered results.
2. **There is no take-off.** Every doubling of its age made the system better (D2, +0.36% a doubling, 16 of 16 lives). The steps grew
   in the middle of the life and then stopped growing: +0.25 and +0.11% from day 4 to day 16, then +0.44, +0.53 and +0.48% up to day 128.
   Each doubling takes twice as many days, so in days the pace keeps falling: a day brought 0.06% in days 4 to 8 and 0.008% in days 64
   to 128. Most of what a life brings is there after four days (7.5 of 9.4%). The plan had predicted that the steps would not grow at
   all; they grew once and then stayed.
3. **Two things are used up after four days.** The author's skill: a useful line of another life costs the author of birth 25.2 bits,
   the author of day 4 16.5 and the author of day 128 16.5. And the room: every learner is full, with 31 slots, on day 4.
4. **A1 holds.** After its life the system acquires never-met kinds better than at birth: +9.4%, on 22 of 22 kinds, in 16 of 16 lives.
5. **B1 and B2 hold: the modified mechanism is better at producing the next modification.** The same learner to rewrite, the same record
   to read, the same computing; only the author differs. The learner of day 128 makes better copies than the learner of birth, +5.3%
   (22 of 22 kinds, 16 of 16 lives), and asleep better successors, +0.9% (20 of 22, 16 of 16). Asleep nearly all of it comes from the
   half-grown learner (+1.7%); a grown one can hardly be improved by either author (+0.1%).
6. **C1 and D3 hold: the recursion pays, and pays more with age.** A life whose author improves too ends 4.0% ahead of one whose author
   never changes (22 of 22 kinds, 16 of 16 lives), and the lead widens by 0.17% with every doubling of the age (17 of 22 kinds, 13 of 16
   lives).
7. **The council pays** (F1, instruction 43): parts that settle by exchanging vectors who joins and who leaves beat trying them one by
   one by 3.2% (21 of 22 kinds, 16 of 16 lives), with 0.6 of the CPU.

A1, B1 and C1 hold against the controls with a quarter more computing as well (+8.2, +4.9 and +3.7%), and B2 against an author of birth
that writes three times as many lines (+0.7%). Every reading came out in the range the second plan predicted, except E1, a little below
it (-0.4% for -0.3 to +1.2%), and the steps of growth. In the void first run, whose grown authors were damaged, the readings that
depend most on them were the weakest: the system's own writing was 0.8% behind hand-written variation, and its lead over the frozen
system did not widen (+0.07% a doubling).

For scale, in bits a byte of the unseen halves (geometric mean over the 22 kinds): the system at birth 1.533, after its life 1.396 and
with hand-written variation 1.392; the best of xz, bzip2, brotli and four PPMd orders for every single stream 1.740. Those programs are
far cheaper to run, and the strongest compressors, of the PAQ family, were not measured.

**Where the ceiling is** ([`results/development/README.md`](results/development/README.md), points 16 and 17). On these streams a life
brings 9 to 10%, and everything else the working session knows to add (sixteen times the computing, twice the size, the mixing of strong
compressors) 3 to 4% more. A code length has a floor, and excerpts of 16 KB lie close to it. No loop can take off where there is so
little left to gain.

![Growth with age, and what the tests compare](results/repaired/growth.png)

*a: per cent of bits saved against the same system at birth, on 22 never-met kinds, by age, in the repaired test. Thin lines are lives
(16 an arm), thick lines their means; two arms were examined on the last day only. b: the readings kind by kind (22 dots a row, each the
mean of four streams and sixteen lives); large marks are means.*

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
the registered tests read, twice ([`data/SOURCES.md`](data/SOURCES.md) lists sources and terms).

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
| `results/repaired/` | the records, tables and figure of the registered test (`PLAN_2.md`) |
| `results/registered/` | the same of the first, void run (`PLAN.md`) |
| `results/development/` | what was tried before it, what was left out, and why |
| `tests/` | the tests (`python -m unittest rsi9.tests.test_core`) |

## Why there was no take-off

Asked by the Owner (instruction 44), from the records of the repaired test and the diagnostics in
[`results/development/README.md`](results/development/README.md) (points 16 to 18). In one sentence: **the loop ran, but in four days it
reached the walls of a frame it cannot move, and every improvement left less room for the next.**

1. *Most of a life's gain comes in four days.* 7.55 of the 9.36% over birth are there on day 4; the gain per day falls from 1.9% (days 0
   to 4) to 0.0075% (days 64 to 128). [`results/repaired/reading.json`, the course]
2. *The size is full on day 4.* Every sleep may take in eight lines, so the learners grow 1, 9, 17, 25, 31 and stop at the cap, in all
   sixteen lives. Afterwards lines can only be exchanged, and a full learner is hardly improved asleep by either author (+0.12% by the
   author of day 128, 0.00% by the author of birth, against +5.5% and +3.8% for a learner of the second day). [`lives.json.gz`, `asleep_*`]
3. *The author is complete on day 4 too, and making it better does not help.* A useful line of another life costs it 25.2 bits at birth,
   16.5 on day 4 and 16.5 on day 128; awake, a rewriting brings 3.6 to 4.1% a stream from day 5 to the end. A varied record, an author that
   reads its own lines ordered by what they carry on the stream at hand (given for free), or one rewritten for its own record (point 5 of
   the tried and left out) gained 0.2% at most. [`foresight.json`, `lives.json.gz`, development point 18]
4. *What is left lies in the frame.* On these excerpts all that the working session knows to add brings 3 to 4%: sixteen times the
   computing 1.6%, twice the size 1.5% more, the mixing of strong compressors 0.7%. The system can change none of these. Knowledge kept
   from earlier streams instead of lines does not help on kinds not met (-0.7 to -2.0%). [development points 16 and 18]
5. *Level with hand-written variation.* Writing only for itself narrows its record (38% of its last 3,000 useful lines differ, against 56%
   in a life with hand-written variation), and the same author does better with a hand life's record (+0.5% on development streams,
   +1.2% on the sealed kinds after the reading). Deleting repeats does not do the same, so it is the variety of what was tried.

A take-off needs improvements that open room for the next ones. Here each one closed some, and the two things that could have kept
the loop going, the size of a learner and the way it mixes, were not the system's to change. RSI-10 was to make them its own; it was stopped before any run (instruction 45), because
by point 4 a larger frame could recover at most the 3 to 4% that is left on these streams, which is no room for a take-off.

## What follows for the hypothesis

The repository's hypothesis has two halves: a system that modifies its own mechanism of acquisition, adopting only what it has
checked, gets better at acquiring in kinds it has never met; and the modified mechanism is better at producing the next modification.
**Both halves hold in the repaired registered test**, at equal computing, on 22 kinds of data between maze logs, brain scans and Finnish
verse, from a start that knows no structure; the recursion pays, and its lead grows with age. RSI-8's second half had failed (B1,
+0.016, p 0.069). What changed is the object: there a vector of 171 numbers that could not look at itself, here a learner whose own parts
are data of the sort it learns. By the repository's rules this is not called recursive self-improvement: that name is kept for gate R3
of Track R, three successive levels each found by an improver that had proved better than its parent. Here one level was tested, day
128 against birth.

Five things limit what this says.

* *The recursion is one way to a good improver, not the only one.* A rule written by a person gets as far without recursion. What the
  system shows is that it gets there from nothing by itself, not beyond.
* *Writing for itself narrows what it learns from.* By the comparisons made after the reading, an author that reads only its own life's
  record learns from a narrower one than a rule of variation leaves, and does better with another's. A loop that is to go on would need
  its record kept varied.
* *The large steps were not its own.* Between the first rehearsal and the registered system the council and the larger learner were put
  in by the working session. The system can change every line it is made of; it cannot change the language, the way opinions are mixed,
  the size of a learner, the council or the gate.
* *The ceiling is the world's.* The author has learnt what can be learnt about useful lines in four days, and on excerpts of 16 KB all
  that is known to add beyond a life is 3 to 4%. Longer streams and kinds of text such as proofs have more room
  (`results/development/README.md`, point 17).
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
python -m rsi9.experiments.reading --root rsi9/results/repaired --seeds $(seq 17 32) --earlier rsi9/results/registered/reading.json --out reading.json   # the registered reading
python rsi9/experiments/recheck.py rsi9/results/repaired $(seq -s, 17 32)                                      # the same with other code
RSI9_CORE=registered python -m rsi9.experiments.run_lives --out lives --arms self --seeds 1 --days 128           # a life of the first, void run, as it was
```

A life of 128 days takes about half an hour on one core and the exams of one seed about an hour. A life follows from its
seed bit for bit, also on another machine. Pushing a branch named `rsi9/run-<name>` with a file
`rsi9/runs/<name>.json` makes GitHub's runners do all of it.
