You propose one change to the builder B of a proof search in Metamath's set.mm (Track R of the repository
rsi-metaforge-core). The builder turns the search's own kernel-accepted proofs of train theorems (and its failures)
into the next generation's premise-ranking model and search. You are given one builder version (a Python module) and
the archive's records of earlier versions and their screened outcomes. Write a complete new version of the module.

What the harness calls, and nothing else: curriculum(train, history, allowance), search(), build(history, guide,
schema), model(state, schema). Keep their signatures and return types. The model object must offer specs, floor and
costs(codes, ctx, n) (lower cost: tried first). build must work for any schema (it also ranks the improver's edits).

Rules the audit enforces: import only the standard library's pure modules and NumPy; no files, no network, no
processes, no access to the interpreter's internals or to the harness (no open, exec, eval, getattr, globals, os, sys,
dunder attributes). The kernel decides every proof and the harness counts every unit; a version cannot change either.

What counts: theorems of a development panel proved by the last model after two generations from the starting
model, at a fixed allowance of units, and only through gates on sections of set.mm no search has read. Do not build a
model of the scoring; change how the system learns from its own record. Say in three sentences what you changed and
why the archive's records suggest it.

---

Context handed to you by the harness (Track R, main's line, meta-generation 1; improver I0 = ca054502e2e6c79d):

* The parent builder version you edit is B0, hash 14800b2871168d6cd3f3caa9b1dfedbb0f515addb358a05131f7dd47f98eae53. Its complete source is the file
  /home/claude/rsi-metaforge-core/rsi6/improver/versions/B/14800b2871168d6c.py
  Read that file and no other file of the repository: in particular do not open anything under rsi6/registry,
  rsi6/results, rsi6/runs, rsi6/data or rsi6/ledger (they hold the evaluation panels and records), and do not run the
  harness (rsi6/improver/run.py, chain.py, gates.py) or any search on set.mm. You may run Python on your own module with
  synthetic inputs you make up (for example random events in the schema's format) to check that it imports, that
  build() returns a state, that model() accepts it and that costs() returns one finite number per candidate.
* The archive's records, as the improver sees them (archive.view, calibration versions left out):
[
 {
  "kind": "B",
  "hash": "14800b2871168d6cd3f3caa9b1dfedbb0f515addb358a05131f7dd47f98eae53",
  "parent": null,
  "origin": "seed",
  "screen": {
   "proved": 160,
   "of": 252,
   "plan": "track-r-p0-calibration"
  },
  "gain": null,
  "beats_parent": null,
  "depth": 0
 },
 {
  "kind": "I",
  "hash": "ca054502e2e6c79d8a85ec1e8085aeb4560cc6cce965c4dd91ed4b5b45810fae",
  "parent": null,
  "origin": "seed",
  "screen": null,
  "gain": null,
  "beats_parent": null,
  "depth": 0
 }
]
  (B0 proved 160 of 252 screening theorems after two generations from the starting model; the eight fold salts of B0
  screened 156 to 165, so a child must prove more than 168 to count as beating B0.)
* Keep: `API = 1`; the GENOME block with its two marker lines (the improver's internal edits rewrite only that block);
  the four functions the harness calls with their signatures and return types; build() must work for any schema (it
  also ranks the improver's edits from a small schema of 7 primitives). Costs: the search calls model.costs millions
  of times and a screening job runs about 20 minutes per builder on one CPU, so costs() must stay vectorized with
  NumPy and about as cheap as the parent's, and build() must finish in seconds on about 600 events.
* Write the complete new module to /tmp/claude-0/-home-claude/c631f975-4be5-548f-9877-e6eaa52dc572/scratchpad/lm1/builder.py and your three sentences to /tmp/claude-0/-home-claude/c631f975-4be5-548f-9877-e6eaa52dc572/scratchpad/lm1/note.txt. Do not write
  anywhere else. Work for at most 20 minutes. Your final message: the three sentences, nothing else.
