# Development pilot: choosing equal-cost premises from earlier checked proofs

Base: `86cfc46737aac73c0285903c7a0bf0b591291014`. Use the existing design-m
development world and its earlier-statement library. Use the first 24 S2
theorems for warm-up and the first 32 auxiliary-scheme theorems for scoring,
in database order. Use 3,000 units per theorem per arm. Single process.

Start every arm with the same proofs found in warm-up by the empty design-x
model. Rank only ties in its premise costs. Count a statement at most once per
kernel-accepted proof. Compare three arms:

* Global, online: prefer statements used in more previous proofs.
* Context, online: first prefer statements used for similar theorem goals
  (root and immediate child constructors with variables erased), then global
  use. Learn only after scoring the current theorem.
* Context, frozen: start with the same context memory and never update it.

Predict at least one more first-sight proof by online context than each
control over the 32 targets. Score the two comparisons separately. Record
proofs, spent units, CPU time and the number of earlier proofs at each attempt.
Recheck every returned proof with the upstream kernel. These are already-open
development theorems. A positive result would warrant a broader test.
