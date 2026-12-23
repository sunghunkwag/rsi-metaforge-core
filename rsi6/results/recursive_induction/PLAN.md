# Does a proof learner improve the procedure that trains its successor?

Registered on 2026-12-14 before fitting. This is an opt-in diagnostic of
the Track A countermodel search on its released training section. It
leaves the official attempt, its 504-theorem gate and its replication
panel untouched. No result here promotes an incumbent. No sealed
category is accessed. The G24 optimizer confirmation remains closed.

## Testable claim

If the acquisition procedure itself improves, using it to learn the
next procedure should produce a more effective learner than inducing
that procedure from identical observations with the original builder.
The failure we want to distinguish is a better predictor produced by
an unchanged training algorithm.

Use [one induction algorithm](../../learner/recursive_induction.py) at
two levels. At a task node, consider up to 16 observed cut positions
per feature, at least two rows per child and depth at most four. The
founder chooses the largest squared-error reduction. A descendant
executes a learned tree on anonymous split statistics to rank these
cuts, with founder gain breaking ties. The tree can change its tests,
branch structure, thresholds and leaf values. Its learned constants
and predicates define a procedure for learning other trees. The
interpreter, descriptors and admission test are fixed by the designer.

Each generation consists of 20 new training theorems in five folds.
Each fold stays out of its own guide. At every visited node compute
the change in held-out squared loss of every possible cut relative to
predicting the mean. Feedback cannot change the guide collecting it.
Use these statistics and utility labels as a new learning problem.
The parent program chooses the cuts that build its proposed replacement.
Save the full executable, structural changes, evidence digest, gate
losses and parent and child digests, including rejected proposals.

## Data and admission

Use [only the first 240 G7 attempts](../../experiments/induction_proofs.py)
in chronological order for the library. Verify the 175 available
successful witnesses with both Metamath checkers. For each, take the
root inference and eight alternatives ordered by a hash of the theorem
and rule labels, with equal total weight for the two classes. Only
Design X primitive values enter the predictor. Order the 175 examples
chronologically. Zero-based half-open partitions are [0,80) for the
four waves, [80,96) to fit each admission guide, [96,108) to guard
against forgetting, [108,148) in four new validation blocks of ten and
[148,175) for the final cold proof guide. All witness tapes precede
the evaluation suffix. The guard is development data. Admit only when
validation Brier loss drops by more than 1e-12 and guard loss grows
by at most 1e-12. Consume the two blocks even on rejection.

The fixed source metadata SHA-256 is
`be32126b8a1061761bdbb6e70900996537810bb4987737be7e1f9c5cc77e0dfc`.
Rebuild the semantic filter on the prefix. A goal with an unsupported
constructor cannot be pruned by that filter. No held-out theorem joins
the library. The 114 subsequent theorems include all successes and
failures of the old study. Hash their names with the fixed salt
`induction-v1`, then alternate into A and B. These are held out from
this learner but were part of a historical training study. No unseen
Metamath section is opened.

At G0 through G4 train a new task learner on the same available
support in each domain. The proof guide ranks actual candidate
inferences in CMProver. Allow 1,000 unification attempts per theorem,
including the usual accounting for a failed charge. Score a solution
only if both checkers accept its complete certificate. For transfer,
read the pinned Wine and Iris CSV files packaged in the optional
scikit-learn data directory. The [split](../../experiments/induction_transfer.py)
deduplicates feature rows and separates support from queries in both
panels. Its metadata SHA-256 is
`d14575ddf79bf22bf9ecfbaae0db50694f2ebf95437aa35955e1b59ad7d7a32c`.
Score negative multiclass Brier loss per query and report accuracy.
Only the induction program transfers. No proof guide, data or task
features are carried into these two classifiers. The support sets
are fixed, so comparisons are conditional on those sets.

## Controls, accounting and failure

1. Full uses the parent to build the task learner and the next builder.
2. Frozen uses the G0 induction rule throughout.
3. Skills retains all 80 earlier proof examples in addition to the
   27 final ones, with the original induction rule. No proof examples
   apply to a different feature space.
4. Reset uses a fresh founder for each wave and carries only the last output.
5. Ordinary keeps an evolving task induction rule while always fitting
   that rule with the original builder.
6. Same evidence forks the actual parent at each generation and
   rebuilds the proposed program using the founder and the same
   feedback matrix. Both proposals face identical gates. The terminal
   comparison uses the last fork. G1 must agree exactly.

Freeze all four waves in Git before scoring. Keep every checkpoint.
Report training CPU per wave, charging shared feedback to both forks.
Rotate the acquisition order by panel and domain. Include construction
and inference, and verification for proofs. Time classification over
40 identical repetitions for timer resolution. The registered tests are
at equal units. For CPU ratios over 1.15, extend the cheaper budget in
increments up to 10% to at most twice the initial budget. Raise proof
attempts or the useful cut limit. Record the first match within 10%
and its outcomes. Report unmatched comparisons as units only. No
training efficiency or recursive advantage claim from unmatched costs.

Use two-sided exact McNemar tests for solved theorems and paired sign
flips with 20,000 draws and seed 20261207 for classification. Apply
Holm at .05 jointly to all 54 comparisons, four adjacent transitions
and five endpoints on each domain and panel. This is the first test
of a new structural induction question. It cannot repair the earlier
optimizer result or replace the countermodel gate.

Require at least two consecutive jointly significant gains in both
panels on all three measures, structural admissions and a distinct
parent-built proposal after G1, and terminal superiority over every
control in both panels including ordinary and the identical-evidence
fork. A tie, missing CPU match or reversal cannot support the claim.
Report changes to the acquisition mechanism separately from learned
task performance. Even a pass requires independent replication.
