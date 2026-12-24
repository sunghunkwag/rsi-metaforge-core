# RSI MetaForge Core

[![CI](https://github.com/sunghunkwag/rsi-metaforge-core/actions/workflows/ci.yml/badge.svg)](https://github.com/sunghunkwag/rsi-metaforge-core/actions/workflows/ci.yml)
[![RSI-6 tests](https://github.com/sunghunkwag/rsi-metaforge-core/actions/workflows/rsi6-tests.yml/badge.svg)](https://github.com/sunghunkwag/rsi-metaforge-core/actions/workflows/rsi6-tests.yml)

An experiment on **recursive improvement of a capability-acquisition mechanism**. One learner
enters every environment with the same code, modifies its own learning mechanism, and keeps a
modification only when it passes a gate on kinds of environment the search did not see. The
environments are published benchmark families from operations research and prediction, fetched
as data and scored against their published references; a third form, formal proof, reads the
Metamath database `set.mm` and accepts a proof only if the checking rule of the language does.

## Status (2026-12-24)

* **RSI-13 (2026-12-24, instruction 49): a system that keeps what it finds out. Gate R3 is passed by the rule of its plan, in four of eight chains where two were asked for; growth comes to rest again at 70%, and there is no take-off.** A new package, [`rsi13/`](rsi13/README.md), on RSI-12's system. RSI-12 kept the steps by which it finds things out and forgot what it had found. Here everything that is found out becomes a form, an expression over places instead of
  variables, that is known again in any later question for a few hundred units; so what the system can do grows with what it has found, from nothing to some twenty thousand forms. The same program without the memory, with the same units, tries and seeds, is the control. In every round of such a chain the improver that the system made of itself had to be better than the one that made
  it, also when that one got everything on top that the change had cost, and the best mind that it made better than the mind before and than one long generation with the whole budget, on two sealed panels each. Nothing hangs by a hair: the weakest deciding comparison of the four chains has a corrected p of 3 in a million, among 393 tests. **It took two tests.** In the first,
  five of eight chains passed all comparisons, but the plan's own safeguard failed (a change by lot passed R1 in 9 of 40 cases, a tenth is allowed; seven of the nine at level 1, where a mind that knows no rule gains by any), so its gate was void and nothing was claimed. A second plan with eight new chains counted that null where the gate decides; there it passed in 2 of 32.
  A run before both was void: a study within a study shared a row of the record, a fault that had spoilt the experience of all chains with a memory without a sign. **What
  also holds:** the system that remembers is ahead in all eight pairs of chains, 69.7% against 66.5% of 7,994 sealed quantities with 100,000 units each (RSI-12: 62.3%). That is 3 points, where the plan had expected 5 to 14. **What does not:** that it is now the size of its world that holds the
  system back (two of four seeds, three were asked for); and there is no take-off, the growth rests again after four to five levels. In physics nothing is gained. On a draft pull request, not merged.
* **RSI-12 (2026-12-23, instruction 48): a system that improves what it improves itself with. Gate R3, the only thing that this repository calls recursive self-improvement, is passed by the rule of the plan, for the first time and by no more than the
  rule asks: in two of eight chains. It comes to rest after four levels; there is no take-off.** A new package, [`rsi12/`](rsi12/README.md). The system is given nothing but the values of a quantity, at points that it chooses, and finds out what the
  quantity is made of; the quantities are the rates of published models of living cells written out in full, with 2 to 300 variables. It finds its own rules for taking a question apart. The improver is the same system turned on itself: it explores, makes a
  new mind out of what it met, notes which changes of its own 20 settings paid, and takes a step. In three rounds in a row the improver that it made of itself had to be better than the one before, also when the one before got everything on top that the
  change had cost, and the best mind that it made better than the mind before and than one long generation with the whole budget, on two sealed panels each. One chain passes everywhere by a wide margin; the other hangs on one comparison (corrected p
  0.044). **The other six do not pass:** in two one long generation was as good as the second mind, in two the old improver with more was as good as the new one, in three the fourth mind was hardly better than the third, and in two an improver made itself worse. On
  7,994 sealed quantities the share found out with 100,000 units grew from 9.6% at birth to 28, 48, 57, 61 and 62%, against 53% for one long generation with the same budget. What the later levels learn does not help in physics. On a draft pull
  request, not merged.
* **RSI-11 (2026-12-23, instructions 46 and 47): a system that finds published laws of nature from numbers alone and gets better at it by its own
  work. By the plan's rule the leap holds and the recursion pays; there is no take-off.** A new package, [`rsi11/`](rsi11/README.md), without
  attention or transformers, as now the whole repository ([`docs/removals/`](docs/removals/20261222_attention.md)). The system names values for the
  variables, is told the quantity, and looks for an expression that gives it. Two things improve by its own work: the tongue in which it says laws
  (what every symbol costs in every place, and operations of its own) and its way of asking (which variables it holds still, and where). It lives for
  ten days among 725 rate laws of living cells and is then examined on sealed laws. Ten lives, planned and pushed before the runs: with the same
  computing it finds 78% of 848 sealed rate laws and found 20% at birth (A1); of 72 laws of physics and dynamics, a field that it never met, 81% and
  53% (A2); in all ten lives it finds more rate laws than the system as it was born does with a thousand times the computing (in physics a hundred
  times nearly makes up for a life). A life that learns with what it learnt ends 11.7 points of 100 ahead of the same work learnt from once (B1, 10 of
  10 lives). **What does not hold:** the first five days bring 54 points and the next five 4; what the later days add does not help in physics (-1.1);
  a way of asking written by hand is as good (-1.3), and a ready-made rule for putting laws together is better (-10.7). The laws are known ones and
  their values exact: nothing new about nature was found. The first registered run was void (it ran out of memory). On a draft pull request, not
  merged.
* **RSI-9 (2026-12-22, instructions 41 to 43): a learner of any stream of bytes that writes its own next parts. By the plan's rule
  the claim holds: both halves of the hypothesis in one registered test, and the recursion pays more with age. The system is level
  with a rule a person wrote, and there is no take-off.** A new package, [`rsi9/`](rsi9/README.md). The learner is a list of short
  programs that are strings of bytes, so the one thing it does, predicting what comes next, is also how it writes its next parts
  (after reading which parts helped before) and how it judges them; at birth it knows no structure at all. The parts settle who joins
  and who leaves by exchanging inner products of their opinion vectors (the council, instruction 43). The first registered run was
  void: after its reading a defect of the core was found (a grown author lost its place in its record whenever it was asked), and the
  test was made again with the repair and sixteen new lives ([`rsi9/PLAN_2.md`](rsi9/PLAN_2.md), pushed before the runs). On 22 kinds of
  real data no part of the system had met, at equal computing, in 16 of 16 lives: after its life the system needs 9.4% fewer bits than
  at birth (A1); its author of the last day makes better modifications than its author of birth, by 5.3% awake (B1) and 0.9% asleep
  (B2); a life whose author improves too ends 4.0% ahead of one whose author never changes (C1), and the lead widens by 0.17% with
  every doubling of the age (D3, 13 of 16 lives). **What does not hold:** the learner's own writing is level with hand-written variation
  of the record (-0.3%, p 0.96), and growth slows in days: a doubling of the age adds about half a per cent, so most of what a life
  brings is there after four days. On these excerpts of 16 KB everything else known adds 3 to 4%: the floor is near. The council brings
  3.2% over trying parts one by one, with 0.6 of the CPU. On a draft pull request, not merged.
* **RSI-8 (2026-12-21, instructions 39 and 40): the improver is what gets improved. The first half holds at the level
  of the mechanism, the second does not; by the plan's rule the claim does not hold.** A new package,
  [`rsi8/`](rsi8/README.md), on RSI-7's engine. RSI-7 selected a search rule as a solver and found that it did not
  become a better improver. In RSI-8 the object that is improved is the improver itself: a rule of the same 171
  numbers, scored on small fixed jobs of improving solver rules, that searches for its own successor on that
  criterion; a second arm gives the rule ternary connections (-1, 0, +1 with a gain a unit; the Owner's reference of
  instruction 40). Two swap tests decide the claim (`rsi8/PLAN.md`, fixed and pushed before the runs): the same job
  and budget, only the improver exchanged. **A1 holds**: after six generations the improver hands on better solvers
  than the improver it started from, on 400 improving jobs on sealed families (+0.116; 6 of 6 loops), and better ones
  than separable CMA-ES does (+0.124). **B1 does not hold**: as the maker of the next improver it is ahead of its
  start by +0.016, with the same sign in each of six loops, but over the test's 18 cells the exact p is 0.069 (0.138
  in the family of nine with RSI-7's comparisons). Who searched made no difference (the frozen starting improver
  +0.124, separable CMA-ES +0.121, the ternary arm +0.124), the recursive arm had stopped adopting candidates by
  generation 6, and the gain does not carry to RSI-7's full-size improving job (+0.0002). The reading took CPU for
  the level-1 comparisons from figures that were not interleaved; a supplement measured them interleaved (ratios 0.99
  to 1.02) and the registered reading is left as it was made. On a draft pull request, not merged.
* **RSI-7 (2026-12-19, instruction 37): a search rule that searches for its own successor. One registered miss, one
  pass by a second protocol, one structural miss.** A new package, [`rsi7/`](rsi7/README.md), built so that both
  halves of the hypothesis can be measured in minutes: one interface for every problem (a black box over a vector of
  numbers), a learned search rule of 171 numbers that is run on the problem of finding its own successor, and a C
  core that makes about 7,000 runs a second on two cores. **The registered test (`rsi7/PLAN.md`) did not pass by its
  rule for either start.** From a designed rule the first half holds on a sealed panel of kinds no rule was improved
  on (learning from data, control, scheduling and assignment, fitting differential equations, analytic families):
  after eight generations the rule beats its start (+0.188) and separable CMA-ES itself (+0.118), 6 of 6 loops each;
  the second half does not (as an improver the later rule is slightly worse, -0.0082, 6 of 6 loops), and who searched
  made no difference. From blank rules both halves are large in five loops of six and one blank rule never took a
  step (exact p 0.0625). **S2**, a second protocol with one fix aimed at that cause, on six new seeds: both halves
  hold with the first protocol counted in the family (+1.043 and +0.149; 6 of 6 loops). **S1**, a change of the
  rule's frame proposed by the working session (a designer intervention): it improves the train families and not the
  sealed panel (-0.006, p 0.33). Every loop levels off within eight generations at a level set by the frame; nothing
  here improves without bound. Merged into `main` on 2026-12-19 by the Owner's instruction 38, as a record of what
  was measured and not as a success.
* **Track R, run 6 (2026-12-16, 19:53 KST): R1's null calibration read; meta-generation 1 screened; the path R2 needs
  built; R2's null calibration and meta-generation 2 launched.** R1 fails on both of its nulls on the development
  panel's 504 theorems with no comparison void (B0 under another fold salt: 316 against 314 and 314, McNemar p = 0.75
  and 0.77; a random edit of B0: 314 against 315 and 316), so the gate can fail and is not void, and R1 may be used.
  Meta-generation 1 of main's line: **0 of 13 candidates beat their parent by more than the noise margin m = 8** (0 of
  12 internal edits; best +5, mean +1.5), and both Metamath checkers accept all 12,575 proofs of the plan. The harness
  never called an improver's own `self_edit`, so no improver I' could exist and R2 could not be used; this run built
  that path (fixed machinery, with tests): a self-edit stored as a version of I, proposals from a pinned archive
  snapshot, and R2's first part (Fisher's exact test, Holm). Registered in main's ledger chain and launched as plan
  `track-r-main-mg2`: R2's null calibration (I0 against I0 under other meta-seeds, and against I0 with one random edit
  of its own genome, 24 proposals each), whose 72 proposals are also meta-generation 2 (67 builders to screen). No gate
  decided anything, no sealed panel read, no designer intervention
  ([`rsi6/results/track_r/run06_20261216/README.md`](rsi6/results/track_r/run06_20261216/README.md)).
* **Track R, run 5 (2026-12-16, 07:53 KST): main's line starts; R1's procedure fixed with failing tests first; R1's
  null calibration and meta-generation 1 launched.** The first run under instruction 36. Main's line keeps its own
  records: an archive that begins with the 19 records both Track R lines share, byte for byte
  ([`rsi6/results/track_r/archive_main.jsonl`](rsi6/results/track_r/archive_main.jsonl)), and a ledger chain anchored at
  shared ledger record 9923 ([`rsi6/ledger/track_r_main.jsonl`](rsi6/ledger/track_r_main.jsonl)), whose next records
  are run 4's deferred bug-fix record of the sandbox and this run's bug fix of R1's procedure: its arms now run
  interleaved generation by generation, the cheaper arm of a comparison is raised whichever it is (F included), and a
  match at the twentieth step is compared (three tests fail on the old procedure and pass on the new). On a hosted
  runner, plan `track-r-main-mg1` redoes R1's two null calibrations by the registered procedure and screens
  meta-generation 1: 12 one-field edits of B0 that I0 proposed from main's archive (none ranked: the edit model has no
  events yet) and one language-model candidate (a cumulative training record and a curriculum that tries first the
  theorems the record says least about), admitted after an audit and a smoke run beside B0. No gate used, no sealed
  panel read, no designer intervention ([`rsi6/results/track_r/run05_20261216/README.md`](rsi6/results/track_r/run05_20261216/README.md)).
* **Instruction 36 (2026-12-15, about 21:30 KST): "No merge until it succeeds."** The Owner's answer to the question of
  Track R's runs 2 to 4. Draft pull requests #81 and #82 (the second Track R line) are not merged unless that line
  succeeds by the gates of instruction 35; the scheduled runs stop waiting and continue Track R on `main` alone (R1's
  three defects fixed with failing tests first, R1's null calibration redone, then one meta-generation per run), with
  their new records in an archive and a ledger chain of their own, so that the other line stays mergeable
  ([`rsi6/OWNER_DIRECTIVE.md`](rsi6/OWNER_DIRECTIVE.md), instruction 36).
* **Track R, run 4 (2026-12-15, 19:53 KST): still no decision on how the two Track R lines join, so nothing written to
  the archive or the ledger on `main`; the other line's meta-generation 5 read, that line reviewed, and the sandbox's
  read boundary fixed.** Meta-generation 5 of draft pull request #82 (finished on a hosted runner, not collected by
  that line) was read from committed copies: 0 of its 14 candidates beat their parent by more than 8 theorems (0 of 12
  internal edits; best 172 of 252, best gain +4), every output agrees with what its job logged when writing it, and
  both Metamath checkers accept all 16,387 proofs. On that line meta-generations 3 to 5 are three consecutive misses of
  the six after which generation stops for one registered designer intervention; over its 70 candidates one beat its
  parent by more than 8, where 1.25 would be expected if no edit had any effect. A read-only review of #81 and #82 found
  their internal stream to be the starting improver's own (it replays exactly) and their records to extend `main`'s
  without rewriting them, and four gaps in how their language-model stream is recorded. **Bug fix, with failing tests
  first:** a version could read the repository's git store and the outputs of builders screened before it in the same
  job, write outside its run directory through `os.open`, and pass the audit with NumPy's file functions; all are now
  refused, no stored version used any of them, and no reading changes
  ([`rsi6/results/track_r/run04_20261215/README.md`](rsi6/results/track_r/run04_20261215/README.md)).
* **Track R, run 3 (2026-12-15, 07:53 KST): still no decision on how the two Track R lines join, so again nothing
  written to Track R's records on `main`; the other line's meta-generation 4 read, and what screening can resolve.**
  This run collected the fourth meta-generation of draft pull request #82 (finished on a hosted runner, not collected
  by that line) and read it from committed copies: 0 of its 14 candidates beat their parent by more than the margin of
  8 theorems (0 of 12 internal edits; best 172 of 252), and both Metamath checkers accept all 13,683 proofs. Read over
  all 64 builders screened so far, without a claim: the gains of candidates over their parents are distributed like the
  differences between fold salts of the same builder (1 of 56 cleared the margin; 1.0 expected if no edit had any
  effect); the one that cleared it led the matched B0 by 10 theorems on the half of the development panel it was
  screened on and by 4 on the other half; its best lineages would need 178 to 180 of 252 when the union of everything
  any builder proved is 181; and one screen resolves gains of about 8, against edit effects of a few theorems. #82 still
  merges cleanly into `main`. During this run #82's line resumed (it collected meta-generation 4, with records equal to
  this reading, and launched meta-generation 5); the Owner's decision is still asked for
  ([`rsi6/results/track_r/run03_20261215/README.md`](rsi6/results/track_r/run03_20261215/README.md)).
* **Track R, run 2 (2026-12-15 KST): a second, parallel Track R line found; nothing written to Track R's records on
  `main`.** Draft pull requests #81 and #82, started from `main` after run 1 and not merged, repair R1's procedure and
  have run meta-generations 1 to 3 on hosted runners (the fourth is running): by their records one of 42 screened
  candidates cleared the screening margins, and it failed development qualification (329 of 504 against the
  CPU-matched B0's 315, but 329 also for one generation given the whole budget). This run confirmed against the
  registration the three defects of `main`'s R1 procedure that #82 repairs, collected run 1's two null calibrations
  (both fail R1, as a null should, but neither ran as registered, so R1's null calibration on `main` is still
  outstanding), and recomputed #82's development reading and its two repaired nulls exactly (every proof passes both
checkers). No
  meta-generation was launched, so that the append-only archive and ledger do not fork; the Owner decides how the two
  lines join ([`rsi6/results/track_r/run02_20261215/README.md`](rsi6/results/track_r/run02_20261215/README.md)).
* **The direction from 2026-12-14 KST (instruction 35): Track R, the recursive improver.** After a
  second review of the whole repository found that the only compounding ever measured here (the
  proof form's chain, amendments 7 and 8) came from a builder its designer fixed, and that knobs
  turned inside a fixed frame saturated, the Owner approved one line for every scheduled run: the
  system changes **the procedure that builds its next generation** (data selection and weighting,
  the observers of its premise-ranking model, the objective and its fitting, how the search spends
  its units, the curriculum) **and the procedure that proposes those changes**. The builder B and
  the improver I are versioned by content hash in [`rsi6/improver/`](rsi6/improver/); they cannot
  touch the kernel, the checkers, the panels, scoring, the gates or the ledger. Exploration keeps an
  archive of screened versions on development panels and claims nothing; claims are made only by
  three gates registered before the first candidate
  ([`rsi6/registry/track_r.json`](rsi6/registry/track_r.json)): **R1** (a found builder beats the
  starting builder on a sealed panel at matched compute, then replicates on a second), **R2** (an
  improver changed by its own edit produces better changes than its parent) and **R3** (three
  successive R1 levels, each found by an improver that passed R2). Only R3 may be called recursive
  self-improvement. Tracks A and B are on hold with their records kept, and process L is superseded
  (language-model proposals continue only as one proposer inside the improver)
  ([`rsi6/OWNER_DIRECTIVE.md`](rsi6/OWNER_DIRECTIVE.md), instruction 35; records in
  [`rsi6/results/track_r/`](rsi6/results/track_r/)).
* **Track R, phase 0 (machinery; 2026-12-13 UTC, run 1): no candidate generated yet, no gate used,
  no sealed panel read.** The sealed panels are pinned by hash: S1, the 369 theorems of "Subclasses
  and subsets" and "Basic operations on classes", and S2, the 300 theorems of "The empty set" through
  "Power classes", sections no search has read (no theorem of the region already read is unused).
  The starting builder B0 is design x's builder as a version of the modifiable surface; through the
  new harness it reproduces the chain's next step exactly, here and on a hosted runner (generation 7
  from M6: 192 of 354 train theorems, 602 events, the same model; 318 of the 504 development-panel
  theorems; every row and proof identical, all 510 proofs accepted again by both checkers). The
  improver I0, the sandbox, the archive and the self-application link (a builder's `build` also
  fits the model that ranks the improver's edits) are built and tested; the gates (ledger record
  9920) and the rule for when a candidate qualifies for a sealed panel (record 9922) were
  registered before any candidate. Two bugs of the harness were fixed with failing tests first
  (record 9921); one voids a calibration job, which is redone. The screening protocol is calibrated:
  B0 screens 160 of 252 development-panel theorems and seven other fold assignments of its model
  selection 156 to 165, so a candidate must prove more than 8 more than its parent to count as
  beating it (record 9923); with B0 the chain's train pass is saturated (192, then 193 of 354).
  Running on hosted runners: R1's null calibration
  ([`rsi6/results/track_r/README.md`](rsi6/results/track_r/README.md)).
* **The direction from 2026-12-11 to 12-13 (instruction 34; on hold since instruction 35).** The
  Owner chose two lines, run twice a day by scheduled runs that commit directly to `main`:
  **Track A**, lemma invention in the proof form (the system invents lemmas from its own verified
  proofs and adds them to its library), and **Track B**, latent-space reasoning rebuilt around one
  TRM-style tiny recursive backbone in `latent/`, one technique per run. Their readings follow.
* **Track A (lemma invention): abandoned after its original attempt and three fixes (development, 2026-12-11 to
  12-13).** Every attempt invented lemmas from the chain's own accepted proofs of the train part (Tarski's system S2),
  both Metamath checkers accepted every lemma, and the next generation's model learned from proofs that cite them; none
  passed the gate fixed by attempt 1 on 504 panel theorems no lemma or model was made from: attempt 1 (lemmas by
  compression) and attempt 2 (kept by measured use) 320 against 318; attempt 3 (each lemma the most general statement
  of its steps) 323; **attempt 4 (2026-12-13; the next model given a primitive that tells an invented lemma from a given
  statement) 328 against 318** (18 gained, 8 lost, p 0.076, Holm 0.45 in the family of eight comparisons; against random
  fragments p 0.023, Holm 0.16), with only 7 of the 18 gains through a cited lemma, the same 7 as attempt 3. With the
  model held fixed the lemmas gain 7 panel theorems and lose 2, every gain through a lemma; nothing in four attempts
  moved that past 7, while the retrained model moves 15 to 18 panel theorems whenever the library changes, and
  set.mm's own lemmas of the train part do about as well (+8). By instruction 34 the line is abandoned; the next Track A
  run starts a new mechanism ([`rsi6/results/lemma_invention_4_20261213/README.md`](rsi6/results/lemma_invention_4_20261213/README.md);
  attempts 1 to 3: [`rsi6/results/lemma_invention_20261211/`](rsi6/results/lemma_invention_20261211/),
  [`rsi6/results/lemma_invention_20261212/`](rsi6/results/lemma_invention_20261212/),
  [`rsi6/results/lemma_invention_3_20261212/`](rsi6/results/lemma_invention_3_20261212/)).
* **Track A, mechanism 2, attempt 1 (development, 2026-12-13): countermodels the system invents for its own library; not
  passed.** With nothing given about what its constructors mean, the system searches for a table of every constructor
  such that every statement of its library is valid, keeps the tables valid as the library grows, and its search drops a
  goal one of them refutes (false where the theorem's hypotheses hold, whatever its open variables become), which has no
  derivation. It found the classical truth tables and quantifiers that change nothing: logic over one individual. On the
  504 panel theorems the chain with the filter proves **320 against 318** (2 gained, none lost, p 0.5): sound and never
  worse (the same proofs on every theorem both prove, fewer units on 192 of them, 1.9% fewer units in all, 0.98 of the CPU
  per unit), but far below the gate; generation 7 proved the same train theorems with the same proofs, so the model it
  handed on is the incumbent's. Random interpretations never checked against the library leave 5 theorems. The records
  point at the cause for the next fix (attempt 2 of at most 4): with one value for individuals the library forces every
  quantifier to be the identity, so nothing false because of quantifiers, substitution or uniqueness, the panel's
  subject, can be refuted ([`rsi6/results/countermodels_20261213/README.md`](rsi6/results/countermodels_20261213/README.md)).

* **Track B (latent reasoning), L01 and L02 (development, 2026-12-11 and 12-12): the backbone's gate passed and
  replicated.** In L01 a
  TRM-style backbone (one 2-layer core of 73,089 parameters applied recursively with deep
  supervision), trained on depths 3 to 6 of a depth-controlled generator in ProsQA's format whose
  shallow cues are tied by construction, answers every held-out problem to depth 12 (horizon 12, the
  panel's ceiling; read at chance-corrected accuracy 0.5); the same core applied once, at the same
  3.0e12 training operations and more CPU, stays at chance (horizon 2; McNemar on depths 7 to 12,
  Holm p < 1e-269 on every seed). A same-size model reasoning in explicit tokens matches the
  backbone from 16 applications of the core on; at 8 the backbone is far ahead. On ProsQA's own test
  split the backbone falls from 0.998 after one supervision step to 0.633 at the pre-registered four
  (it keeps iterating after it has the answer). The core is told which facts share a symbol; it
  does not learn routing by content
  ([`latent/runs/l01_trm_backbone/RESULTS.md`](latent/runs/l01_trm_backbone/RESULTS.md)).
  **L02 (2026-12-12): replicated.** On fresh seeds 3 to 5 and the panel fixed in L01 (3,000 problems
  no model had seen), the gate holds at L01's budget (horizon 12 against 2 on every seed; depths 7 to
  12: 1,800 of 1,800 against 851 to 934, Holm p < 1e-260), and also at half and at double the
  budget. The budget changes how far one supervision step reaches (mean right at depths 7 to 12
  after 8 applications: 1,428, 1,563, 1,640 of 1,800 from half to double), not the final answer; the
  core applied once stays at chance with twice the training. On ProsQA's split the backbone is at
  0.99 to 1.00 after one supervision step and 0.37 to 1.00 after four at every budget: it still does
  not stop. Next: the first technique, a learned exit, and a panel past depth 12
  ([`latent/runs/l02_backbone_replication/RESULTS.md`](latent/runs/l02_backbone_replication/RESULTS.md)).
* **Track B, L03 (development, 2026-12-12): the first technique, a learned exit, does not pass.** Ouro's exit (an exit
  distribution over supervision steps, trained with Ouro's entropy-regularized and improvement-labelled objectives; the
  backbone's weights stay bit-identical to the backbone alone) stops after 1.0 to 1.7 supervision steps on average and
  never after more than two, whatever the problem's depth; on a fresh panel of 78-node graphs to depth 36 its horizon is
  10 to 11 against 16 to 19 for the same backbone run for two steps on every problem (at most twice the exit's mean
  compute), on all three seeds (Holm p below 1e-30), and no threshold puts it above the fixed-step curve. It stays behind
  its off flag; the next run of the technique makes one fix (attempt 2 of at most 4). Reported beside the gate: **the
  backbone itself, trained on depths 3 to 6 of 30-node graphs, answers problems to depth 36 on 78-node graphs with four
  or five supervision steps** (seven to nine levels per step, no fall through sixteen steps on this panel; not yet
  replicated); on ProsQA's split the exit keeps 0.94 to 0.96 where four fixed steps fall to 0.74 to 0.77, still below
  one fixed step (0.98 to 1.00) ([`latent/runs/l03_learned_exit/RESULTS.md`](latent/runs/l03_learned_exit/RESULTS.md)).
* **Track B, L04 (development, 2026-12-13): the exit's fix 1 (attempt 2 of at most 4) does not pass, on two of three
  seeds.** The same gate and Q-exit, with the gate trained after the backbone, the backbone frozen, on problems of depths
  3 to 12 and graphs of 30 to 66 nodes (some need a second supervision step), with Stage II labelled by the next step's
  improvement. **The exit now depends on the problem** (Spearman 0.79 to 0.91 between depth and exit step, against L03's
  -0.14 to 0.58; about 2 steps at depths 7 to 12, 4.0 to 5.0 at depth 36) and on seed 8 beats the backbone trained to the
  same CPU at matched inference compute (horizon 34 against 26; 434 against 63 discordant problems, Holm p 2e-68). On
  seeds 6 and 7 it spends about one step more than an oracle (3.16 and 3.18 against 2.0 and 2.2; it almost never leaves
  after the first step), which puts the comparison at four steps, where the CPU-matched backbone reaches the panel's
  ceiling (the exit's horizons 36 and 31 against 36 on both). It stays behind its off flag; the next run of the technique makes fix 2
  ([`latent/runs/l04_exit_gate_training/RESULTS.md`](latent/runs/l04_exit_gate_training/RESULTS.md)).
* **Track B, L05 (development, 2026-12-13): the exit's fix 2 (attempt 3 of at most 4) does not pass, on two of three
  seeds.** L04's records put three quarters of the exit's extra steps on problems the backbone answers after one step,
  where Stage II's soft label trains the exit towards 0.56, just above Q-exit's 0.5. Sharpening the label (k = 300 instead
  of Ouro's 50, chosen on two throwaway seeds) moved the exit as aimed: it now leaves after the first step on 112 to 416
  problems (L04: 22 to 165) and its mean is below 3 on every seed (2.79, 2.91, 2.53), so the comparison is at three
  steps. But it also ends the deepest problems earlier (horizons 29, 30, 27 against L04's 36, 31, 34). Against the
  backbone trained to the same CPU at three steps it passes on seed 8 (27 against 26; 310 against 184 discordant, Holm p
  8e-8), is behind on seed 6 (29 against 32) and level on seed 7 (30 against 29 in horizon, 2,596 against 2,625 right);
  that control's own three-step horizon moves from 25 to 32 with its training budget. It stays behind its off flag; the
  next run of the technique makes fix 3, the last
  ([`latent/runs/l05_exit_sharp_label/RESULTS.md`](latent/runs/l05_exit_sharp_label/RESULTS.md)).

* **What holds.** In formal proof, a search whose premise-ranking model is rebuilt each generation
  from its own accepted proofs improves for three generations on 1,178 theorems no search had read
  (registered as amendment 7): with nothing learned it proves 186 of them at 20,000 units a
  theorem, then 596, 679 and 716 with the three models, and the third beats one generation given
  the chain's whole budget (610). It holds at both budgets under the registered rules and under a
  paired second reading (exact McNemar tests, Holm's correction). Every one of the 13,056 committed
  proofs of these tests and their chains is accepted by the kernel's checker and by a second,
  independently written checker.
* **What is narrower than first recorded.** Generations 4 to 6 (amendment 8): 724, 725, 735 at
  20,000 units. The registered threshold rules say the improvement extends to six generations at
  both budgets; paired tests support it at 100,000 units and not at 20,000, and no single step after
  the third generation is distinguishable from no change. The gains shrink: +410, +83, +37, then
  +8, +1, +10 ([`rsi6/results/paired_reread_20261207/`](rsi6/results/paired_reread_20261207/)).
* **What it is and is not.** The procedure that builds the next model is fixed and written by the
  designer; what grows is the set of proofs it learns from. That is expert iteration in one domain,
  with short proofs (median three inference steps): not a mechanism that improves its own way of
  improving, and not domain-independent. Units, not CPU, were matched; a model costs about 4 to 8
  times the CPU per unit.
* **The heterogeneous environments.** No modification has carried a second step. The open design
  accepted none of 912 candidates; process d adopted one field change through its gate (+0.0195,
  confirmation +0.0009); designs s, t and v found that what the kinds share is found in one pass.
* **Process L (stopped by instruction 34; its records stay).** A language model, run as sub-agents
  of the working session, writes modifications of the learner's code. Generation 1's nominee passed
  its gate by the plan's rule, but measured against the best answer the learner gives with nothing learned its learned
  change is -0.016: it answers better without being shown to acquire more. In generation 2 (arm A,
  2026-12-07) three proposers handed the brief and tools the generation 1 author left all wrote an
  exact model of the objective searched with no unit spent; the nominee gained +0.071 on the train
  kinds, almost all on quadratic assignment, and +0.004 on the four hidden gate kinds (all of it
  learned: with nothing learned it answers exactly as the incumbent), below the gate's 0.005:
  nothing adopted, arm B not run, the second half still untested
  ([`rsi6/results/process_l_20261201/`](rsi6/results/process_l_20261201/)).
* **Four ideas, tried (development, 2026-12-07).** A learner that simulates its own learning and
  picks its own version, with a self-model corrected by its own checks; a learner that grows its
  ways of looking instead of its solver; a goal-free engine; inheritance through a narrow channel.
  None passed the reading fixed before its runs. Closest: in a loop of three generations the
  self-model refitted on its own measurements chose final changes +0.020 better than the same model
  frozen (Holm-adjusted p 0.020), but its self-prediction did not improve, a picker with no model
  matched it, and nothing carried to unseen kinds; the other three acquired less than `d1`
  ([`rsi6/results/ideas_20261207/`](rsi6/results/ideas_20261207/)).
* **Self-expectation (development, 2026-12-08).** A second way of making the learner's model of
  itself, from verification runs only: a list of *ends* (on each kind where learning verifiably
  paid, the weights it moved and where it left them), tried on a new kind before learning, and a
  *gate* over its own evidence for keeping what it learned. The test fixed for it, by the rule
  the first self-model failed, was not passed: on three unseen kinds the learner with the model
  was +0.0037 (p 0.11) and +0.0018 (p 0.41) above the same learner without it (at least +0.005
  on both panels was required). The gate alone carried a little (+0.0036 and +0.0050, p 0.001
  and 0.0001, a description that decides nothing); the ends carried between development kinds
  that share descriptors (one kind's end, deployed on another without any learning there, scored
  above that kind's own learning) and not to the unseen kinds; and with six times the runs the
  first self-model's +0.013 was noise
  ([`rsi6/results/selfexp_20261208/`](rsi6/results/selfexp_20261208/)).
* **The sealed targets** (`facility`, `genassign`, `routing`, `satisfiability`; reserves `tour`,
  `colouring`) stay sealed by the Owner's decision of 2026-12-07: with one adopted generation the
  recursion claim cannot be tested. What has to hold before they are opened:
  [`rsi6/results/sealed_readiness_20261207/`](rsi6/results/sealed_readiness_20261207/).
* **Recovered two-domain studies.** In the fifth exploratory study, proof counts increased
  and forecast error fell together on both panels from G1 through G4. The fitting procedures
  stayed fixed as their training records grew. [Runs, controls and limits](rsi6/results/two_domain/).
* **Continual weight-space learning (development).** A learner carries predictor weights and a
  reward-trained update policy across forecasting and scientific regression. On two disjoint
  streams it scored 0.00114 and 0.00459 above resetting both each episode, averaged across the
  two domains. It beat fixed ridge on one stream and fell behind it on the other. Two of four
  earlier tasks scored lower on reacquisition. On fixed tasks, adding residual statistics
  produced one joint gain on A and none on B. Both panels missed the two-step criterion.
  [Results and resumable checkpoints](rsi6/results/latent_stream/).
* **Shared prediction policy (development).** On two disjoint panels the same three
  transitions, G3 to G6, improved both M4 forecasting and SRSD regression. The same
  checkpoints repeated the three gains on 4,096 additional series and new samples of
  the same 39 laws. Only the forecasting endpoint gains survived correction. Learning
  the two domains separately scored higher on regression.
  [Trajectories and controls](rsi6/results/skill_transfer/).
* **A fresh policy at every generation (development, 2026-12-12).** The
  [update-rule study](rsi6/results/update_rule/) changes how a learner
  spends a single step of fixed length. Only the update rule survives between
  generations. Two separate panels compare it to a fixed gradient, independent
  learners and a control that accumulates gradients at the initial rule.
  In the first attempt none of six transitions improved both domains in both panels.
  [Replaying the training prefix](rsi6/results/update_rule_fix1/) also failed.
  [Removing expert identity preferences](rsi6/results/update_rule_fix2/)
  gave four positive endpoints but only one simultaneous step.
  [Conditioning the direction on each task's observation backtests](rsi6/results/update_rule_fix3/)
  improved both domains on both panels for five consecutive steps. **The fixed
  window failed confirmation.** On unseen queries, panel B regression declined
  at every step. The controls did not establish a recurring advantage from
  changing the update rule or from sharing feedback across domains.
* **An optimizer that applies its own step to itself (development, 2026-12-13).**
  The [registered transfer study](rsi6/results/recursive_optimizer/)
  trains on quarterly histories, admits changes on fresh source problems and
  tests the same optimizer on digit recognition, chess endgame classification
  and resource allocation. A separate control freezes only the outer optimizer.
  In both panels the correct-class log score improved for 16 consecutive
  updates on both classification tasks. The allocation bound improved for
  ten. The fixed accelerated solver still produced better mean packing
  values at G16. Matched outer step lengths explained much of the early
  gain. The study includes portable checkpoints and independent replay.
  The [G16 to G24 follow-up](rsi6/results/momentum_transfer/) removed
  the component of momentum opposing descent. Both classification log
  scores and both allocation measures rose together for four more steps
  in both panels. On 90 new, larger cases, feasible value averaged 98.58%
  of the best known value versus 98.11% for Nesterov. One panel missed
  the corrected significance threshold. Both streams stalled at G23 and G24.
  A [source-only continuation](rsi6/results/annual_momentum/) admitted
  six of sixteen changes on shorter annual histories through G32.
  Ten proposals improved the new task but harmed quarterly retention.
  Both streams reproduced exactly after a disk restart at G28.

**Replaying historical prediction studies.** Use commit
[`6c3b017`](https://github.com/sunghunkwag/rsi-metaforge-core/commit/6c3b0172b7cbc1d562160e0ee9864c005231a421)
in a separate checkout when reproducing the archived `skill_transfer` and
`update_rule` studies, including fixes 1 through 3. Their source hashes pin
the original log kernel. Subsequent code sets self-distances to zero before
estimating the bandwidth and solves the kernel system directly. This corrects
a sensitivity to rounding under unit changes. The archived results are
unchanged, and their replay checks reject a different predictor version.

The full account, misses first: [`rsi6/RESULTS.md`](rsi6/RESULTS.md).

## The hypothesis

> A system that modifies its own capability-acquisition mechanism, and adopts only
> independently validated modifications, becomes better at acquiring capabilities in kinds
> of environment it has never met, at matched compute; and the modified mechanism is also
> better at producing the next modification.

It fails if the modified mechanism is not better on unseen kinds of environment, or is better
only by what extra compute, retained solutions, better uninformed search or chance explain. The
protocol is [`rsi6/RESEARCH_PLAN.md`](rsi6/RESEARCH_PLAN.md); the directive it answers and every
later instruction are recorded in [`rsi6/OWNER_DIRECTIVE.md`](rsi6/OWNER_DIRECTIVE.md).

## What has been measured

| Line | What could be modified | Outcome |
| --- | --- | --- |
| Rounds 1, 2 and b1 (registered) | a version record of 38 fields | 6 nominees; none passed its gate |
| Process c (registered, amendment 3) | the 38-field record, by four techniques | one provisional adoption, then stopped; not frozen, external gate not run |
| Open design (registered, amendment 5) | the learner's representation and learning principle, as programs | 912 candidates, 0 accepted; the recursion was never exercised |
| Process d, generation 1 (registered, amendment 6) | one field, `model.batch` 4 to 2 | adopted narrowly: gate +0.0195, confirmation +0.0009 |
| Designs s, t, v (development) | an acquisition procedure; a learner of programs; a learner that searches | the first half in places; no second step in any |
| Proof form, designs w to u (development) | which relations between goal and candidate the search's model observes, and their weights | the reach compounds for three generations in development |
| **Amendment 7 (registered)** | design x's chain in predicate calculus, three generations | **both halves at both budgets**; holds under the paired second reading |
| Amendment 8 (registered) | the same chain, generations 4 to 6 | holds by the registered thresholds at both budgets; by paired tests at 100,000 units only |
| Process L, generation 1 (development) | the learner's code, written by a language model | adopted by the plan's rule; learned change -0.016 under the corrected reading |
| Process L, generation 2, arm A (development) | the learner's code, written from the brief the generation 1 author left | nominee +0.071 on the train kinds, +0.004 / +0.003 on the hidden gate kinds: not adopted |
| Proof-search studies, 2026-12-02 to 12-04 (development) | premise filters, inherited updates, specialist routing, proof banks, a memory and plasticity controller (its code used attention and was removed on 2026-12-22, `docs/removals/20261222_attention.md`) | no improvement beyond the variation of small panels |
| Four ideas, 2026-12-07 (development) | the learner's own version chosen by a self-model of its learning; views; a goal-free acquisition; libraries handed down chains | none passed; a self-corrected self-model beat the frozen one in its loop (+0.020) and carried nothing to unseen kinds |
| Self-expectation, 2026-12-08 (development) | where the learner starts and whether it keeps what it learned, by a model of itself made from verification runs | not passed: +0.004 and +0.002 on unseen kinds against the learner without the model (0.005 required); the gate alone +0.004 and +0.005 |
| Track A, attempt 1: lemma invention, 2026-12-11 (development) | the library, by lemmas invented from the chain's own proofs | not passed: 320 against 318 without them (p 0.84); 21 of 320 proofs cite a lemma |
| Track A, attempt 2: lemmas kept by their measured use, 2026-12-12 (development) | the library, by lemmas the search cited on other train theorems | not passed: 320 against 318 (p 0.79); 5 of 320 proofs cite a lemma; with the model fixed +1 |
| Track A, attempt 3: lemmas stated as the most general statement of their steps, 2026-12-12 (development) | the library, by generalized lemmas the search cited on other train theorems | not passed: 323 against 318 (p 0.44); 15 of 323 proofs cite a lemma; with the model fixed +7 / -2, every gain through a lemma |
| Track A, attempt 4: the next model tells invented lemmas from given statements, 2026-12-13 (development) | the model's primitives, by one that sees whether a candidate was invented | not passed: 328 against 318 (p 0.076, Holm 0.45); 7 of 18 gains through a lemma; the line is abandoned (original attempt and three fixes failed) |
| Track A, mechanism 2, attempt 1: countermodels the system invents for its own library, 2026-12-13 (development) | the search, by goals dropped when an interpretation of the library's constructors, found with no semantics given, refutes them | not passed: 320 against 318 (2 gained, none lost, p 0.5); same proofs with fewer units; the interpretations (one individual) cannot see quantifiers |
| Track B, L01 and L02: a TRM-style backbone, 2026-12-11 and 12-12 (development) | how one small core is applied: recursively with deep supervision, or once | passed and replicated: horizon 12 against 2 on six seeds and two panels, at half, the same and double the budget |
| Track B, L03: a learned exit (Ouro), 2026-12-12 (development) | when the backbone stops: by a gate trained with Ouro's objectives, or after a fixed number of steps | not passed: horizon 10 to 11 against 16 to 19 at matched compute on a panel to depth 36; the exit does not depend on the problem |
| Track B, L04: the exit's gate trained on problems that need a second step, 2026-12-13 (development) | how the exit's gate is trained: after the backbone, on problems of varied depth and size, labelled by the next step | not passed: seed 8 passes (horizon 34 against 26), seeds 6 and 7 fail (36 against 36, 31 against 36 at four steps); the exit now depends on depth (Spearman 0.79 to 0.91) |
| Track B, L05: the exit's Stage II label sharpened, 2026-12-13 (development) | how sharply the gate's label marks a step the next one does not improve (k = 300 instead of 50) | not passed: mean below 3 on every seed; seed 8 passes (27 against 26), seeds 6 and 7 fail (29 against 32; 30 against 29 but fewer right) at three steps |
| Track R, phase 0, 2026-12-13 (machinery) | the builder B (curriculum, spending, data selection and weighting, observers, objective) and the improver I, as content-hashed versions | B0 reproduces the chain's generation 7 and its test exactly; gates R1 to R3 registered before any candidate; no candidate yet |
| **RSI-7, registered test, 2026-12-19** | a search rule of 171 numbers, by itself as the improver (controls: a frozen rule, separable CMA-ES) | **not passed by its rule**: designed start, first half holds (+0.188 against its start and +0.118 against separable CMA-ES on unseen kinds, 6 of 6 loops), second half does not (-0.0082); blank start, both halves in 5 loops of 6, one blank rule stuck (exact p 0.0625) |
| RSI-7, S2 (a second protocol for the blank start), 2026-12-19 | the same, from blank rules of six new seeds; a meta-step may hand on one of its four best candidates | both halves hold (+1.043 and +0.149; 6 of 6 loops; Holm over four tests with the first protocol's) |
| RSI-7, S1, 2026-12-19 | the rule's frame, extended by a proposal from outside the loop (one more direction to sample along) | not passed: -3.522 against -3.347 on the train families, -0.006 on the sealed panel (p 0.33) |
| **RSI-9, registered test, 2026-12-22** (repeated with the core repaired; the first run is void) | the programs a learner of byte streams is made of, written and judged by the learner itself (controls: an author that never changes, hand-written variation, random programs) | **passed by its rule** on 22 never-met kinds of real data, 16 of 16 lives each: +9.4% against birth, the last author against the first +5.3% awake and +0.9% asleep, +4.0% against a life whose author never changes, a lead that widens by 0.17% a doubling of age. Not: level with hand-written variation (-0.3%); about +0.5% a doubling of age, no take-off |
| **RSI-11, registered test, 2026-12-23** (the first run is void) | the tongue and the way of asking of a system that finds laws of nature, both changed by itself (controls: the system as it was born, all the work learnt from once, one of the two alone, a way written by hand, a ready-made rule, Operon) | **passed by its rule** for the leap and for the recursion, 10 of 10 lives each: 78% of 848 sealed rate laws against 20% at birth, 81% of 72 laws of a field never met against 53%, +11.7 points against learning once. Not: take-off (+54 points in five days, +4 in the next five); in physics nothing over learning once (-1.1); level with a way written by hand (-1.3), behind a ready-made rule (-10.7) |
| **RSI-12, registered test, 2026-12-23** | the improver: a mind that explores, 20 settings by which it explores and learns, and its notes about them, changed by itself (controls: the improver before it, the same with all that the change had cost on top, one long generation with the whole budget; nulls: other seeds, a change by lot) | **passed by its rule**, at the least number it asks for: three rounds of R2 and R1 in a row, which is gate R3, in 2 of 8 chains, one of them with a corrected p of 0.044 at one comparison. Of the 24 rounds 15 hold (5, 7 and 3 of 8). Not: take-off (r 0.54, 0.37, 0.14, 0.04); in physics nothing after the second level |
| **RSI-13, second registered test, 2026-12-24** (the first one's gate R1 is void by the plan's safeguard; a run before it failed in the code) | the improver, as in RSI-12, in a system that keeps what it finds out as forms and knows it again (controls: the improver before it, the same with all that the change had cost on top, one long generation with the whole budget; the same system without a memory, first test; nulls: other seeds, a change by lot) | **passed by its rule**: gate R3 in 4 of 8 chains (two were asked for), 20 of 32 rounds; largest corrected p in them 3e-6. First test: 5 of 8 pass the comparisons, not claimed; the memory is worth 3.1 points, 8 of 8 pairs. Not: that the size of the world holds it back (2 of 4 seeds); take-off (r 0.47, 0.12, 0.09, 0.02); physics |
| **RSI-8, registered test, 2026-12-21** | the improver (a search rule of 171 numbers, scored on small jobs of improving solver rules), by itself as the searcher (controls: the frozen starting improver, separable CMA-ES; a ternary arm) | **not passed by its rule**: A1 holds (+0.116 against the starting improver on sealed families, 6 of 6 loops; +0.124 against separable CMA-ES), B1 does not (+0.016 as the maker of the next improver, 6 of 6 loops, exact p 0.069 over 18 cells); every arm ends at +0.116 to +0.124; no gain at RSI-7's full size (+0.0002) |

## How the claims are checked

* **Registered before run.** Every registered test is recorded in the append-only, hash-chained
  ledger [`rsi6/ledger/main.jsonl`](rsi6/ledger/main.jsonl) before its data are opened; CI checks
  the chain on every push.
* **Two Metamath checkers.** The kernel's checker (`rsi6/kernel/metamath.py`) and an independently
  written one (`rsi6/experiments/independent_check.py`) must both accept every proof a count rests
  on; CI runs the second on all committed proofs of the registered tests.
* **Paired decision rules.** From 2026-12-07, readings use paired exact tests with Holm's
  correction, a +-10% CPU band for matched controls, and replication on a disjoint panel
  (`rsi6/RESEARCH_PLAN.md`, section 14; `rsi6/experiments/paired.py`).
* **Role locks.** A learner run on a category is refused unless the ledger unlocks its role; the
  ledger has never unlocked `target` or `reserve`.

## The learner and its interface

The learner (`rsi6/learner/`) sees no environment by name. The kernel (`rsi6/kernel/problem.py`)
presents every instance in one of two generic forms: an *assignment* problem (variables take
options; the published objective and constraints appear as term groups with exact incremental
totals) or a *prediction* problem (observed entities with targets, query entities to predict).
Entity order and labels are permuted on every run. Compute is enforced in counted work units and
measured in CPU-seconds. The experiment's code calls no language model; in process L a language
model proposes learner code, which is audited and then run by the kernel like any other learner.

A third form, *proof*, presents a theorem of `set.mm` with its hypotheses and a library of
earlier statements, never their proofs; an answer counts only if the checking rule accepts it.

Three numbers are measured on fresh instances, never on training ones: *untrained* (the learner's
uninformed behaviour), *acquired* (after acquisition) and *gain* (the difference).

## Environments

Adapters exist for 19 published benchmark families. Data are not committed: `rsi6/fetch.py`
downloads each file from its publisher and pins it by SHA-256 in
[`rsi6/environments/manifests/`](rsi6/environments/manifests/).

| Role | Categories | Source |
| --- | --- | --- |
| source | bin packing, job shop, forecasting | OR-Library, JSPLIB, M4 |
| adoption sets 1 to 3 (used once as gates, then joined the pool) | quadratic assignment, p-median; multidimensional knapsack, regression; set covering, graph partitioning | QAPLIB, OR-Library, SRSD-Feynman, DIMACS |
| adoption set 5 (the gate of process d, then joined the pool) | weighted tardiness, quadratic 0-1, project scheduling, maximum clique | OR-Library, Biq Mac, PSPLIB, DIMACS |
| targets (sealed; no learner has run on them) | satisfiability, vehicle routing, facility location, generalised assignment | SATLIB, CVRPLIB, OR-Library |
| reserves (external gate of process c; no learner has run on them) | travelling salesman, graph colouring | TSPLIB, DIMACS |
| the proof form (no role drawn) | `set.mm`: propositional calculus, predicate calculus with equality, and set theory up to "Subclasses and subsets"; the rest of the database is unread by any search | Metamath `set.mm` (CC0), pinned by commit and SHA-256 |

## Reproduce

Python 3.13 and NumPy 2.5.3; PyTorch (CPU) only for `latent/`; scikit-learn 1.9.1 and a C compiler for `rsi7/` and `rsi8/`;
a C compiler for `rsi9/`, `rsi11/`, `rsi12/` and `rsi13/` (pyoperon 0.6.2 only for the outside tool of `rsi11/` and `rsi12/`).

```bash
pip install numpy==2.5.3
export PYTHONPATH=$PWD OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1

python -m rsi6.tests.test_kernel                 # kernel, adapters and the learner's contract (fetches the data)
python -m rsi6.tests.test_proof                  # the proof form: reader, checker, search (fetches set.mm by hash)
python -m rsi6.tests.test_independent_check      # the second checker: all of set.mm, altered proofs, every committed proof
python -m rsi6.tests.test_paired                 # the paired tests of the decision rules
python -m rsi6.tests.test_llm_harness            # process L: a proposed learner in the kernel, the audit, the gate's reading
python -m rsi6.tests.test_invention              # Track A: lemma invention on a toy domain; the proof form's adapter and both checkers
python -m rsi6.tests.test_invention_select       # Track A, attempt 2: candidates kept by their measured use; both checkers
python -m rsi6.tests.test_invention_general      # Track A, attempt 3: the most general statement of a fragment's steps; both checkers
python -m rsi6.tests.test_invention_aware        # Track A, attempt 4: the primitive inv in design x's grammar; the search with and without it
python -m rsi6.tests.test_countermodels          # Track A, mechanism 2: interpretations invented for a library; the filtered search
python -m rsi6.tests.test_improver               # Track R: the surface, the sandbox, B0 against design x's builder, the self-application link, R1's procedure, R2's machinery
python -m rsi6.improver.panels                   # Track R: the read region's inventory and the sealed panels, checked against their pins
python -m rsi6.improver.run reproduce --builder 14800b2871168d6cd3f3caa9b1dfedbb0f515addb358a05131f7dd47f98eae53 --out run_out/reproduce

python -m unittest rsi7.tests.test_core           # RSI-7: the rules in C, the loop and its gate, the statistics, the held-out kinds
python -m unittest rsi8.tests.test_core           # RSI-8: episodes, the ternary frame, the level-2 loop and its gate, the reading
python -m unittest rsi9.tests.test_core           # RSI-9: the learner in C, the council against NumPy, lives, exams, the reading
python rsi9/experiments/recheck.py rsi9/results/repaired $(seq -s, 17 32)    # every registered reading of RSI-9, from its raw records
python -m unittest rsi11.tests.test_core          # RSI-11: the search in C, the tongue, inquiries, the laws, lives
python -m rsi11.read rsi11/results/registered     # every registered reading of RSI-11, from its raw records; how to repeat the runs: rsi11/README.md
python -m unittest rsi12.tests.test_core          # RSI-12: the core in C, learning, the improver, the gates, the world
RSI12_REGISTERED=1 python -m rsi12.read rsi12/results/registered       # every registered reading of RSI-12, from its raw records
RSI12_REGISTERED=1 python -m rsi12.recheck rsi12/results/registered    # the same once more by other code, minds examined again, answers as text (5 minutes)
python -m unittest rsi13.tests.test_core          # RSI-13: the core in C, the memory, learning, the improver, the gates, the world
RSI13_REGISTERED=1 python -m rsi13.read rsi13/results/registered       # every reading of RSI-13's first registered test, from its raw records; registered-2: of the second
RSI13_REGISTERED=1 python -m rsi13.recheck rsi13/results/registered    # its decisions and its nulls once more by other code
python -m rsi6.experiments.independent_check     # every committed proof of the registered tests, checked again
python -m rsi6.experiments.reread_proof_paired   # the paired second reading of amendments 7 and 8
python -m rsi6.experiments.report                # every number of the registered rounds, from the ledger

python -m unittest latent.tests.test_latent latent.tests.test_exit latent.tests.test_exit_deep latent.tests.test_exit_sharp   # Track B (needs PyTorch, CPU); a run: latent/runs/*/reproduce.sh
```

Every test the CI runs is listed in [`.github/workflows/rsi6-tests.yml`](.github/workflows/rsi6-tests.yml);
long runs go to GitHub-hosted runners through [`rsi6-runs.yml`](.github/workflows/rsi6-runs.yml)
with the plans in `rsi6/runs/`.

## Layout

```
AGENTS.md              rules for every agent working here (language, identity, records, direction)
rsi6/
  OWNER_DIRECTIVE.md   the research directive and every later instruction
  RESEARCH_PLAN.md     the protocol; section 14: decision rules from 2026-12-07
  RESULTS.md           what was measured, misses first
  kernel/              problem forms, environment contract, measured runs, ledger, role locks, the Metamath checker
  learner/             every design of the learner; the proof search and its models; proposed/ (process L)
  improver/            Track R: versions of the builder B and the improver I (versions/), the panels, the sandbox,
                       the harness, the gates' procedures, the archive, the runner
  meta/                spaces of versions and the rounds of self-modification
  experiments/         drivers and readers of every process and test; paired.py; independent_check.py
  open/                the open design's discovery of mechanisms; the relay
  environments/        adapters and data manifests of the benchmark families
  registry/            registrations, amendments, roles (written before the runs they govern)
  runs/                plans for long runs on GitHub-hosted runners
  ledger/main.jsonl    append-only, hash-chained record of every registered run and decision
  results/             readings and development records
  audit/               records of independent reviews and audits
  tests/
rsi7/                  RSI-7: a search rule that searches for its own successor (README.md; PLAN.md, PLAN_S1.md,
                       PLAN_S2.md; core/srs.c; results/)
rsi8/                  RSI-8: the improver is what gets improved, on RSI-7's engine (README.md; PLAN.md, PLAN_CPU.md;
                       results/)
rsi9/                  RSI-9: a learner of byte streams that writes its own next parts (README.md; PLAN.md, PLAN_2.md; core/ulm.c;
                       data/: 50 kinds of real data; results/)
rsi11/                 RSI-11: a system that finds laws of nature and improves how it says them and how it asks (README.md; PLAN.md; core/seek.c;
                       data/: 2,155 published laws; results/)
rsi12/                 RSI-12: a system that improves what it improves itself with (README.md; PLAN.md; core/inquire.c; data/: 14,872 quantities of
                       published cell models; results/)
rsi13/                 RSI-13: a system that keeps what it finds out (README.md; PLAN.md, PLAN_2.md; core/inquire.c, wholes.c, recall.c; results/)
studies/               development studies outside the rsi6 package (recursive_optimizer/)
latent/                Track B: latent-space reasoning around one small recursive network without attention
                       (PyTorch, CPU; ARCHITECTURE.md)
docs/                  governance records: work orders, a draft amendment, the outer-loop ledger; removals/: what was
                       taken out of the repository, why, and how to get it back
OUTER_LOOP_CONSTITUTION.md
```

## What is not claimed

* Amendment 7 shows both halves of the hypothesis for three generations of one mechanism in one
  form. It is not recursive self-improvement without bound, not domain-independent, and not a
  result on the sealed targets of the original registration. The mechanism's primitives, its
  grammar of observers and its way to spend are its designer's; what the system changes is which
  observers its model has and their weights, from its own record.
* Thresholds chosen before a run are operating points, not facts; from 2026-12-07 readings also
  carry paired tests.
* Development readings are one run of each arm on one pool.
* RSI-7's registered test did not pass by its rule. The pass of S2 is a second protocol's, in the
  regime where the starting improver is a random rule; from a competent rule the recursion added
  nothing, and every loop levels off within eight generations. Its kinds of problem are those
  that can be scored as a function of a vector of numbers, at small sizes and short budgets.
* RSI-8's registered test did not pass by its rule. What holds is the first half at the level of
  the mechanism: an improver selected on improving gets better at it, on small jobs, to a level
  that every arm reaches. The improved improver is not shown to be a better maker of improvers,
  the recursion added nothing its tests can see, and the gain does not carry to a job twelve
  times as large.
* RSI-9's registered test passed by its rule at one scale: excerpts of 16 KB, learners of 31 small programs, the task of predicting
  the next bit; its first run was void through a defect of the core and the pass is the second protocol's. One level was tested (day
  128 against birth), so it is not gate R3 and is not called recursive self-improvement. A person's rule of variation does as well,
  the two largest steps (the council, the larger learner) were the working session's and not the system's, and growth slows in days:
  there is no take-off.
* RSI-11's registered test passed by its rule for the leap and for the recursion. The laws were known to people and their values are exact; the kinds of experiments, the
  search and the symbols are the working session's. By the rule above only gate R3 may be called recursive self-improvement, and it was not tested: B1 says
  that it pays to learn with what was learnt. Growth comes to rest within ten days, so there is no take-off.
* RSI-12's registered test passed gate R3 by its rule in two chains of eight, one of them by a hair. That is recursive self-improvement as this repository defines it: three improvers in a row, each made by the one before out of itself and
  each a better one. It is not reliable, it lasts three rounds (at sizes that were chosen so that three rounds fit), and it comes to rest, because what the system changes about itself is a mind and 20 numbers in a frame that the
  working session made. There is no take-off.
* RSI-13's second registered test passed gate R3 by its rule in four chains of eight; its first had claimed nothing, because a safeguard of the plan had failed. That is recursive self-improvement as this repository defines it, in about half of the lives of this system and for three or four rounds, at sizes that were chosen so that such rounds fit. The memory is the system's own
  in what it holds, and the working session's in how it works. It is worth 3 points on models that are no close relatives of those it learnt from. Growth comes to rest again, and there is no take-off.
* Nothing here is evidence about artificial general intelligence.

## Governance

The repository is run under [`OUTER_LOOP_CONSTITUTION.md`](OUTER_LOOP_CONSTITUTION.md) and the
rules in [`AGENTS.md`](AGENTS.md): work on branches and pull requests (the scheduled research runs
commit directly to `main`, by the Owner's choice of 2026-12-11), everything in English, commits
under the project's noreply identity, plans committed with their code and outputs, predictions
registered before final runs, and misses scored, not reinterpreted.

## Earlier work

Until 2026-11-22 this repository also held the earlier program-synthesis line: a single-file
stack-VM runtime on 33 integer-list tasks (`rsi_levels_metaforge_unified.py`, Phases 0 to P) and
the packages RSI-2, RSI-3 and RSI-5 on DreamCoder's list tasks. They were removed from the tree by
the Owner's instruction of that date (`rsi6/OWNER_DIRECTIVE.md`, instruction 15). Nothing was
rewritten; the earlier tree stays in the history:

* commit [`c4f0a86`](https://github.com/sunghunkwag/rsi-metaforge-core/tree/c4f0a8627a1c9f37dd3aa6291b0eee0c78648210)
  (`main` until 2026-12-07): the unified runtime, `EVIDENCE.md`, the Phase 0 to P records under `docs/`,
  RSI-2 and the first two studies of RSI-3;
* commit [`572100d`](https://github.com/sunghunkwag/rsi-metaforge-core/tree/572100d05234b5d48f4ce01b34c28a87bc8ad0d0):
  the same, with the later studies of RSI-3, RSI-5 and the exploratory loops;
* branch `archive/branch-heads-20261207`: every branch that existed on 2026-12-07, with its head,
  in `heads.json`; any of them can be restored with `git push origin <head>:refs/heads/<name>`.

What that line found that still bears on this one: its task generator never manufactured a task
shaped like a capability it lacked, so an open closure re-saturated (Phase P); RSI-2 was null; and
its headline counts were measured on the same hold-out inputs its adoption gate used, which is why
this line separates the data that decide from the data that report.

## Support

See [FUNDING.md](FUNDING.md).

---

<sub>Intelligence Research Project. A research artifact: results, terminology and
implementation are experimental and subject to revision.</sub>
