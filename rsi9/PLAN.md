# RSI-9: the learner writes its own next part. The registered test

Written on 2026-12-22 (KST), after the development recorded in
[`results/development/README.md`](results/development/README.md) and before any run of this plan. The
code that runs it is the code of the commit that adds this file; the runs are made from that commit.
Instructions 41 to 43 of `rsi6/OWNER_DIRECTIVE.md` are what it answers. The decision rules are those of
`rsi6/RESEARCH_PLAN.md`, section 14.

## What is tested

RSI-7 and RSI-8 improved a vector of 171 numbers. Their loops worked for a few generations and stopped
at the same level whoever ran the search, and the improved mechanism was not shown to be better at
producing its own successor (RSI-8's B1). RSI-9 changes the object. The system is one general learner of
byte streams: a list of short programs, each a way of looking at the past, whose opinions are weighed
and mixed into a prediction of the next bit. Any data is a stream of bytes, so its domain is whatever
can be put into a file. The programs are strings of bytes as well, so the learner can read them, predict
them, and write them. It uses that for all of its own improvement (`life.py`):

* it **reads** its record, the lines that helped it before, and its own source;
* it **writes** lines it finds likely to come next, and **judges** them (are they likelier after the lines
  that helped than after the lines that did not?);
* the lines it wrote and its own meet in a **council**: each holds a vector, its opinion on every bit of the
  stream, and they exchange nothing but inner products of these vectors. In those numbers lies, to second
  order, what every team that could be formed of them would save, so who joins and who leaves is settled
  among them without anybody being tried. The team they agree on is tried, and taken if it helps;
* what helps is kept, awake in a copy made for the stream at hand, asleep in the learner itself, and goes
  into the record.

The learner that writes and judges is the learner that is being rewritten. Whatever makes it a better
learner of data in general should make it a better reader of its own record, and so a better author of
its next change; that is the loop.

**The claim under test: a life of rewriting itself makes the system better at acquiring kinds of data it
never met, and makes it better at rewriting.** Three parts, all at equal computing:

* **A1, it acquires better.** After its life the system learns a stream of a kind it never met better than
  the system it was at birth, when both may rewrite a copy of themselves for that stream.
* **B1, the author got better, awake.** Given the same learner to rewrite for a stream and the same record
  to read, the learner of the last day makes a better copy than the learner of birth.
* **B2, the author got better, asleep.** Given the same learner to rewrite for all kinds, the same record
  and the same streams, the learner of the last day makes a better successor than the learner of birth.
  This is the repository's question in its plain form: is the modified mechanism better at producing the
  next modification?

B1 and B2 are swap tests: the two authors differ in themselves and in nothing else. **The claim holds when
A1, B1 and B2 all hold.** One more reading decides whether the recursion pays:

* **C1.** A system whose author is the learner of the day acquires never-met kinds better than a system
  that lived the same life with the learner of birth as its author for ever.

## The data

Fifty kinds of real data, four excerpts of 16,384 bytes each, in three pools
([`data/SOURCES.md`](data/SOURCES.md)): 16 *train* kinds, in which a life is awake and on which its sleeps
search; 12 *gate* kinds, which decide with the train kinds whether a line is taken into the learner itself;
22 *sealed* kinds. No learner, no compressor and no person's design decision has used the sealed kinds:
they were built, their sizes and shapes were checked, and they are read for the first time by this test.
Instance 3 of the train and gate kinds is the development panel.

## The runs (fixed)

All numbers are the defaults of `life.py` and `experiments/exams.py` at this commit;
[`runs/registered.json`](runs/registered.json) names seeds, days and pool. The runs are made on
GitHub-hosted runners by `.github/workflows/rsi9-runs.yml`, started by pushing this commit as the branch
`rsi9/run-registered`. A job that fails for a reason outside the code is run again with the same
arguments (a life and an exam depend on their arguments only). If the code fails, the run is void and
the repair is recorded here before the next one.

**Lives.** Sixteen seeds, 128 days, four arms. All arms of a seed are awake in the same streams with the
same computing (0.8 modelled seconds a stream, eight streams a day) and meet the same batches asleep
(every day for eight days, then every fourth day). They differ in who proposes the lines:

| Arm | Who writes and judges |
| --- | --- |
| `self` | the learner of the day |
| `frozen` | the learner of birth, for ever; it reads the same kind of record, its own life's |
| `hand` | nobody: hand-written variation of the lines of the record (crossing, mutation) |
| `soup` | nobody: random programs |

**Exams, awake.** All 88 sealed streams (22 kinds, 4 instances). A job gets the first half of a stream and
the same amount of computing as a waking stream in life, rewrites a copy of its learner, and the code length
of the second half is what counts. The jobs of a seed are interleaved on every stream in rotating order:

| Job | Learner that is rewritten | Improver and record |
| --- | --- | --- |
| `birth` | the blank learner | the blank learner as author, an empty record |
| `system self d`, `system frozen d` (d = 4, 8, 16, 32, 64, 128), `system hand 128`, `system soup 128` | that arm's of day d | that arm's of day d |
| `author last`, `author birth` | one learner for all, `exams.BY_HAND` | the learner of day 128 of `self`, or the blank learner, as author; both read the record of the next seed's `hand` life |
| `improver self d` (d = 0, 4, 8, ..., 128), `improver frozen 128`, `improver hand 128`, `improver soup 128` | `BY_HAND` | that arm's of day d |
| `one by one, improver self 128` | `BY_HAND` | as `improver self 128`, without the council: the lines the author prefers are tried in full, one after another, and the best in every place |
| `birth+`, `system frozen 128+`, `author birth+` | controls | as the job named, with 1.25 times the computing |

**Exams, asleep.** Two learners to rewrite (that of the next seed's `hand` life after two days, half-grown,
and after eight days, grown), three repeats, two authors (the learner of day 128, the blank learner) that
read the record of the next seed's `hand` life. Each makes three sleeps with the same streams for both and as
many newly written lines, and the successor is scored on the whole of the 88 sealed streams, without any
rewriting for them. Longer lines cost more to try; so the author of birth is run a second time as a control,
`birth+`, with three times the newly written lines, which is more computing than the author of the last day uses.

**Others.** xz, bzip2, brotli and PPMd (orders 3, 4, 6, 8) on the same halves, and the learner written by
hand without rewriting.

## The readings (fixed; `experiments/reading.py`)

An advantage is 100 times the mean logarithm of the second side's code length over the first side's, in
per cent; positive favours the first.

| Reading | First | Second |
| --- | --- | --- |
| **A1** | `system self 128` | `birth` |
| **B1** | `author last` | `author birth` |
| **B2** | successors made asleep by the learner of the last day | those made by the learner of birth |
| **C1** | `system self 128` | `system frozen 128` |
| C2 | `system self 128` | `system hand 128` |
| C3 | `system self 128` | `system soup 128` |
| D1 | what a doubling of its age adds to `improver self d`, over the days 4 to 128 (slope on log2 d) | |
| D2 | the same for `system self d` | |
| D3 | the same for the lead of `system self d` over `system frozen d`: does the recursion compound? | |
| E1 | `improver self 128` | `improver hand 128` |
| E2 | `improver self 128` | `improver frozen 128` |
| F1 | `improver self 128` | `one by one, improver self 128`: does the exchange of vectors pay? (instruction 43) |

**Decision rule.** Every reading has two tests. Over kinds: a kind's advantage is averaged over its four
streams and over the sixteen lives, and the 22 kinds are the items of a two-sided sign-flip test (200,000
resamples). Over lives: a life's advantage is averaged over the kinds, and the sixteen lives are the
items of the exact sign-flip test. A reading holds when its advantage is positive, its test over kinds,
corrected by Holm's procedure within its family, is at most 0.05, its test over lives is at most 0.05,
and the CPU measured for the first side is at most 1.15 times that of the second (rule 3). Computing is
matched by a deterministic count (`engine.Meter`), and CPU is measured beside it with the jobs
interleaved. If the first side of A1, B1, B2 or C1 should have used more than 1.15 times the CPU, the reading
is made against its control, which has more computing, instead.

**Families (rule 2).** The deciding family holds A1, B1, B2 and C1 and the nine item-level tests of the
hypothesis in the four protocols before this one (RSI-7's first protocol, S1 and S2; RSI-8's A1 and B1),
with their p-values as registered: Holm's correction over thirteen. The eight readings C2 to F1 form the
second family.

**Reported without a decision:** the level of every job; the steps from age to age behind D1, D2 and D3; the
course of the lives; how well the author foresees another life's useful lines at every age (bits a line,
`experiments/foresight.py`); the other compressors.

## What the system did not make itself

By `AGENTS.md`, section 7, what the system did not make is recorded with who made it. The language of the
programs, the mixing of their opinions, the procedure of a waking and a sleep, the gate, and the amounts in
`Wake`, `Sleep` and `Life` were designed by the working session. The council answers instruction 43 of the
Owner (communication between many agents by vectors in a latent space). What the system made is every line
of every learner after birth: it starts from a learner that knows no structure at all. All arms use the
same council, so the readings that compare arms or authors are not about it; F1 is.
`results/development/README.md` lists what was tried and left out, with its numbers.

## Predictions

From the first two rehearsals and the local comparisons (`results/development/README.md`). The sealed kinds are
other data and a learner may now hold 31 slots, which drew the arms a little closer together in the one life of the
third rehearsal that had ended when this was written; so the ranges are wide.

* A1 holds, between +7 and +14%.
* B1 holds, between +3 and +6.5%. B2 holds and is small, +0.4 to +1.5%: asleep, the gate and the streams at hand
  limit what any author can bring.
* C1 holds, between +2.5 and +6.5%.
* C2 is open: in every rehearsal the learner's own writing was a little ahead of hand-written variation (up to
  +0.9%), never clearly. C3 holds, +3.5 to +8%.
* D1 and D2 hold, +0.2 to +0.8% a doubling. D3 is open: +0.1 to +0.4% a doubling.
* E1 is open, E2 holds (+3 to +6.5%). F1 holds (+1 to +4%).
* There is no take-off: the steps from age to age do not grow, and what a doubling adds is a per cent at most.

## What will not be claimed

Whatever the outcome, this is a small learner on excerpts of 16 KB. A lower code length is better
prediction of the data, which is what learning a stream means here; it is not understanding, and no
comparison with language models or with strong specialised compressors is implied (the programs named under
*Others* are far cheaper to run, and the strongest ones, of the PAQ family, were not measured). A1, B1 and B2
without C1 would mean that the author improved and that its improvement did not pay in what the system
achieves. C1 without D3 is a lead that does not widen. Nothing here is open-ended: the language of the programs, the
size of a learner and the gate are fixed, and the system does not change them. **A take-off would be steps
from age to age that grow.** If the steps behind D2 and D3 shrink, or stay equal while every step takes twice
as many days as the one before, there is none, and the README says so.
