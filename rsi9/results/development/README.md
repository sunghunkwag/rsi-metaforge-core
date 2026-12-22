# RSI-9: the development

Everything here was made on 2026-12-22 on the *train* and *gate* kinds (instance 3 of both pools is the
development panel; the earlier experiments also used others), before the registered test. No sealed kind
was read. The figures are the grounds of design decisions and of the plan's predictions; they are not
results. Most rest on one life and on 24 to 56 streams, so differences below about one per cent are guesses.

[`early/`](early) holds the scripts and their outputs as they were. They ran in the working session's scratch
folder (the paths in them are of that machine), the first ones on a prototype and the later ones on
`rsi9/` as it was at that hour, so they are a record and not all of them run against the final package.
`gain` is always the cut in the code length of the unseen second half of a stream (100 times the logarithm
of the ratio) that rewriting for its first half brought; `+-` is one standard error over streams.

## What was tried, in order

**1. A loop that only sleeps** (`loop2.py`, `loop3.py`; logs `l2_*`, `l3_*`; one seed, 40 generations of 200
lines). Bits a byte on the monitor streams of the train and the gate kinds at the end:

| Who writes | train | gate |
| --- | --- | --- |
| the learner itself | 2.436 | 2.845 |
| hand-written variation | 2.469 | 2.864 |
| the learner of birth, for ever | 2.496 | 2.929 |
| random programs | 2.583 | 3.019 |

The order is the one the idea predicts and the differences are small: the loop levels off after about
seventeen generations, because one learner for all kinds is soon as good as fifteen lines can make it. What
was missing is a place where being a better author pays every day. That is why the learner now also rewrites
a copy of itself for every stream it is in (*awake*), which is also what "acquiring a new kind" means.

**2. Awake, with an equal number of tries** (`life2a.py`, 300 tries, 24 gate streams, one record for all).
The author matters:

| Author | gain |
| --- | --- |
| random programs, no author | 8.5 |
| the learner of birth | 9.4 |
| the learner after 1, 2, 6 and 18 generations of loop 1 | 11.3, 12.3, 12.6, 13.2 |
| the last of these without the second copy that has read the useless lines | 12.3 |
| a learner of full size written by hand | 12.6 |
| hand-written variation, no author | 11.3 |

A longer record helps the grown author more than the blank one (`life2b.py`, records of 0, 60, 200 and 631
lines: 10.6, 11.2, 12.0, 12.7 against 8.4, 8.4, 8.9, 9.4).

**3. Lives** (`exam_dev.py`; an earlier protocol, equal tries, one seed). The system after 25 days learnt
the development streams with 5.2 +- 1.6% (gate kinds) and 6.1 +- 2.5% (train kinds) fewer bits than the
system whose author stayed as it was at birth. On the gate kinds its advantage over itself at birth was
9.0, 9.2, 10.4 and 11.1% after 1, 3, 10 and 25 days: it grows, and ever more slowly.

**4. Equal computing instead of equal tries.** A grown learner costs more to try a line in than a blank one,
so equal tries are not equal means. From here on every job has an amount of modelled computing
(`engine.Meter`); at 0.8 modelled seconds a stream (`tune1.py`, `tune2.py`, `tune3.py`):

| Setting (56 streams) | gain | against hand-written variation |
| --- | --- | --- |
| hand-written variation | 10.70 | |
| self, ten, five or two times as many lines written as tried | 10.72, 10.57, 10.87 | +0.0, -0.1, +0.2 (+- 0.4) |
| self, a tenth of the lines random | 11.13 | +0.4 +- 0.3 |
| self, written at temperature 0.7 or 1.4 | 11.00, 10.04 | +0.3, -0.7 (+- 0.4) |
| the learner of birth as author | 8.06 | -2.6 +- 0.7 |
| random programs | 7.43 | -3.3 +- 0.7 |

The learner's own writing came level with the hand-written rule and did not pass it.

## Communication by vectors (instruction 43)

The parts of a learner can be treated as agents: each holds an opinion on every bit. Four ways for them, or
for whole learners, to communicate by vectors were built. Three did not pay at equal computing. The fourth did.

**5. One broadcast, many answers: adopted at first, then replaced** (`tune5.py` to `tune7.py`, `reso.py`,
`deaf.py`). Trying a line in full costs a whole mixing pass. Instead the vector of the learner's errors was sent to
sixty new lines a round; each answered with the vector of its own opinions, and the ten whose answer fitted best
were tried in full. The answer ranked lines much as full tries did (mean rank correlation 0.72 on 18
streams, 250 lines each) at about a quarter of the price. On one author this looked like a gain (0.8 +- 0.6%); in the
first rehearsal, with the authors of two lives of 64 days, the same system without the broadcast did equally well
(-0.01 +- 0.23%, 56 streams). The reason: most of the computing did not go into choosing whom to try but into
trying one line after another in every place.

**6. Many copies that share only opinions: not adopted** (`hive1.py`, `hive2.py`). Several copies of the learner
rewrite themselves separately for the same stream and then predict together; all they pass each other is
one number a bit, never a line. When the computing of one waking is divided among them, two copies are 1.0 to 1.6 and
four copies 2.3 to 3.4 worse than one. When there is four times the computing, one copy that uses all of it gains
14.7; four copies together gain 14.0, or 14.5 with a second selector, and the best of the four alone 13.3 (one copy
with a single share: 11.9). They do gain from hearing each other, and one undivided copy gains at least as much.

**7. Several authors who write for one learner: not adopted** (`society2.py`, with the council below). Half of the new
lines from the learner's author and half from another author: one of another life (-0.2 +- 0.3), of three other lives
(-0.2 +- 0.2), itself at day 8 (-0.5 +- 0.3), hand-written variation (0.0 +- 0.2), the blank learner (-1.1 +- 0.3).

**8. The council: adopted** (`Streams.council`, `ulm_council`; `council1.py`, `v2.py`). The learner says, for every bit,
what it predicted (y), how it erred (e) and how much is still open (r = q (1 - q)). Its own parts and up to 120
newcomers then exchange nothing but inner products of their opinions: h_i = sum x_i (e + r y) and H_ij = sum r x_i x_j. In
these numbers lies, to second order, the code length of *every* team that could be formed of them, so who joins
and who leaves is settled among them without trying anybody; only the team they agree on (and the one of half the
way) is tried. Measured on 18 streams with 120 newcomers and a full learner: the team of one council saved 1,339 bits
on average, twice what the best single exchange saved that full tries of all 120 in every place could find (678), in
8 ms instead of 327. Its choice of who leaves cost 3 bits more than the best choice; the worst cost 514.

| Awake, 0.8 modelled seconds a stream, 56 streams | with the council | one by one |
| --- | --- | --- |
| the learner of day 64 as author | 15.0 | 11.5 |
| hand-written variation | 14.1 | 10.4 |
| the learner of birth as author | 10.9 | 8.5 |
| random programs | 9.1 | |

The step (3.5 +- 1.1 for the learner's own writing) is larger than what four times the computing brought before (2.8,
point 6), and it widened the distance between the author that grew and the author of birth (from about 3 to 4.1
+- 0.8). Ten variations of its settings (`council2.py` with the outputs `c3_*`, `v2.py` with `v2b_*`: how many are heard, how
much of the stream, how many may join, prices) all lay within half a per cent of the first guess, which was kept.

## How large may a learner be?

**9. From 15 to 31 slots: adopted** (`v2wide.py` with the outputs `wide16_*`, `wide23_*`, `wide32_*`; `b2w.py`). In the first lives with the
council the learner was full after eight days and hardly changed afterwards; no author, grown or not, could improve
a learner of 64 days in three sleeps (`b2b.py`). Allowed 31 slots instead of 15, the same learner gained 3.1 and 3.3% in
five sleeps with the author of day 32 (1.6 and 2.1% with the author of birth, 3.2 and 3.0% with hand-written variation).
Awake, at equal computing, the gain was 15.0 with at most 15 slots, 15.8 with 23 and 16.0 with 31. The ceiling of
those lives was their size. It is higher now, and still a ceiling.

**10. A richer world: no difference seen** (`worldsize.py`). Lives of 24 days that were awake in 4 kinds learnt the
twelve gate kinds as well as lives in 16 (2.217 and 2.206 bits a byte against 2.237 and 2.203). The gate kinds decide what is
taken in, so this says little about kinds that no part of a life has met.

## Tried and left out

| Idea | What came of it | Where |
| --- | --- | --- |
| The author first rewrites a copy of itself for its own record, by the same waking | before the council +0.4 +- 0.4 in two versions; with it -0.1 +- 0.3 and, with more computing, -0.9 +- 0.5. The copy foresees useful lines a little better (22.9 to 22.3 bits a line) and does not find better ones | `tune4.py`, `ownrec.py` |
| Writing the ends of promising lines instead of whole lines | worse the more it was done: -0.4, -1.0, -1.1 | `tune6.py` |
| Removing lines that do not pay, while awake | -0.4 +- 0.2 | `tune7.py` |
| A higher price for every instruction (5 bits) | -0.2 +- 0.2; a price of 2 bits cost nothing and made lines shorter, and was adopted | `tune7.py` |
| Telling the author about promising lines three times | +0.3 +- 0.3 against telling once | `tune3.py` |
| Starting weights and first trust inherited from earlier streams; remembering former rewritten selves | small gains; left out to keep the mechanism one; the outputs were not kept, so no figure is given | |

## The asleep swap test

**11. From where should two authors rewrite?** (`b2.py`, before the council; `b2b.py`, with it.) From a blank learner
almost any line helps and the authors did not differ. From the learner of a second day the grown author gained 1.4%
more than the author of birth, with the council 1.8% more (all four repeats positive in both). From the learner of an
eighth day it still found improvements and the author of birth found none in any repeat. The registered test
therefore starts from half-grown and grown learners.

## What a grown author is worth

**12.** (`worth.py`, made while the registered lives were running; an author of day 128 from the third rehearsal against the
author of birth, both reading one record and rewriting the learner written by hand; 28 streams.) With one share of
computing the grown author gains 16.2%. The author of birth gains 12.9, 14.4, 15.7, 16.5 and 17.4% with 1, 2, 4, 8 and 16
shares: it needs between four and eight times the computing to do as well.

## Lives that meet

**13. A jump, once** (`meeting.py`; `society3.py` with `compare_society.py`; made while the registered lives were running, and not
part of the registered system). A learner of day 128 that five more sleeps did not improve, not even with 349 newly written
lines a night, gained 1.4% in two sleeps when the lines of nineteen other learners sat in its council. Four lives that met every
eight days gained 1.3% over the same lives living apart at the first meeting, a little at the second and nothing at the third:
by then they had become alike. Their lead was 1.1% on day 24. The first meeting, on day 8, brought at once about what the
next 120 days bring a life on its own (1.35%, same measure). It looks like a higher plateau, not a slope. And it is not
reliable late in life: for two other learners of day 128 the lines of three lives brought 0.6% and nothing (`children.py`).

**14. Raising children: no** (`children.py`). A stuck learner grew six new learners from birth, in eight sleeps each, with itself
as their author, and then took their lines into its council: 0.1% and nothing, in two learners of day 128. What it can write it
has already; the variety that helped came from other lives.

## What a defect cost

**15.** (`repair/`, made after the first registered test had been read; [`../../PLAN_2.md`](../../PLAN_2.md) describes the defect.) An author
of more than 24 slots lost its place in its record when it was asked or wrote. Points 1 to 11 and the first two rehearsals had no such
authors; the third rehearsal, points 12 to 14 and the first registered test had them. The grown learners and records of the
registered lives 1 to 4, on the 28 development streams, with the old core and with the repaired one:

| | advantage | kinds | lives |
| --- | --- | --- | --- |
| author of day 128, record of another life, one learner to rewrite: repaired against damaged | +0.80 +- 0.28% | 25 of 28 | +1.2 +0.2 +0.7 +1.2 |
| the same with its own record | +0.98 +- 0.34% | 23 of 28 | +1.5 +1.2 +0.7 +0.6 |
| rewriting itself | +0.42 +- 0.21% | 18 of 28 | +1.0 +0.7 +0.1 -0.1 |
| improver (own record) against hand-written variation: damaged | -0.39 +- 0.35% | 14 of 28 | +0.3 -0.6 +0.3 -1.5 |
| the same: repaired | +0.59 +- 0.54% | 17 of 28 | +1.8 +0.5 +0.9 -0.9 |
| system against the system with hand-written variation: damaged | -0.04 +- 0.40% | 15 of 28 | +0.4 -0.3 +0.4 -0.7 |
| the same: repaired | +0.39 +- 0.53% | 16 of 28 | +1.3 +0.5 +0.5 -0.8 |

Points 12 to 14 therefore understate what a grown author can do.

## Where the ceiling is

**16.** (`ceiling/`, made on the development streams while the second registered runs were going on, with the repaired core and the
grown learners of the registered lives 1 and 2.) How much is there still to be had in this world, by every way known to the working
session? Against the learner of day 128 after one waking with one share of computing, on the second half of 28 streams:

| What is added | gain |
| --- | --- |
| four shares of computing for the waking | +1.2 +- 0.3% |
| sixteen shares | +1.6 +- 0.3% |
| the mixing of the strong compressors: a learned second layer (+0.4), two last corrections of the prediction (+0.5), slower trust (+0.1), together | +0.7 +- 0.1% |
| sixteen shares and twice the size (with the lines another life found for the same stream) | +3.1 +- 0.4% |
| all three | +3.6 +- 0.4% |

A second opinion a slot (its raw probability, its confidence), a fast counter, the last bits seen in a context, other learning rates
and weights inherited by new contexts gave nothing or did harm. Reading 64 to 1,024 KB of the *other* kinds first, with tables large
enough to keep them, made the prediction of a kind not among them worse (by 2 to 8% on average over seven kinds, `know.py`).

So a life brings 9 to 10% on these streams and all that is known beyond it 3 to 4%. **A code length has a floor, and in excerpts of 16 KB
the system lives close to it. No loop can take off there, however well it works: there is nowhere to go.** With more of the same
kind the floor lies deeper: after 4 MB of Python source the same grown learner, without any rewriting for it, needs 11% fewer bits
than after 8 KB, after 4 MB of machine code 8% (`long.py`).

**17. Two worlds with more room** (`ceiling/longworld.py`, `ceiling/proof_*.py`; probes of one or a few streams each, made while
the second registered runs were going on).

*Long streams.* A waking on 256 KB of Python source from this machine's library (other code than any kind of the pools), scored on the
next 64 KB, slot tables of 2^20 buckets: the grown learner of life 1 needs 1.281 bits a byte without rewriting, 1.181 rewritten by its
own author, 1.247 by the author of birth and 1.168 by hand-written variation; with four times the computing its own author gets 1.174.
On machine code the next 64 KB were unlike the first 256 KB and every rewriting made them worse. So the author of birth is far behind
here too, and hand-written variation is again a little ahead of the grown author, on one stream.

*Proofs.* The 1,776 theorems of propositional calculus in `set.mm` (the region the repository's proof searches have read; the pinned
file, fetched by hash), read one after another as "hypotheses|goal:label of the last step of the human proof". The learner of birth
needs 42 bits for a label, the learner written by hand 9.8, the learners of day 128 of all four arms 8.8 to 9.0, and those of day 4
already 8.8. What a life acquires on data carries over to a kind of text no life met, by about a tenth, and it is acquired in four
days whoever writes.

## Why there was no take-off: diagnostics after the reading

**18.** (`why/`, made on 2026-12-22 after the repaired test had been read, on the 28 development streams, with the learners and records of
day 128 of the repaired lives 17 to 20 or 17 and 18, at equal modelled computing.) Can the author be made better, and does knowledge
kept from earlier streams help on a kind not met?

| The author of day 128 with its own record, rewriting the learner written by hand (as `improver self 128`) | against itself | kinds | lives |
| --- | --- | --- | --- |
| its record with every line once (its last occurrence) | +0.17 +- 0.20% | 15 of 28 | 3 of 4 |
| before writing it reads its own lines ordered by what each carries on this stream (the ordering given for free) | +0.19 +- 0.14% | 18 of 28 | 3 of 4 |
| both | -0.14 +- 0.12% | 12 of 28 | 1 of 4 |
| the record of the hand life of the same seed | +0.49 +- 0.28% | 17 of 28 | 4 of 4 |
| (hand-written variation with its own record, as `improver hand 128`) | -0.74 +- 0.57% | 8 of 28 | 0 of 4 |

On these streams the author is ahead of hand-written variation; on the sealed kinds the two were level. A record that is varied by
deleting repeats does not do what a hand life's record does, so what helps there is what was tried, not that nothing repeats.

*Knowledge kept* (`why/memory.c`, `why/memory.py`). The slots of the learner run twice: a fresh bank as always and a memory bank of the
same programs that has first read 128 KB of the train kinds (or 24 KB of the one train kind that reads the first half best), mixed by one
mixer. On the twelve gate kinds, against the learner alone, without rewriting: -1.25 +- 0.39% (better on 6 of 24 streams), -1.98% with the
memory frozen, -0.74 to -0.93% with the kind chosen; the best stream gains 2%, the worst loses 7%.

The constants of `engine.Meter` were fitted to the machine of the development (Intel Xeon at 2.1 GHz);
`experiments/meter.py` prints what every operation costs beside what is counted for it, and the lives on
GitHub's runners begin with it. In the rehearsals the two sides of a reading used the same CPU to within 5%, with
one exception: asleep, the grown author used 1.18 times as much as the author of birth, because it writes longer
lines and these cost more to try. The registered test has a control for that (`birth+`).

## The rehearsals on GitHub's runners

All on development streams (28 of them), four seeds each. A reading over four lives cannot hold by the plan's rule,
whatever it shows (the exact test over lives needs six). In brackets: kinds in favour. The records are in
[`rehearsals/`](rehearsals); the code is that of the commits `2cd3254` and `c30689c`.

| Reading (%) | first: no council, 15 slots, 64 days | second: council, 15 slots, 128 days | third: council, 31 slots, 128 days |
| --- | --- | --- | --- |
| A1, the system against itself at birth | +10.0 (27; against the control with more computing) | +9.9 (28) | +9.6 (28) |
| B1, grown author against author of birth, awake | +3.4 (28) | +5.2 (28) | +4.4 (28) |
| B2, the same asleep | +1.4 (22; from a blank and a half-grown learner) | +0.7 (27) | +0.8 (27) |
| C1, against the life with a frozen author | +4.5 (26) | +5.0 (27) | +3.0 (27) |
| C2, against the life with hand-written variation | +0.2 (18) | +0.9 (17) | -0.3 (11) |
| C3, against the life with random programs | +7.0 (26) | +7.2 (28) | +4.6 (25) |
| D1, D2, D3, a doubling of age: improver, system, lead over the frozen one | +0.3 (25), not measured, not measured | +0.5 (27), +0.5 (26), +0.3 (17) | +0.3 (23), +0.3 (28), +0.0 (12) |
| E1, E2, improver against hand-written variation, against the frozen one | +0.4 (16), +3.4 (26) | +1.0 (19), +5.3 (28) | +0.0 (13), +4.2 (28) |
| F1, council against one by one | | +3.2 (25) | +2.3 (23) |

The third rehearsal has the design of the registered test. It was read after the plan had been committed and changed nothing
in it. More room helped every arm and the weaker ones most (bits a byte after rewriting, second and third rehearsal:
random programs 2.153 and 2.089, frozen author 2.105 and 2.056, hand-written variation 2.021 and 1.989, the learner's own
writing 2.003 and 1.995), so the arms lie closer together: with more places to fill, who fills them matters less.

The very first attempt at the second rehearsal broke off after about thirty days: every line that was heard and did
not help went into the record, a hundred thousand in 25 days, more than an author has room to read. Since then the
record keeps about as many useless lines as useful ones, and a new author reads the last 3,000 of each.
