# Design k in the proof form: plan, fixed before the runs (2026-11-29)

Development only. Design k is design z with every kind of the record weighed alike
(`rsi6/learner/design_k.py`; driver `rsi6/experiments/dev_proof_k.py`; tests
`rsi6/tests/test_design_k.py`; reader `rsi6/experiments/read_proof_k.py`). Instruction 23.

## Why this change

Design x's and design z's third models, made differently from the same record, both prove about
as many test theorems as the second model at 100,000 units (645 and 646 against 648) and a few more
at 20,000 (596 and 591 against 586) (`../design_z_20261129/README.md`). On the test theorems all
of them prove, the third models need fewer units (median 97 and 104 against 150) and fewer bits;
what they lose at 100,000 units are hard theorems, found by the second model near the end of its
budget, mostly in the sections furthest from the train part. Generation 3's record holds 900 of its
1642 events from one kind, conjunction, so every fit the improver makes is mostly a fit to that
kind. Design k: where design z's rule applies, **each kind that counts weighs the same** — in every
fit the improver makes, a kind's events are weighted so that the kinds' weights have the same sum;
in its criterion, each predicted kind counts by its mean held-out log-likelihood per event. Where
fewer than two kinds count, the improver is design z's (design x's).

## What this makes of the chain, said before the runs

* M1 and M2 are design x's (one kind counts in each of their records, as for design z).
* Generation 3 is design x's third search (the rerun kept for design z, searched with M2 as its
  record stores it); its record counts three kinds; M3 is design k's. Nothing else is searched.
* MQ is M1, TQ is T1 (design z's plan, unchanged).
* Tests: T3 of design k at 20,000 and 100,000 units; T0, the prover of the form, T1, T2 and TQ are
  design x's records (the reader refuses to read if M1 or M2 is not design x's).

## What was looked at before this plan was fixed

Everything of designs w, x, y and z, their tests included: in particular that design x's and
design z's third models fall 3 and 2 short of the second at 100,000 units, and which test theorems
they lose and gain there (a reading of their records made after design z's reading). Design y's
third model's test at 20,000 units had been printed (573); at 100,000 units it had not finished.
**This is the fifth design read on the same test part, and its first two models are chosen knowing
their tests.** What its reading can add is about one model, M3, against M2 and the control.

### How it is read

Design x's rules at each budget (769 test theorems), unchanged: validity; first half (T1 at least
16 above T0, more gained than lost); second half: T2 at least 8 above T1 with more gained than
lost, T3 not below T2, T3 at least 8 above TQ with more gained than lost — **at both budgets**.

### What is expected, said beforehand

* M3: the observers judged so that equivalence and conjunction count alike as later kinds, and the
  weights fitted so that the three sections count alike. It is expected to keep the bulk of what
  design z's third model gained (cheaper proofs) and to lose less on the furthest sections.
* Whether T3 is at least T2 at 100,000 units is not known, and with some 40 theorems changing hands
  between two such models at that budget it may again land on either side by a few. That is the
  reading that decides.

## What a reading that holds would and would not say

It would say that a third model, made from the record of a generation that reached the whole train
part, by an improver that weighs the kinds it has alike, is at least as good as the second at two
budgets on sections none of them read, after five designs read the same test part. That is not
evidence a registered test would be; it would be the reason to ask the Owner for one on sections
of `set.mm` no search has read.
