# Preparation of RSI-14: labs, not results

Everything here was made while the registered tests of RSI-13 ran (2026-12-24), on open quantities only, with few seeds and no plan. It says where the next step could lie. No claim rests on it. The core in `rsi14/core/` is a copy of RSI-13's with the things named below built in; the scripts expect the paths of the session's machine.

## Questions that nobody has answered

A published model says how fast a substance changes. It does not say at which level the substance settles. `deep.py`, `deep2.py` make such questions out of the curated models of BioModels: the level at which substance A comes to rest while all others are held; then the level at which B comes to rest when A has settled too, and so on, one after the other. The system asks for the level at values that
it chooses, and has to find a formula. In the model files there is none.

* 4,800 such questions from depth one to five, with a median of 13 to 21 variables. At every depth 50 to 70% of the rates are linear in the substance's own level, so a formula exists and the next depth can be reached.
* A mind that has never met one finds out about half of them, as deep as they go.

## Kinds of acts that the system makes itself

RSI-13 opened the frame at the memory. The kinds of acts were still the session's: change one variable, look for an expression that stays the same. On questions about levels they fail wherever a level is a root of a quadratic equation, or a quotient of two long sums.

**Relations between terms** (`look_terms`, `numbers_of` in the core). Along one variable x the system takes 16 values of the question Q and looks whether some of the terms 1, x, x^2, ln x, 1/x, x*Q, Q^2, .. close to a relation with fixed numbers (Gram-Schmidt on exact values; the first term that is made of those before it closes it). The numbers are questions about the other variables, and the
relation is a new rule of the library. A saturation curve is 1, x, Q, x*Q; a root of a quadratic equation has a Q^2. Which terms are tried together is up to the system: it draws sets by lot while it explores, and packs the relations that held into at most six sets of at most ten terms. After 42 million units its first set is typically `1, x, Q, 1/x, x^2, x*Q, Q^2, Q/x, x^2*Q, ..`; the session's
own list for comparison was no better.

**Relations between questions** (`relate`). Is this question over, times, less or with one that was already found out in the same inquiry a simpler question? That takes a quotient of sums apart in one go.

| Found out, %, after 482 million units (`grow16.py`, mean of three seeds) | direct laws, 100,000 units | levels, 100,000 units | direct, 1,000,000 | levels, 1,000,000 |
| --- | --- | --- | --- | --- |
| acts of RSI-13 | 75.4 | 45.4 | 83.1 | 53.7 |
| with acts of its own | 74.4 | **55.4** | 83.5 | **67.9** |

| the same in one go, not learning from what was learnt: acts of RSI-13 | 67.5 | 43.2 | 80.6 | 53.1 |
| with acts of its own | 62.1 | 54.0 | 76.5 | 68.9 |

Nothing is gained on the direct laws. On the levels recursion pays little (55.4 against 54.0), because what has a formula at all is nearly exhausted: about 60% of the rates are linear in the substance's own level, and a tenth more quadratic. So this lifts the ceiling once more; it does not remove it.

## What a registered test would need

* The levels as a proper data set: `deep2.py` turned into a program that also takes the 586 models that are not curated, run blind, with counts only; what is the same function as an open one left out.
* Three kinds of chains with the same units: acts of its own, the session's list of terms, the acts of RSI-13. The question that decides: does the system that makes its own acts get further than the one that got them from the session, and both further than the one without?
* The share of exploring that goes into new sets of terms, how many are tried, and how they are packed, among the settings that the improver changes.
* Tests of the new rules (their numbers, their error bounds, their text for the examiner) before anything is run.

## What was tried and gave little

* A wider world: 8,725 quantities out of 1,049 CellML files (`rsi14/data/`, gathered by `.github/workflows/rsi14-gather.yml`, robots.txt respected): one point after 3.5 billion units, less than nothing with fewer.
* An agenda of open questions (`opens.py`): of 5,173 quantities of the world of life 462 stay open at 1,000,000 units. They hold 7,540 different open questions of at most eight variables, and hardly any returns in more than a few quantities of the same model. No single key opens many of them.
