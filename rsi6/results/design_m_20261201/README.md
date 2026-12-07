# Design m, a train part that moves on: what the runs show (2026-12-01)

Development only. The plan is `PLAN.md`, committed before the runs. Design x's search, model and
improver, unchanged, in a chain that goes through the four development sections once, in the
database's order, and learns as it goes; measured by what it proves **at first sight** (one attempt
of 20,000 units, with the model made from its own proofs of everything before). Runs on
GitHub-hosted runners (workflow run 46556155790); records `rsi6/runs/dev-proof-m-chain.json`,
`dev-proof-m-control.json` and the two walks' states; reading `reading.json`
(`python -m rsi6.experiments.read_proof_m`), which gives all 2925 proofs to the kernel's checker
again. All are accepted.

## By the plan's rules

**The first half holds, the second half holds, and going on does not help.**

First sight at 20,000 units:

| section | theorems | nothing learned | control | **chain** | chain's model frozen after S2 | design p's M3 |
|---|---|---|---|---|---|---|
| Tarski's system S2 | 354 | | 230 | **250** | | |
| auxiliary axiom schemes | 379 | 59 | 231 | **274** | | 248 |
| uniqueness and unique existence | 125 | 12 | 62 | **66** | 67 | 58 |
| start of set theory | 157 | 36 | 119 | **124** | 120 | 122 |

* **First half** (needed 8, 3, 4): +215, +54, +88 over nothing learned, nothing lost. Holds.
* **Moving on helps** (needed 3 and 4 over the chain's own model frozen after S2, with a sign test
  at 5%): on uniqueness **−1** (5 gained, 6 lost); on the start of set theory +4 (4 gained, none
  lost, sign test 0.0625). **Fails on both.** The chain held 291 proofs after S2 and 763 at the
  end, its model went from 21 observers to 32, and at first sight it was no better for it.
* **Second half** (needed 4, 2, 2 over the control): +43 (48 gained, 5 lost), +4 (11 gained, 7
  lost), +5 (7 gained, 2 lost). Holds by the rule. On the two small sections the margins are
  what the rule asks and little more (sign tests 0.24 and 0.09).

## Beside the rules

* **Against design p's chain.** The walk spent 17.4 million units in all, 5.2 million of them on
  S2. Design p's three generations spent 106 million on S2 alone. At first sight the walk is above
  design p's third model on all three sections: +26 (33 gained, 7 lost), +8 (13 gained, 5 lost),
  +2. At 100,000 units its frozen models prove 77 of 125 on uniqueness (M3: 68) and 129 of 157 at
  the start of set theory (M3: 125). The two differ in more than the walk: design p's generations
  may use only what they proved themselves, and prove 124 of S2's 354 theorems; the walk has every
  earlier statement as its library, holds 291 of them, and so learns from more than twice the
  proofs. Design p's bank spends half to two thirds of its units on retries that prove nothing;
  the walk has none.
* **Coming back** adds where the chain has just started (41 of S2's 104 unproved theorems on the
  second and third look) and almost nothing later (3, 4 and 1).
* **Block by block** the first sight inside a section does not rise: on the auxiliary schemes 42,
  46, 42, 37, 33, 30, 28 of 50. Later theorems of a section are harder, and what was learned from
  the earlier blocks does not make up for it.
* The kernel refused 23,541 proofs the typed search found before it accepted one (the search does
  not track every distinct-variable condition); the control's models were made from 291 proofs of
  a search with nothing learned (123, 88, 22, 58 per section) for 57 million units.
* CPU: the walk 72 minutes, 40 of them in the improver, which starts from nothing after every
  block and grows with the record.

## What it says

* A chain that learns from proofs made with the whole earlier library, in one pass with a second
  look, makes in a twentieth of the units on S2 a model at least as good as the registered chain's
  third. That is about how the compute is spent, not a new capability.
* **More sections do not make this model better.** Design x's model holds relations between a goal
  and a candidate and never a name. A few hundred proofs fill it. It has no place for which
  statements a library's proofs lean on, which is what a chain that walks on keeps meeting.
* The second half shows again, as in design p and amendment 7: a search that uses its model makes
  a better next model than one that does not, at more than three times less compute.

## What is not claimed

Development on sections five frozen models had been tested on; two of the three later sections
have 125 and 157 theorems; one run; matched in units, not CPU. Nothing is registered, no section
was opened, and nothing here is evidence about artificial general intelligence.

## What follows

Design u (`../design_u_20261201/PLAN.md`): the same walk with one more primitive, how often the
chain's own proofs used a statement.
