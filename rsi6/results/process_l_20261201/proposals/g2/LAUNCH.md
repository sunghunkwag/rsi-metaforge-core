# Generation 2, arm A: how the three proposers were started and what came back (2026-12-07)

**Started** 2026-12-07 at about 01:37 UTC by the working session (instruction 30), as the plan's
changes of 2026-12-03 fix it: arm A first, one submission each, no round of feedback.

* **Proposers.** Three sub-agents of the working session (Claude Opus 5.5), each a fresh agent with
  no memory of this repository and no part of the coordinator's context, run in the background.
* **Folders.** Each proposer got its own copy of one folder, built by

  ```sh
  python -m rsi6.experiments.llm_bundle \
      --record rsi6/results/process_l_20261201/records/train_g1_s2.json \
      --brief rsi6/results/process_l_20261201/proposals/g1/a/final/brief_next.md \
      --tools rsi6/results/process_l_20261201/proposals/g2/tools_as_handed \
      --incumbent g1a_s2 --out FOLDER
  ```

  with `note.md` (`note_g2.md`) and `record/controls.md` (`proposals/g2/controls_train.md`) added.
  Before the start, all 27 files of the folder matched `handed_arm_a.json` by SHA-256.
* **Message.** `launch.md`, with `FOLDER` replaced by the proposer's folder (`a1`, `a2`, `a3`).

**Returned.** a2 after about 60 minutes, a3 after about 69, a1 after about 75. In no folder was a
file outside `proposal/` changed (checked against the folder as handed); a3 also left working files
in a folder of its own beside `proposal/` (`a3/scratch/`). Every proposer was refused, by its own
environment, the writing of a file named `reports.md`, and returned its report as text instead; the
coordinator saved each text, unchanged, as `final/reports.md`.

| proposer | `learner.py` (sha256) | lines | audit (automatic) |
| --- | --- | --- | --- |
| a1 | `b4e980a1b8e8333e…` | 1306 | passes |
| a2 | `e53c350ddc059ef8…` | 1135 | passes |
| a3 | `f4e3b21542b58397…` | 1125 | passes |

The learners are `rsi6/learner/proposed/g2a1.py`, `g2a2.py` and `g2a3.py`; what each proposer
returned is in `a1/final/`, `a2/final/` and `a3/final/`; the hand part of the audit is in
`a_audit.md`; the controls the session wrote for them are `controls/g2a1_n0.py` to `g2a3_n6.py`.
