# Track A, mechanism 2, attempt 1: countermodels the system invents for its own library, used as a filter by the chain (plan, 2026-12-13)

Development. Written, with its code, and committed with `FROZEN.sha256` **before any arm runs**. The invention stage
(deterministic, 0.04 CPU-seconds) ran before this plan was written; its outputs, `interpretations.json` and
`random.json`, are frozen with it. Instruction 34 (`rsi6/OWNER_DIRECTIVE.md`) asks for Track A; the decision rules are
`rsi6/RESEARCH_PLAN.md`, section 14. Nothing here is written to the ledger (a development reading).

## Which line, and why a new mechanism

Track A's first mechanism, lemma invention, was **abandoned on 2026-12-13** after its original attempt and three fixes
failed the gate fixed by attempt 1 (`rsi6/results/lemma_invention_4_20261213/README.md`). By instruction 34 (change C)
this run starts a new mechanism that no earlier run in either repository used and that the literature scan did not find
already published (`LITERATURE.md`). **This is attempt 1 of the new line** (mechanism 2 of Track A); a failure here is
followed by at most three fixes.

What the lemma line left that bears on the choice: the invented lemmas helped where they applied but applied to few
panel theorems, and every other difference was the variation of the retrained model (15 to 18 panel theorems move
whenever the library changes). A mechanism that acts on the *search* with the model held fixed can be measured apart
from that variation; this plan measures it both ways (arms IS and S below).

## The mechanism: the system invents interpretations of its own language, and drops goals they refute

Nothing tells the system what its constructors mean. `->`, `-.`, `A.`, `=` and the rest are names with argument types.

1. **Invention** (`rsi6/learner/countermodels.py`, which names no domain). Every constructor gets a *table*: a value
   for every combination of values of its arguments, over domains of two values for `wff` and `class` and one value for
   `setvar` (a `setvar` argument is dropped). The search for tables goes constructor by constructor, in the order the
   constructors first appear in the library, trying tables in a fixed order, and keeps a combination only while every
   statement of the library whose constructors all have tables is *valid* in it: at every assignment of values to the
   statement's variables, its conclusion has the value 1 wherever all its hypotheses do. The statements are every
   assertion about truth of the pool (before the kept propositional section) and of the train part (Tarski's system S2):
   2,001 statements, never the kept section's, never the panel's sections. The first `CAP = 8` interpretations in the
   search's order are kept (`interpretations.json`; 1,081 tables tried).
2. **The filter** (`rsi6/learner/countermodels_mm.py`, `CMProver`). Design x's typed search, unchanged except for one
   check: when a goal is selected for expansion, before any unit is spent on it, it is dropped if some interpretation
   refutes it, that is, if at some assignment of the theorem's variables where all the theorem's hypotheses have the
   value 1, the goal has the value 0 for every value of its open variables (a goal with more than four open two-valued
   variables is not checked). The check unifies nothing and costs no unit; its CPU is measured with the search's.
3. **Kept in step with the library** (`countermodels_mm.Filter`). Whenever a statement joins the search's library, every
   interpretation that has tables for its constructors must make it valid or is dropped, and one that lacks a
   constructor (`E!` and `E*` are defined only in the panel's sections) is extended by the first table, in the same
   order, that makes the statement valid, or dropped if none does.
4. **The chain.** Generation 7 on the train part runs with the filter, guided by M6; the model it hands on (M7S) is made
   by design x's improver, unchanged, from that generation's accepted proofs; the test runs M7S with the filter.

**Why a dropped goal cannot be derived.** If every statement of the library is valid in an interpretation, so is every
instance of it (the value of an instance at an assignment is the schema's value at the values of the substituted
trees), and a step whose instantiated hypotheses have the value 1 gives a conclusion with the value 1, assignment by
assignment. A derivation from the theorem's hypotheses therefore gives the value 1 wherever those hypotheses have it, and
a goal that has the value 0 there, whatever its open variables become, has no derivation from this library. Distinct-
variable conditions are not used: a schema valid at every assignment is valid at those they allow, so this only admits
fewer interpretations. The kernel's checker decides every proof, as before; `rsi6/tests/test_countermodels.py` checks on
fourteen train theorems that the filtered search finds the same proofs with no more units.

**What was invented** (`interpretations.json`). The tables of `->`, `-.`, `<->`, `/\`, `\/` and the other connectives are
the classical truth tables; `A.`, `E.` and `[ y / x ]` leave their formula's value unchanged; `F/` is constantly 1; `=`
between the classes of two individuals has the value 1. With one value for individuals, the library forces these: the
system found, from the statements alone, the semantics of a world with one individual. The eight kept interpretations
differ only in the table of membership `e.`, which no statement of the train part fixes. Domain-independent: the same
code would search tables for any language given as typed constructors and schemas.

**Development before this plan (train part only; nothing of the panel).** Run after the lemma line closed, to see what
the filter does before any arm on the panel:

* Probe 1: 59 train theorems (every sixth), M6, 20,000 units, the filter checking every new subgoal as well, with the
  first 64 interpretations: the same 49 theorems proved; 3% fewer units; 2,657 goals and 4,439 candidates dropped; 1.6
  times the CPU per unit.
* Probe 2: 119 other train theorems (every third), the filter checking only at selection, one interpretation: the same
  88 proved; 1% fewer units; 25,757 goals dropped; 0.97 times the CPU per unit.
* What the probes say: the goals the filter refutes are, nearly all, goals the search would have given up cheaply (they
  sit deep in a proof, with few bits left). The design was then fixed as above (selection only, eight interpretations),
  to keep the CPU per unit within the factor of 1.15.
* A smoke test of the driver ran every arm at 300 units a theorem (1.5% of the budget) into a scratch directory, to test
  the code path; it ran the panel's theorems. Its counts, as printed: generation 7 S 99 and I 98 of 354; test T0 26, I
  189, S 188, IS 192, R 3 of 504. Nothing was changed after it. It is disclosed because it touched the panel.

## Arms (every arm starts from the same M6 and spends the same units)

| Arm | Generation 7 (train part, 354 theorems) | Test (development panel) |
| --- | --- | --- |
| **S**, the chain with the filter | the filter on, guided by M6; M7S made from its proofs | M7S, the filter on |
| **I**, the incumbent | design x's typed search, guided by M6 (attempts 1 to 4's arm I, re-run); M7I | M7I |
| **IS**, the filter with the model held fixed | (I's) | M7I, the filter on |
| **R**, random interpretations | (I's) | M7I with eight interpretations whose tables are drawn at random and never checked against any statement (`random.json`; a missing constructor gets a random table) |
| **T0**, nothing learned | (none) | no model, no filter |

* Generation 7: one attempt per theorem in database order at **20,000 units**; the library is the pool's statements,
  the train part's axioms and definitions as they come, and what the pass proved. Test: the **development panel**, one
  attempt per theorem at **20,000 units**, the library every earlier statement except the kept section's.
* The search, the improver and the filter are deterministic: one run of each arm. Arms I and T0 must reproduce attempt
  4's records (rows and proofs), and generation 7 of arm I attempt 4's model; arm S's test is run twice (the replay
  check: rows and proofs byte-identical).
* **Not run**: a designer's semantics in place of the invented one (the counterpart of arm H of the lemma line). In this
  framework, with one value for individuals, the only semantics a designer could give is the one the finder found (the
  classical tables, with quantifiers leaving values unchanged), so the arm would be IS. The recursion half (interpretations
  invented again after a generation that used them, against one generation given the chain's whole budget) is the step
  after a pass and its replication.

**Panel** (unchanged): attempt 1's development panel, `rsi6/results/lemma_invention_20261211/panel_dev.json`, 504
theorems of the auxiliary axiom schemes (379) and uniqueness (125), sha256
`b5a5760024bcec1f07b4afb1cdb173553684dad545b14ab96f647e36942352ee` (checked by the driver before use). No part of this
mechanism was made from it. The replication panel of attempt 1 (589 theorems of amendment 7's registered test) stays
untouched: it is used only after a pass.

**Data hygiene.** The interpretations are invented from statements of the pool and of the train part only. During the
test they are checked against, and extended by, the statements that join the library, which are the statements every
arm's library holds; no proof of any panel theorem is read by anything, and the model learns only from generation 7's
accepted proofs of train theorems.

## Metric and gate

Primary metric: theorems of the development panel proved (an accepted proof), arm by arm, paired by theorem.

**The gate passes only if all of these hold:**

* **(a)** S proves at least 5 more panel theorems than I (1% of 504), gains more than it loses, and the exact McNemar
  test of S against I has a Holm-adjusted p below 0.05;
* **(b)** IS proves more panel theorems than I, gains more than it loses, and the Holm-adjusted McNemar p of IS against
  I is below 0.05 (the filter helps with the model held fixed, apart from the retrained model's variation);
* **(c)** at least half of the theorems S proves and I does not are theorems in whose search (S's) the filter dropped
  at least one goal;
* **(d)** compute: S's CPU per unit on the test is within a factor 1.15 of I's; if not, a CPU-matched control of I is
  run as section 14.3 fixes (I's test budget raised in steps of 10% until its measured CPU lies within +-10% of S's; the
  first run inside that band is scored) and S must also prove at least 5 more than it with exact McNemar p below 0.05;
  if no run lands in the band, the comparison is void;
* **(e)** validity: every accepted proof of every arm is accepted by both checkers.

**Family.** This is the first protocol of mechanism 2; none came before it in its line. The family is its two
comparisons, S against I and IS against I, corrected by Holm's procedure at family-wise level 0.05 (section 14.2).

**Reported beside the gate (decides nothing):** R against I and IS against R (valid interpretations against arbitrary
ones); S against IS (what the model made with the filter adds); I and S against T0; generation 7's counts for S and I;
goals dropped per arm and the theorems with at least one; the interpretations kept, dropped and extended during each run
(which statement extended which constructor); units on the theorems both arms prove; counts by section; units and CPU
per arm; whether arms I and T0 reproduce attempt 4's records; the replay.

## Compute

One core, about forty minutes. The runs go in this order on one worker (`run.sh`), so that the arms the gate compares
run under the same conditions: generation I, generation S, test I, test S, test IS, test R, test T0, then test S again
(the replay). From attempt 4's records on a slower machine (generation 7 about 290 to 370 CPU-seconds, a test about 410
to 450) and this machine's probes (0.066 to 0.074 ms a unit), the eight runs take about 2,400 CPU-seconds. CPU is
measured (process time) for every run. Track B's run uses the other core at the same time.

## What is expected, said beforehand

**The gate is unlikely to pass.** The probes on the train part found no theorem that the filter wins or loses and saved
1 to 3% of units: the goals that a one-individual semantics can refute are, nearly all, goals that a cost-bounded search
already abandons cheaply. The panel's sections are about quantifiers, substitution, non-freeness and uniqueness, which
the invented interpretations flatten (`A.` changes nothing, `F/` is always 1), so fewer panel goals than train goals
should be refuted. What the run measures that the probes could not: whether the few refuted goals on the panel lie high
enough in a proof to matter, and what the model made with the filter does (S against IS). If the gate fails, the next
run of this line diagnoses the records and makes one fix; the records already point at the cause such a fix would aim
at, the one value given to individuals, which forces every quantifier to be the identity.

## What a pass would and would not show

It would show that interpretations the system found for its own language, with nothing given about what the
constructors mean, let the chain prove more theorems of sections it never learned from, at equal units and measured
CPU, with the model held fixed and through the chain. It would not show recursion (interpretations re-invented from
what the filtered generations found), a second form of the package, or anything about the sealed targets and reserves,
which stay sealed. No section of `set.mm` past the development sections is opened.

## Novelty

* **A new mechanism, attempt 1 of its line.** Earlier approaches of Track A: lemma invention, four attempts (lemmas by
  compression, kept by measured use, generalized to the most general statement of their steps, a provenance primitive),
  abandoned on 2026-12-13. Before Track A: designs w and x and their chain (amendments 7 and 8) learn which candidates to
  try; the proof-search studies of 2026-12-02 to 12-04 reused whole proofs and filtered premises by shape
  (`rsi6/learner/shape_filter.py`), never by a semantics. The closest earlier run in either repository (found by
  searching both repositories and this one's history for countermodel, truth table and semantic filtering) is Phase N
  of the program-synthesis line (July 2026; commit `b499699`, removed from the tree on 2026-11-22): it refuted
  conjectures of a propositional calculus by a bounded search over truth assignments under the designer's truth tables
  of `not` and `imp`. It did not search for interpretations, which here are found with no semantics given, and it did
  not prune a proof search. Nothing in `sakana-experiments` uses a countermodel.
* **Closest published work** (`LITERATURE.md`): Gelernter's geometry machine (1959) and Reiter (1972, 1973) drop
  subgoals that are false in a model, a model given by hand (Reiter names automatic model construction as open);
  Bruynooghe, Vandecasteele, de Waal and Denecker (1998, 1999) search for a finite pre-interpretation that proves one
  query of a logic program has no solution; SCOTT (Slaney, Lusk, McCune, 1994) and Prover9's semantic guidance steer a
  saturation prover with models found by a model finder; MaLARea SG1 (Urban et al., 2008) turns countermodels into
  features for learned premise selection; MaGIC (Slaney, 1995) enumerates small matrices that validate a logic;
  Zeno, ACL2s and IsaCoSy refute subgoals or conjectures by testing with the intended semantics; ATLAS (Wang et al.,
  2018) learns abstractions that prune program synthesis from training problems.
* **What is new here**, as far as the scan of 2026-12-13 could check: interpretations of *every* constructor of a
  language, found with no semantics given so that the system's whole library is valid in them, kept valid as the library
  grows, and used as a sound filter on goals inside a learned backward-chaining proof search whose next model is made
  from the proofs the filtered search finds; measured against the same chain without it, with the model held fixed,
  against unvalidated random interpretations and against the search with nothing learned, at equal units and measured
  CPU. The scan could not read arXiv beyond 2026-12-11's listings.

## Reproduce

```sh
python -m rsi6.fetch setmm
export PYTHONPATH=$PWD OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m rsi6.tests.test_countermodels
python -m rsi6.experiments.dev_countermodels invent            # interpretations.json, random.json (frozen)
sh rsi6/results/countermodels_20261213/run.sh                  # the arms, one worker
python -m rsi6.experiments.dev_countermodels read              # reading.json
```
