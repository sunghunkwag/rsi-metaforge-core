# RSI-10: the development

Made on 2026-12-22 on the train and gate kinds, before the registered test. No sealed kind was read. The figures are the
grounds of design decisions and of the plan's predictions, not results. Most rest on one or a few lives, so differences
below about one per cent are guesses.

## Why RSI-10

RSI-9's repaired test passed by its rule and did not take off. Asked why (instruction 44), the records and diagnostics
said: in four days the learner filled its fixed size and its author learnt what it learns; afterwards what was left lay in
the frame, which the system could not change, and in a world whose floor was near (`rsi9/README.md`, "Why there was no
take-off"; `rsi9/results/development/README.md`, points 16 to 18). RSI-10 changes both: the frame becomes the system's to
write, and the world has more to learn.

## 1. The frame

`core/ulm.c` is RSI-9's repaired core with room for 63 slots and 8 selectors, mixing that costs by the lanes a learner
uses, and a third sort of line, the refiner (`#`): a program whose result is a context under which an adaptive map
corrects the mixer's final prediction (33 points over the logit, one map a context and partial byte; the final
probability is the mean of the mixer's and the refiners'). A learner of at most 31 slots, 4 selectors and no refiner gives
exactly RSI-9's code lengths (a test). The council lets a learner grow up to the frame's size; a line of any sort is
taken in where the frame has room, and otherwise in place of one of its sort.

*A defect found before any run.* The mixers of a batch had weights for 8 selectors, the most a learner may hold; a full
learner trying a ninth overran them (a crash in the third day of a smoke life). They now have room for twice as many, an
overrun stops the program, and a test tries one more line of every sort on a full learner.

*The meter* was fitted again (`experiments/meter.py`): the development machine ran about 1.4 times slower than when
RSI-9's constants were measured, at about the speed of GitHub's runners, and mixing now costs by the lanes a learner uses.

**Smoke lives** (seed 1, six days, the old world of 8 KB wakings): with the frame its own, the learner had 9, 17, 25, 33, 41,
49 slots after days 1 to 6 and three refiners; in RSI-9's frame it stopped at 31. On the 28 development streams, without
rewriting, the open learner against the closed one: -0.03% on day 3 (both 25 slots), +1.3% on day 4 (22 of 28), +2.8% on
day 6 (27 of 28).

## 2. Words: tried and left out

The analysis had suggested, as an inference, that the language of the programs (35 instructions, 24 characters a line)
might bound what an author can write. `language.py` lets a life make its own words: one character that stands for a string
of instructions and earlier words, offered from the strings its record repeats and judged by the author of the day, which
takes a word when its record written with it costs it fewer bits by more than the word costs (`words/`).

With the grown authors of RSI-9's repaired lives 17 and 18 and their records, every one of the 16 strings offered made the
record cost the author more, not less: by 142 to 452 and 275 to 521 bits (`words/judged.json`). Useful lines are short (5.7
characters on average) and seldom reach the limit of 24; an author that predicts as well as these already writes their
common parts cheaply. So the language was not the wall, and no word was ever taken. The code stays (an author with no
words is exactly RSI-9's), and the lives of the registered test make no words.

## 3. A world with more to learn

In RSI-9 a waking saw 8 KB of a stream and an exam scored the second 8 KB of 16. In 4 MB of Python source the same grown
learner, without rewriting, needs 11% fewer bits than after 8 KB (`rsi9/results/development/README.md`, point 17); on
256 KB its own author's rewriting brought 8%, about twice what it brings on 8 KB. RSI-10's lives are awake in 32 KB windows
of a kind's three life excerpts joined (48 KB), with four times the computing; its exams give the first 48 KB of a kind's four
excerpts joined and score the last 16 KB. A day of a life takes about a minute on the development machine.

## 4. The rehearsal on GitHub's runners

Seeds 301 to 304, 32 days, the code of commit `89cf8d9` (branch `rsi10/run-rehearsal`); exams on the twelve gate
kinds, which no life is awake in, as long streams (`rehearsal/`). A reading over four lives cannot hold by the plan's rule
(the exact test over lives needs six).

*Size.* In every life that may write its frame the learner had 33 slots after day 4 and 61 to 63 after day 8, and stayed
there; selectors 3 to 8, refiners 1 to 3. In RSI-9's frame it had 31 from day 4.

*Without rewriting for the stream* (`rehearsal/without_rewriting.py`; three lives, the last quarter of each of the twelve
long streams): the learner that wrote its frame against the same life in RSI-9's frame +1.8% on day 4, +5.0% on day 8, +4.2%
on day 32 (11 of 12 kinds, every life). From day 8 to day 32 it improved by 0.3% (2.105 to 2.098 bits a byte).

*The readings* (advantage, kinds in favour of 12): A1 +10.3% (11), B1 +6.0% (12), B2 +0.7% against `birth+` (11), C1 +4.3%
(12), **G1 +0.35% (9; lives 2 of 4)**, C2 +0.3% (7), D1 +0.49% a doubling, D2 +0.39%, D3 -0.05%, E1 +1.3% (8), E2 +5.9% (12),
G2 -0.21% a doubling, **T -0.05% a day** (+0.083% a day over days 4 to 8, +0.035% over days 16 to 32). With rewriting for the
stream the systems ended close together (bits a byte: self 2.026, RSI-9's frame 2.033, hand 2.032, frozen author 2.115): a
waking of a learner of 63 slots affords 16 full tries at the computing in which one of 31 slots affords 40, and the waking
makes up most of what size gave. `improver fixed 32` (the author of the life in RSI-9's frame, rewriting the learner written
by hand in the open frame) did a little better than `improver self 32` (2.007 against 2.013).

*The author's foresight* (`rehearsal/foresight.json`; bits a line for the last 300 useful lines of another life, after
reading the rest): 27.3 at birth, 18.7 on day 4, 18.5 on days 8, 16 and 32; the learner written by hand 19.4. As in RSI-9,
the author has learnt what it learns about useful lines by its fourth day, whether or not its frame grows.
