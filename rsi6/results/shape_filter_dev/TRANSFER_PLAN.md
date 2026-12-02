# Does the next generation benefit from the two additional proofs?

Base commit `b3a20301`. Use the existing historical development section for auxiliary schemes. Freeze this protocol before measuring the evaluation rows.

1. Replay the first 64 targets with the frozen design-p M3 and filtered search at 3,000 units. Check each returned proof against both the kernel and the archived forward trace. Record the learning events once.
2. Construct two children using design x's standard `make(events, start=parent.specs)` procedure. Use the same recorded events and ordering for all shared examples. The control child sees the 44 shared proofs. The augmented child sees all 46, including the two filter-only proofs. Keep the original M3 as a third comparator.
3. Freeze all three models before testing. Use filtered search at 3,000 units, one attempt per target per arm, on every remaining theorem in this section in database order. Rotate the execution order by target. Verify every returned proof with the Metamath kernel. All arms receive the same earlier statements and no test proof events.
4. Primary outcome is paired net additional theorems for the augmented child against the control child. A strictly positive net count is an observed gain on this panel. Also compare both children with M3, report discordant labels, count, budgets and the two-sided exact paired sign test. Count equality as no observed net gain. This development panel is disjoint from our fitting examples but was used in prior repository research.
