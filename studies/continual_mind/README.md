# One continuing mind

A learner that lives. One recurrent mind, housed in two workers at once, goes from field to field without ever being trained anew, and every field leaves behind ways of thinking that are tried in the
next one. It was written on the Owner's instruction of 2026-12-23 (`DIRECTIVE.md`) and stands apart from every RSI project in this repository: **the learning algorithm is fixed.** Experience changes
weights, memories, routines and routing. Nothing here edits its own source, its optimizer or its learning rule, makes a successor or searches for an architecture.

```bash
pip install -r studies/continual_mind/requirements.txt
python -m studies.continual_mind --life runs/first --preset cpu --minutes 60      # begins a life; the same command goes on with it
python -m unittest studies.continual_mind.tests.test_life                         # the mechanisms, half a minute on one core

# or go on with the first life (10,240 moments), whose checkpoint lies on a branch of its own
git clone --depth 1 -b continual-mind/first-life https://github.com/sunghunkwag/rsi-metaforge-core runs/first-life
python -m studies.continual_mind --life runs/first-life --minutes 60
```

`runs/first/checkpoint.pkl` holds the whole learning state (weights, target encoders, optimizers, both memories, readings and their evidence, messages, the worlds in mid-episode, dice). A life that is
taken up again goes on to the last bit as it would have, in one process or in two. `log.jsonl` has one line for every long sleep. `--a` and `--b` name the fields either worker passes through, also when
a life is taken up again. On Kaggle: `kaggle.ipynb` (`--preset kaggle`, one GPU).

## What it does, moment by moment

`Worker.step` (`worker.py`) takes what the world answered and returns the next moves:

1. **Evidence.** Several *readings* of the situation live side by side: its own, two recalled ones, and one it was told by the other worker. Each had foreseen something. How well it did moves the
   weight of each; none is dropped while the matter is open.
2. **The event** goes through the core (`core.py`) under every reading: a fast state, a slow state and eight slots, each with a rate network of its own, in continuous time.
3. **Thinking** (`think.py`). A router looks at the question, the belief, how unsure it is and the routine it is trying, and picks places to read, operations out of a shared bank and places to write.
   The outcome goes back into the same core. The first operation is always carried out; a learned chance decides about more, and each costs something.
4. **Recall** (`memory.py`), when readings disagree or all of them fail: patterns are looked up by *how this place answers*, applied to the current slots, and have to win by evidence.
5. **Steering**, a fixed function: every first move is simulated under the two likeliest readings and four world models that may disagree. Worth and observable cost count, and so does what a move would
   settle: disagreement measured against the error that stays however often a thing is seen. If the best moves are close it simulates once more.
6. **Learning** goes on in between (`learn.py`): recent fragments, old ones and a few that both workers have in common, in one update.

## How something learned in one field can serve in another that looks nothing like it

* **The key of a memory** is made only of comparisons inside one stretch of experience: does this change resemble the one three moments ago, was the move the same, have I been here before, do changes
  resemble each other when the moves of two moments earlier were the same. These numbers do not change when the sense is exchanged, the codes are rotated or the moves are renumbered
  (`tests/test_life.py` checks it). The key is trained to foresee the later part of an episode.
* **The value of a memory** is a routine: a vector that bends the router, and so chooses which operations are applied to what. It is trained on the job it will have: a second copy of the mind begins the
  later half of a fragment with nothing but a routine out of *another* fragment, often one lived through in another body, and has to foresee several moments ahead.
* **A move reaches the world models only through the shared operations.** On the table from which they read lie the slots, the belief, the move under consideration and an echo of the last five moves.
  That a move takes effect only two moments later comes down to reading another place, and that is the same for every body.
* **In sleep** (`life.py`, `teach.py`) fragments in which a recalled routine kept helping are replayed first, and the core learns to foresee the same without it.

## Two workers, one mind

They begin from the same checkpoint and live in different fields. Every 16 moments they exchange 12 numbers through a trained codec and lend each other three real fragments. Every 128 moments (a *nap*)
their changes come together number by number, weighed by how much each number mattered to each worker; if one worker alone foresees real fragments out of both lives clearly better, the mind goes on from
that one instead. Every 1024 moments comes a long *sleep*: both workers and the core as it was before say what they foresee for the same fragments, in terms of what can be observed, and the core learns
from whoever was right. Where both were equally right and differ, it learns each answer under that worker's routine, so both stay. What was learned in sleep is kept only as far as it shows on real
fragments, what got worse is replayed, and the core goes back to both, who keep their memories and go on in mid-episode.

## Files

| File | What is in it |
| --- | --- |
| `config.py` | every number set from outside; presets `cpu`, `kaggle`, `tiny` (tests) |
| `core.py` | the continuous-time core: fast, slow, slots, and the echo of the last moves |
| `think.py` | operations, router, halting; what would come of a move |
| `senses.py` | the light wiring of a body: sight in, observables out, moves into the common latent action |
| `memory.py` | response patterns; episodic memory; the store of reusable patterns |
| `mind.py` | world models, values, wishes, a stretch of experience in closed loop, the codec |
| `learn.py` | the fixed learning rule |
| `worker.py` | the online step, steering, recall, waking up |
| `teach.py`, `life.py` | consolidation; two seats, talk, naps, sleep, keeping and taking up |
| `fields.py` | MiniGrid (a camera with a partial view), Gymnasium's classic control without speeds and at irregular intervals, a walk on a board, Crafter; most of them also with moves that take effect late |
| `look.py` | three looks at what a life has come to |
| `kaggle.ipynb` | the same on a Kaggle GPU |

## Where it differs from the instruction

* **No attention.** The instruction asks for a small attention layer between slots. `AGENTS.md`, section 9, forbids attention in this repository, so slots exchange information over gated wires that the
  state opens and closes. For the same reason recalled patterns are never mixed by likeness: likeness decides who gets a hearing, foresight decides who is believed.
* **The two workers take turns on one GPU** (each is a batch of streams); they are not stacked into one tensor program. Replay runs between moments, not in a thread, so that a life can be repeated exactly.
* **Added by the working session (a language model), not asked for by name:** the echo of the last moves; the comparisons between changes and earlier moves; naps, the short
  consolidations between the long ones; fields in which the lateness of moves changes unannounced.

## What has been seen so far

One life, one seed, on two CPU cores: 10,240 moments in each worker (four streams each; about an hour and a half), ten long sleeps, 679,443 shared numbers and light wiring for four bodies. A development
reading, no registered test. The records are in `results/first_life/`. The rule was changed twice on the way, by the working session: from moment 4,096 on patterns are looked up by when they foretell
effects (before: by the whole key), and from 6,144 on the mean of a night's steps is kept (before: the last one).

Utility of an episode, in the first and in the last quarter of a visit (`visits.txt`; chance moves: `chance_moves_baseline.txt`):

| Field | Chance moves | First worker | Second worker |
| --- | --- | --- | --- |
| a room, seen through a camera | 0.23 | 0.14 > 0.80; back 7,680 moments later 0.91 > 0.92 | |
| the room, lateness changes unannounced | 0.27 | 0.81 > 0.86 | 0.84 > 0.81, later 0.77 > 0.87 |
| a pole on a cart (20 at most) | 1.79 | | 1.13 > 10.78; back 7,680 moments later 5.61 > 8.37 |
| the pole, lateness changes unannounced | 1.64 | 1.90 > 5.81 | 6.24 > 5.89 |
| a car in a valley, lateness changes unannounced | 0.00 | 0.00 > 0.00 | 0.50 > 0.68 |
| a pendulum with five torques | 6.24 | 6.35 > 6.67 | |
| a room with a gap in the lava | 0.02 | 0.00 > 0.00 | |
| the same, lateness changes unannounced | 0.03 | | 0.14 > 0.00 |

* **What one worker has learned the other can do.** The second worker had never been in a room when it entered one, and did as well there from the first episodes on as the first worker at its best.
* **A relation carries over between bodies the mind has worn** (`look_own_moves_delay2.txt`, looks 1 and 2). The most alike pattern out of the other bodies has the same delay in 42 % of the cases for the
  room, 74 % for the pole and 47 % for the car (33 % by chance). A mind that begins anew and is given a routine out of *another* body in which effects came just as late foresees five moments with an error
  of 0.357 instead of 0.418 in the room and 0.313 instead of 0.381 with the pole; with a routine from a body in which they did not, 0.455 and 0.403. For the car it makes no difference.
* **Not reached: help in a body it has never worn** (look 3, a walk on a board). When all minds live along with the same chance moves, the life foresees about a tenth better than a newborn mind between
  moments 150 and 250 and no longer does by 300, and taking its patterns away changes nothing (`look_chance_moves_*.txt`, three seeds, two delays; the last runs were cut short). When each chooses its own
  moves the picture is mixed (`look_own_moves_*.txt`). This was the point of the whole, so it is the next thing to work on. A mind of this age has met a new body four times; it has had no occasion to
  learn how to meet one.
* **Not learned:** the way past the lava, and hardly anything about the pendulum. The steady pole was partly forgotten in 7,680 moments (10.78 to 5.61)
  and only partly back after another thousand (8.37).
* **Not run:** the preset `kaggle` on a GPU. Its mind (9.9 million numbers) has gone through living, a nap and a sleep on a CPU, for about a hundred moments, to check the shapes.
