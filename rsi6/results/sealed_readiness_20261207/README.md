# The sealed targets: why they stay sealed, and what has to hold before they are opened (2026-12-07)

**Decision.** The Owner decided on 2026-12-07 to keep the targets and reserves sealed and to
prepare the test only (instruction 31, `rsi6/OWNER_DIRECTIVE.md`). Nothing in this folder runs a
learner on a target or a reserve.

## What is sealed

| role | categories | state |
| --- | --- | --- |
| target | `facility`, `genassign`, `routing`, `satisfiability` | adapters written and audited under amendment 4 (`rsi6/audit/adapters_targets`); `genassign` replaced `flowshop`, whose reference values could not be fetched (`rsi6/registry/targets.json`) |
| reserve | `tour`, `colouring` | adapters written and audited; no learner run |

What keeps them sealed is the role lock of the kernel (`rsi6/kernel/roles.py`): a learner run on
a category is refused unless a ledger record unlocks its role. The committed ledger
(`rsi6/ledger/main.jsonl`, 9,920 records) unlocks and releases only `adoption:1`, `adoption:2`,
`adoption:3` and `adoption:5`; it holds no unlock of `target` or `reserve`. The tests in CI fetch the
published data of these categories to check their adapters (parsing and the published reference
values), and no test runs a learner on them.

## Why the test cannot be run now

1. **By the protocol.** `RESEARCH_PLAN.md`, section 2: the targets wait "until the whole
   improvement process is complete and every version, arm and budget is frozen, hashed and
   pushed", and with fewer than two rounds "the recursion claim cannot be tested". The registered
   lineages have at most one adopted generation each (process c: one provisional adoption, then
   stopped; process d: one adoption, amendment 6). Opening now would spend the targets on a test
   whose second half cannot be measured.
2. **By the driver.** `rsi6/experiments/targets.py` refuses to start on the committed ledger:
   process c is registered (`registration_c`) and has neither a freeze record nor its external
   gate, so the driver stops with "process c is registered and not finished: no target run before
   that".
3. **Process L is not a registered process.** Its plan says "nothing is written to the ledger,
   and no adoption here is a registered one" (`results/process_l_20261201/PLAN.md`). A lineage of
   process L can be taken to the targets only after it is registered.

## What has to hold before they are opened

All of the following, in this order, each recorded in the ledger:

1. **A lineage with at least two adopted generations** (G >= 2), each adopted through a gate on
   categories that no earlier decision of that lineage used. Process L is the candidate
   (`AGENTS.md`, section 7); its lineage must first be registered by an amendment that fixes its
   generations, gates and arms before the next generation runs.
2. **Process c closed**: its lineage frozen (a `freeze` record with `process: c`) and its external
   gate run, or an amendment that withdraws it from the target test with the reason.
3. **Every version, arm and budget frozen**, by the digests of their states, in a `freeze` record
   per process; pushed before the unlock.
4. **The pilot of section 6** ("a gate before the test") on source categories only: seed-to-seed
   variance, headroom and cost per run, and from them the number of seeds needed for the registered
   margin. If the pilot says the margin cannot be reached here, the test is not run on a weaker
   design and the targets stay sealed.
5. **The decision rules of `RESEARCH_PLAN.md`, section 14** written into the amendment that
   registers the test: paired tests within categories, Holm's correction across the claims the
   test decides, and CPU-matched baselines (section 6 already requires the `compute` and `search`
   arms to reach the measured CPU of the arm they are compared with).
6. **Then** the driver is run once on the registered ledger; it unlocks the target role, measures
   every arm on every target and every registered seed, and records `target_done`. It is never run
   again.

## Findings of the protocol review of 2026-11-12 that bear on the target test

A static review of the RSI-6 protocol (pull request #61, kept at the tag
`archive/research/rsi6-protocol-feasibility-review-20261112`) raised points that the amendment
registering the target test has to answer:

* **CPU parity (F5).** Section 6 gives a baseline *at least* the CPU of the arm it is compared
  with; an oversized budget step can give it far more. Section 14, rule 3 now requires a +-10% band
  and makes a comparison void when no run lands in it.
* **Category clustering (F6).** Many seeds on four target categories are not many independent
  categories. Intervals are blocked by category, each category's result is reported, and the claim
  is limited to the categories observed (section 14, rule 4).
* **Forgetting (F8).** A replay of capabilities acquired by earlier versions, scored separately, so
  that a later version that loses them is seen.
* **Invariance gates (F3).** A check that a change (for example of names) makes no difference is
  an equivalence test with a margin fixed beforehand, not a difference that fails to reach
  significance.

## Checklist for the agent that prepares the opening

- [ ] amendment registering the lineage that will be tested (process L or another), committed
      before its next generation
- [ ] G >= 2 adopted generations in that lineage, each through its own gate
- [ ] process c frozen and its external gate run, or withdrawn by amendment
- [ ] `freeze` records for every process the driver reads
- [ ] pilot run and its seed count recorded
- [ ] amendment registering the target test with the section 14 rules, committed before the unlock
- [ ] `python -m rsi6.experiments.targets` on the registered ledger, once
