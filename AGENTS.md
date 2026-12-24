# Rules for every agent working in this repository

These rules hold for every agent and every session, whichever tool runs it. The Owner's
instructions are recorded in `rsi6/OWNER_DIRECTIVE.md`; where these rules and a later instruction
there differ, the later instruction holds.

## 1. Language

Everything committed is in English: code, comments, documentation, commit messages, pull request
titles and bodies, and plans and readings of experiments.

## 2. Identity

Commit as `Intelligence Research Project` with the GitHub noreply address:

```sh
git config user.name "Intelligence Research Project"
git config user.email "sunghunkwag@users.noreply.github.com"
```

No personal email address and no personal name in any commit, file or published page. The `CI`
workflow refuses commits dated from 2026-12-07 on whose author or committer email is not a GitHub
noreply address.

## 3. No attribution lines

No `Co-Authored-By` trailers for AI tools and no "Generated with ..." lines in commits or pull
requests.

## 4. Branches, pull requests and the README

Work on a branch and open a pull request; `main` changes only by merging a reviewed pull request.
When work is merged into `main`, the root `README.md` is updated in the same pull request so that
it describes the repository as it then is.

Exception, by the Owner's choice of 2026-12-11 (`rsi6/OWNER_DIRECTIVE.md`, instruction 34): the
scheduled research runs commit directly to `main`. They fetch the latest `main` before every push
and integrate it without force-pushing; they never rewrite history, delete branches, or delete or
rewrite earlier experiment folders or results; and the root `README.md` is updated in the same
commit as the work it describes.

## 5. Records

A plan, the reading of its run, and the code and outputs the reading rests on are committed
together. A plan or note may not cite an outcome whose code and outputs are not in the repository:
such an outcome is void until they are committed (see `rsi6/results/two_domain/README.md`).

## 6. Decision rules and verification

Registrations from 2026-12-07 on follow `rsi6/RESEARCH_PLAN.md`, section 14: paired exact tests
(`rsi6/experiments/paired.py`), Holm's correction across the comparisons that decide one claim,
CPU measured for every arm and a CPU-matched control where per-unit costs differ, and replication
on a disjoint panel before a development reading is called a result. Every proof a registered
count rests on must be accepted by both Metamath checkers (`rsi6/kernel/metamath.py` and
`rsi6/experiments/independent_check.py`).

## 7. Direction of the work

* The goal is a domain-independent mechanism that improves its own capability-acquisition
  mechanism (`rsi6/OWNER_DIRECTIVE.md`). Integer and list tasks are out of scope.
* **RSI-7 (`rsi7/`), opened by instruction 37 (2026-12-19).** A search rule that searches for its
  own successor, through one interface for every problem (a black box over a vector of numbers).
  Its registered test (`rsi7/PLAN.md`), a second protocol for the blank start (`rsi7/PLAN_S2.md`)
  and one structural proposal (`rsi7/PLAN_S1.md`) are read in `rsi7/README.md`: the registered
  test did not pass by its rule, S2 passed, S1 did not. The sealed panel has been read three times
  (by those three protocols); a further reading of it is a further protocol of the same family
  (`rsi6/RESEARCH_PLAN.md`, section 14, rule 2). It was merged into `main` on 2026-12-19 by
  instruction 38, as a record and not as a success; instructions 16 and 36 stand for everything
  else. Its rules: a plan is committed before its runs and the runs are made from a
  checkout of that commit; the sealed analytic families (20 and up in `rsi7/engine.py`) and the
  sealed categories of `rsi7/kinds.py` are read by registered tests only, never in development; a
  change of the rule's frame that the system did not make itself (a new input, a new mechanism in
  `rsi7/core/srs.c`) is recorded with who proposed it, as Track R records a designer intervention;
  and a change to `rsi7/core/srs.c` must leave the behaviour of the frames already used in a
  registered reading bit-identical on the machine that made the reading.
* **RSI-8 (`rsi8/`), opened by instructions 39 and 40 (2026-12-21 UTC).** The object that is
  improved is the improver: a rule of RSI-7's frame, scored on small jobs of improving solver
  rules, that searches for its own successor on that criterion; a second arm gives the rule
  ternary connections. It runs on RSI-7's engine and core and adds no mechanism to
  `rsi7/core/srs.c`. Its registered test is `rsi8/PLAN.md` (two swap tests, A1 and B1, decide the
  claim); it is the fourth protocol of RSI-7's family and its reading counts the earlier ones.
  RSI-7's rules hold for it: the plan is committed before the runs, the runs are made from a
  checkout of that commit, and the sealed families and categories are read by registered tests
  only. Read on 2026-12-21 (`rsi8/README.md`): by the plan's rule the claim does not hold; A1
  holds and B1 does not. The sealed analytic families have now been read four times; a further
  reading is a fifth protocol of the family. A CPU figure that a reading uses is measured with
  the arms interleaved (rule 3); RSI-8's first reading did not do so for its level-1 comparisons
  and carries a supplement for that (`rsi8/PLAN_CPU.md`). It is on a branch and a draft pull
  request; instructions 16 and 36 hold for it (no merge without the Owner's word).
* **RSI-9 (`rsi9/`), opened by instructions 41 to 43 (2026-12-22).** A general learner of byte streams that is made
  of short programs, which are strings of bytes too: it reads the record of what helped it, writes its own next
  lines and judges them, all by the one thing it does, prediction. Its registered test is `rsi9/PLAN.md` (A1, B1
  and B2 decide the claim, C1 whether the recursion pays); it is the fifth protocol that tests the hypothesis since
  RSI-7 and its family counts the earlier ones. RSI-7's rules hold for it: the plan is committed before the runs and
  the runs are made from that commit; the 22 sealed kinds of `rsi9/data/streams.npz` are read by registered tests
  only, never in development, by no learner, compressor or person; and a change of the frame that the system did not
  make itself (an instruction of the language, a step of a waking or a sleep, an amount in `Wake`, `Sleep` or `Life`) is
  recorded with who proposed it. A life follows from its arguments bit for bit, on different machines as well: a
  change to `rsi9/core/ulm.c`, `engine.py`, `life.py` or `world.py` that alters a life of the registered test goes into a new
  package or behind an option that is off (`RSI9_CORE=registered` compiles the core of the first run, with its defect). Its
  first registered run is void: a defect of the core, found after its reading, damaged every author of more than 24 slots. The
  second protocol, `rsi9/PLAN_2.md`, repeated the test with the repair and new lives and was read on 2026-12-22
  (`rsi9/README.md`): by the plan's rule the claim holds (A1, B1, B2), C1 and D3 hold, the learner's own writing is level with
  hand-written variation (C2, E1 do not hold), and there is no take-off. The sealed kinds have been read twice; a further
  reading of them is a further protocol of the family. It is on a branch and a draft pull request; instructions 16 and 36
  hold for it.
* **RSI-11 (`rsi11/`), opened by instructions 46 and 47 (2026-12-22).** A system that finds published laws of nature from tables of numbers, by asking, and improves the
  tongue in which it says them and its way of making experiments. Its registered test is `rsi11/PLAN.md` (A1, A2 and B1 decide; the leap, whether the recursion pays, and take-off
  are three separate claims) and its reading is in `rsi11/README.md`. The rules of RSI-7 to RSI-9 hold for it: the plan is committed before the runs and the runs are made from that commit; the
  sealed half of `rsi11/data/laws.json` is read by registered tests only (`laws.pool` refuses it unless `RSI11_REGISTERED=1`). It was read on 2026-12-23 by the
  registered run, by a void run before it and by one more exam of the newborn mind; a further reading is a further protocol of the family. By the plan's rule the leap (A1, A2) and the recursion (B1) hold;
  take-off, B4, C1 and C2 do not. What the session made and what the system made is kept apart in the plan. The step `open` in `rsi11/inquiry.py` is the session's own rule for putting a law together from its parts; it is for the arm
  `ready` alone and is never given to the system. Integer and list work stays out of scope here as everywhere. It is on a branch and a draft pull request; instructions 16 and
  36 hold for it.
* **RSI-12 (`rsi12/`), opened by instruction 48 (2026-12-23).** A system that finds out whole quantities of published cell models (2 to 300 variables) by asking, with rules for taking a question apart that it finds itself, and an improver that is the same system
  turned on itself and changes 20 settings of its own by its notes. Its registered test, `rsi12/PLAN.md`, takes the gates of instruction 35 as they stand: rounds 1 to 3 (R2 of the new improver against the one that made it, also with all that the change had cost on top; R1 of the best mind that it makes, on two sealed
  panels) along eight chains, with nulls. It was read on 2026-12-23 (`rsi12/README.md`): R3 holds in two chains of eight, which by the plan's rule is the claim, one of the two by a hair; there is no take-off. The rules of RSI-7 to RSI-11 hold for it: the plan is committed before the runs and the runs are made
  from that commit. The sealed quantities (`rsi12/data/uncurated.json.xz`) are read by registered tests only (`world.sealed` refuses them unless `RSI12_REGISTERED=1`) and by no person; they have been read once, and a further reading is a further protocol of the family. A chain follows from its seed and plan unit
  for unit, on different machines as well: a change to `core/`, `engine.py`, `learn.py`, `chain.py` or `improver.py` that alters a chain of the registered test goes into a new package or behind an option that is off. What the session made and what the system made is kept apart in the plan. It is on a branch and
  a draft pull request; instructions 16 and 36 hold for it.
* **RSI-13 (`rsi13/`), opened by instruction 49 (2026-12-23).** RSI-12's system with one place of its frame open: what it finds out is kept as a form and known again. Two registered tests: `rsi13/PLAN.md` (eight chains that remember, eight that do not, four of each in a small world; gates of instruction 35)
  and `rsi13/PLAN_2.md` (eight new chains, the gates alone). They were read on 2026-12-24 (`rsi13/README.md`). First test: the system with a memory beats the one without in all eight pairs; the hypothesis about the small world does not hold; gate R1 is void
  by the plan's safeguard, so R3 is not claimed from it, though five of eight chains pass all comparisons. Second test: R3 holds in four chains of eight, no gate is void, and by the plan's rule that is the claim. There is no take-off. By `PLAN_2.md` there is no third test of this system.
  A gate that passes one of its nulls in more than a tenth of the cases is void, whatever the comparisons say, and `read.py` applies that; a null is counted at the levels at which its gate decides, and the plan names them. The rules of RSI-7 to RSI-12 hold for it: plans are committed before their runs, and the runs are made
  from that commit. The sealed quantities are RSI-12's (`world.sealed` refuses them unless `RSI13_REGISTERED=1`); they have been read three times by now, by programs and by no person, and a further reading is a further protocol of the family, which has 393 deciding tests. A change to `core/`, `engine.py`, `memory.py`,
  `learn.py`, `chain.py` or `improver.py` that alters a chain of a registered test goes into a new package or behind an option that is off. What the session made and what the system made is kept apart in the plan. It is on a branch and a draft pull request; instructions 16 and 36 hold for it.
* **The scheduled runs of Track R were stopped by the Owner on 2026-12-17** (recorded under
  instruction 37). Track R's records, gates and rules below stay as they are; nothing runs it now.
* The proof form (`set.mm`) was closed as a line of work on 2026-12-01 (instructions 28 and 29)
  and is reopened by instruction 34 (2026-12-11); its registered records stay.
* **The active line, by instruction 35 (2026-12-14 KST): Track R, the recursive improver**
  (`rsi6/improver/`, records in `rsi6/results/track_r/`). It takes the whole of every scheduled run.
  The base system is design x's proof search and its builder B (the procedure that turns the
  system's own kernel-accepted proofs and failures into the next generation's model, search and
  curriculum); the improver I proposes changes to B and to I itself, screens them on development
  panels, keeps an archive and chooses parents. B and I are versioned by content hash under
  `rsi6/improver/`; everything else (the kernel, both checkers, `set.mm` and its pins, every panel,
  scoring, the gates, the ledger and CI) is read-only to them, and no version of B or I may read a
  panel's files, use the network, or write outside its run directory. Claims are made only by the
  gates R1 to R3 registered in `rsi6/registry/track_r.json` (recorded in the ledger before the
  first candidate), on sealed panels at full scale; only R3 may be called recursive
  self-improvement.
* **No merge until success (instruction 36, 2026-12-15).** Draft pull requests #81 and #82, a second Track R line, are
  not merged unless that line succeeds by the gates of instruction 35. The scheduled runs continue Track R on `main`
  alone and do not write to those pull requests. `main`'s line keeps its new Track R records in files of its own (an
  archive that begins with the 19 records both lines share, `rsi6/results/track_r/archive_main.jsonl`, and a ledger
  chain anchored at shared ledger record 9923, `rsi6/ledger/track_r_main.jsonl`; both begun by run 5) and never appends
  to `rsi6/results/track_r/archive.jsonl` or `rsi6/ledger/main.jsonl`, so that the other line stays mergeable. Its
  plans are named `track-r-main-...`.
* **Discipline (instruction 35, change D; it replaces instruction 34's change C).** The working
  session builds the machinery and does not hand-design improvements of B or I. A change to B or I
  that is not a bug fix is a designer intervention, recorded in the ledger with its reason; a level
  of R1 to R3 reached after an intervention counts only from that point. A bug fix is recorded as
  such, with a failing test first, and every reading it affected is redone. After six consecutive
  meta-generations in which no candidate beats its parent at screening, generation stops, the cause
  is diagnosed from the committed raw records, and one registered designer intervention is aimed at
  it. Every candidate records its origin (internal or language model), parent and diff, and every
  claim is reported over all candidates and over internal edits only.
* **On hold by instruction 35, records kept:** Tracks A and B below. Their code is not run by the
  scheduled runs except as optional components inside the builder's modification space.
* **Process L is superseded** (instruction 35, change C): language-model proposals continue only as
  one proposer inside the improver, as sub-agents of the working session.
* Tracks A and B as instruction 34 set them (on hold):
  * **Track A, the proof form** (`rsi6/`), opened by instruction 34 as lemma invention: after each
    generation the system invents lemmas from its own kernel-accepted proofs, both Metamath checkers
    accept each one, and the next generation's model learns to use them; the invention step is
    written against an interface that does not mention Metamath, so that it can later run in a
    second form. That first mechanism was abandoned on 2026-12-13 after its original attempt and
    three fixes failed their gates (`rsi6/results/lemma_invention_4_20261213/README.md`). Its second
    mechanism, started the same day as change C requires, is **countermodels the system invents for
    its own library**: interpretations of every constructor, found with no semantics given, in which
    every statement of the library is valid, used by the chain's search to drop goals they refute
    (`rsi6/learner/countermodels.py`, which names no domain; `rsi6/results/countermodels_20261213/`).
  * **Track B, latent-space reasoning around one backbone** (`latent/`, outside the package): a
    TRM-style tiny recursive network; each run adds exactly one technique and compares it with the
    backbone at equal compute.
* Instruction 34's rule that a line is abandoned only after its original attempt and three fixes
  have all failed their gates governed Tracks A and B; it is replaced for Track R by the discipline
  above (instruction 35, change D).
* Process L's records (`rsi6/results/process_l_20261201/`) stay.
* The sealed targets (`facility`, `genassign`, `routing`, `satisfiability`) and the reserves
  (`tour`, `colouring`) stay sealed until the conditions in
  `rsi6/results/sealed_readiness_20261207/README.md` hold (the Owner's decision of 2026-12-07).

## 8. Tests and CI

The `rsi6` package imports no model or network library (`torch`, `transformers`, `anthropic`,
`openai`, `requests`, `urllib`, `socket`, `http.client`; `rsi6/tests/test_kernel.py`). A study
that needs one lives under `studies/` or `latent/`, outside the package.

`rsi7/` is a package of its own: it compiles `rsi7/core/srs.c` with the system's C compiler on
first use and reads the data sets that ship inside scikit-learn; it imports no model or network
library either. `rsi8/` is built on `rsi7/` and imports nothing else beside NumPy. `rsi9/` compiles
`rsi9/core/ulm.c` in the same way and imports nothing beside NumPy and `rsi7/stats.py`; only
`rsi9/data/build.py` uses the network, `experiments/exams.py others` needs two packaged compressors
(brotli, pyppmd) and `experiments/report.py` needs matplotlib. Long runs of RSI-9 are made on GitHub's
runners by `.github/workflows/rsi9-runs.yml` (push a branch `rsi9/run-<name>` that holds
`rsi9/runs/<name>.json`). `rsi11/` compiles `rsi11/core/seek.c` in the same way and imports nothing beside NumPy and `rsi7/stats.py`;
only `rsi11/outside.py` needs an outside tool (pyoperon) and only `rsi11/passive.py` fetches data (those of `rsi6/environments/regression.py`). Its
long runs are made by `.github/workflows/rsi11-runs.yml` in the same manner. `rsi12/` compiles `rsi12/core/inquire.c` in the same way and imports nothing beside NumPy, `rsi7/stats.py` and `rsi11/`; only `rsi12/data/gather.py` uses the network and only
`rsi12/beside.py` needs an outside tool (pyoperon). Its long runs are made by `.github/workflows/rsi12-runs.yml` in the same manner. `rsi13/` compiles `rsi13/core/inquire.c` (which includes `wholes.c`, `recall.c` and RSI-12's
`seek.c`) in the same way and imports nothing beside NumPy, `rsi11/` and `rsi12/`; nothing in it uses the network. Its long runs are made by `.github/workflows/rsi13-runs.yml` in the same manner.

Every test module that is added is registered in `.github/workflows/rsi6-tests.yml` (RSI-7's
tests are the job `rsi7` there, RSI-8's the job `rsi8`, RSI-9's the job `rsi9`, RSI-11's the job `rsi11`, RSI-12's the job `rsi12`, RSI-13's the job `rsi13`). A
`unittest` module without a `__main__` block is run with `python -m unittest <module>`; running it
with `python -m <module>` would run nothing and still succeed.

## 9. No attention, no transformers

By the Owner's instruction of 2026-12-22 no code in this repository computes attention, builds a transformer or a
part of one, or loads one, and no such library is a dependency. This holds for every line of work, for controls and
baselines too, and for options that are switched off. What was removed on that day and how to recover it is in
`docs/removals/20261222_attention.md`; `rsi6/tests/test_no_attention.py` checks the rule on every push. Records may name
such work of others and what was tried here before.
