One liquid mind
Bring about a qualitative leap: one learning mind that comes to do, in real general domains, kinds of things it could not do at all before, by ways of learning and thinking that no human designed and no human needs to understand.
The leap is a loop. When a new world costs less experience than the one before, the same hour of computing buys more worlds, and those make the next one cheaper still. This is a route to superintelligence without recursive self-improvement: the program stays fixed, and what grows is the mind's ability to learn.
A slightly better version of a known method is not the goal. Where you can choose between a familiar mechanism and a stranger one that could open a new kind of ability, build the stranger one and make it run.
Throw out judging and measuring altogether. No benchmark, no baseline, no comparison, no ablation, no score table, no curve, no pass mark, no evaluation run. Every hour of computing goes into making the mind more able. What it does in its worlds shows all that needs to be seen.
Work in this repository. Start with code, not with a plan or a document. Do not ask me questions: decide, act, and tell me what you decided. This text takes the place of my earlier directives. Save it unchanged as `studies/liquid_mind/DIRECTIVE.md`.
Where the last build stopped
`studies/continual_mind` on the branch `continual-mind/one-life` got better in several bodies it knew and gave no lasting help in one it had never worn. Each worker met four new bodies in its whole life, it lived about two steps a second, and every way it had of learning and thinking was laid out by hand. Do not repair it. Branch off from it, start the new package `studies/liquid_mind`, and take over only its exact saving and resuming.
The heart: a liquid JEPA
JEPA settles what to foresee: the mind's own inner state of the world, never the picture itself. Liquid cells settle when: each runs at a pace of its own that changes with what happens. Join the two so tightly that neither is an add-on. Foresight is the main teacher, and time is real and uneven.

1. Levels that see farther and farther. As in H-JEPA (arXiv 2610.06805), every level foresees in a latent space of its own, farther ahead than the level below, and lets go of what it cannot foresee at its pace. States flow up, goals flow down. Each level holds its state in several slots, each with its own pace, so that things that move apart stay apart. Train all levels together on foresight in latent space plus SIGReg against collapse, with no decoder, no teacher network and no stopped gradient (LeWorldModel, arXiv 2603.19312). End every encoder in a small projector with BatchNorm, as its authors do, or SIGReg cannot do its work. Let both look only at what changes within a visit, with the visit's own mean taken off. With many worlds in one batch the latent otherwise takes the easy way out: it says which world it is in and nothing more, and the clock of point 3 stands still. From two states, also tell which moves lay between them. Otherwise the latent keeps the scene and drops whatever moves in it, as H-JEPA did on video from real robots (see also arXiv 2610.07540).
2. Liquid cells in place of the transformer. One step of any length in one evaluation:
`z(t + dt) = z(t) + (1 - exp(-rate * dt)) * (goal - z(t))`
Rate and goal follow from the state, the moves made during the step and the surprise. This is a liquid time-constant cell, solved in closed form for an input that holds still during the step (compare arXiv 2106.13898). Set no upper limit on the rate, so that a cell can open fully within a single moment. Let cells work in pairs with a complex rate, so that they can swing as well as settle. Train on steps of every length, drawn at random. Then there is no solver and no long rollout: the same cell foresees the next moment or the five hundredth.
3. A clock that flows. The levels of H-JEPA tick at fixed strides, and its authors name steps of variable length as a direction still open. Go there. Each level learns to expect its own error at every distance. Its next step goes on for as long as that error stays below half of what changes within a visit, and ends where it would lose the thread. Steps are short while the mind is young and stretch as it learns: moments in a fight, minutes on a quiet road.
4. One surprise that moves everything. What a level failed to foresee quickens its pace, opens its plastic connections and lets thought go on for longer. Calm slows all three. Perceiving, learning and thinking then speed up together, exactly where something is new.
5. Thought as a whole course that settles. Do not only roll forward step by step. Set all states along an imagined course free at once, on all levels, gaps and impossible jumps included, and let them pull one another into place until the course holds together (after PALM, arXiv 2612.27954). Begin with stretches that were really lived, joined where their latent states lie close (arXiv 2612.11606). Leave the length of the steps free as well, and let buttons be mixtures until the course has settled. Then make its first move.
6. What if. After every real moment, learn from the moves that were not made: take what came, and add the difference between what the mind foresees for the other move and for the one it made (arXiv 2611.24778). One lived moment then teaches about every move. This goes wrong where things jump or collide. There, live the fork for real: copies with the same seed that make the same moves see the very same thing, so let twins go together and then part (after Fork-JEPA, arXiv 2611.28350). Forks are real and teach the world model. Reckoned what-ifs train only skill and thought.

Take SIGReg from the official H-JEPA code (`kevinghst/H-JEPA`, MIT) and a liquid cell to start from out of `ncps` (`mlech26l/ncps`, Apache-2.0). For long stretches on a GPU, use the kind of liquid cell that solves a whole sequence in parallel (LrcSSM, arXiv 2505.21717). Their transformers stay out.
Seven engines around it
Build all seven, small and fast. Thousands of moments a second matter more than size.

1. One mind in hundreds of bodies at once. Copies live in different worlds at the same moment. They share their slow weights and one live field of latent vectors, which every copy writes to and reads from at every moment. What one body finds out, all the others can use the next moment. The copies speak to each other only through this field, in a code that nobody reads.
2. Its own law of learning. Beside the slow weights lies a thin low-rank layer of plastic connections, private to each copy. Every one of them carries a small state of its own and changes at every moment by one small liquid cell that all of them share. The cell is given what passed through, the gradient of what was just not foreseen, and how utility moved. It finds out for itself what to make of that. Write no other learning formula into it. The slow weights, this cell among them, are trained by one fixed gradient rule on how well things go later in the visit and in the visits after it.
3. Thought that turns into instinct. Between two moments the core runs on by itself for as long as it finds worthwhile, with a bank of inner operations that have no names and that it strings together as it likes. Do not say what these inner steps have to mean. Then train the first inner step to arrive at once where long thought arrived, so that thought starts from higher ground every time, without end.
4. Goals and worlds of its own. Half of the bodies ignore the points of the game and go for goals that the mind draws in its own latent space, just beyond what it can reach. The mind also dreams worlds that do not exist, by crossing what it has learned in two unrelated ones, and practises in them. What it finds there is tried in the real ones at once.
5. Skills that swallow skills. One step of an upper level is a skill, as long or as short as the flowing clock makes it. What works again and again becomes one single move with a code of its own, and thought uses it like any button. Moves are made of moves, with no limit to the depth. The mind draws the borders and nobody names them.
6. Nothing learned is lost. What changed in the plastic connections during a visit goes into a library, together with a short fragment of what happened. Where the present is foreseen badly, try a few dozen of these on the last moments and go on from the one that foresees best. While several fit, keep them going side by side. Evidence decides, never looks: what was learned in one world is found again in a world that looks nothing like it, because both answer to moves in the same way. Do not simply carry the last visit's changes over; that does harm (SE-JEPA, arXiv 2611.39434). What keeps helping in unrelated worlds is trained into the slow weights and comes free from then on. When the slow weights have moved on, learn an entry again from its fragment.
7. Against itself. Wherever a world takes several players, the mind plays itself and its earlier selves: Go, chess, poker, Atari duels, team battles, societies. The opponent is always as strong as the mind, so the next challenge never runs out. Football and Doom take one player here; in those it meets the built-in opponents.

The engines feed each other. Thought finds a new course, the flowing clock makes it a move, the field carries it into every body, a dream crosses it with something foreign, the library keeps it, self-play demands the next one, and the law of learning makes each round faster than the last.
Making it leap

* Follow what is strange and strong. When the mind does something nobody expected and it works, do not smooth it away or bring it back to a familiar form. Give it more bodies and more time, and let the other engines build on it.
* When progress turns gradual, change the kind. Do not tune constants. Couple two engines that were not yet coupled, add a level, let thought run longer, cross worlds that have nothing in common, or bring in a world unlike all before.
* When a part goes dead, get it running again. A latent that flattens, a clock that stands still or ticks at every moment, a field nobody reads, thought that stops at once, moves that are never used: find the cause and fix it before anything else.
* Never settle. If a mechanism fails, do not lower the goal and do not stop at a report. Build a stranger one.

How it is built
PyTorch, recurrent and liquid throughout.

* One sense for every body. Any sight is cut into small pieces: a patch of a picture, a group of readings, a stretch of symbols. The same small column reads every piece, so nothing is newborn when the body is new.
* One hand for every body. A button or joint is known only by what it has done so far in this visit, in a running code kept up by one shared rule. Number and order make no difference.
* Gates, not comparisons. Writing to and reading from the field goes through gates set by a copy's own state.
* Steering kept apart. Utility, cost and what can still be learned are foreseen separately, and a fixed function weighs them. Utility is scaled by its own past, so that no world's points outweigh another's. What stays unforeseeable however often it is seen counts for nothing. The mind never sets its own reward.
* Real and imagined kept apart. Only lived moments train the world model. Thought, dreams and reckoned what-ifs never do.
* One slow mind. All copies push the same slow weights in the same update, together with replayed older visits. Never average weights that have drifted apart.
* Everything is saved: weights, plastic changes, clocks, field, library, optimizer and the place in every world.

The worlds
Real general domains from the first run. `pip install envpool nle` on Python 3.12 or 3.13 brings 3,094 registered worlds in 29 families, variants included, behind one fast batched interface, and NetHack beside them. It needs `apt-get install -y libopengl0 libgl1 libegl1 libglu1-mesa libosmesa6`. Even on two CPU cores, expect 1,000 to 50,000 moments a second from most worlds. Four things to know: `seed` takes a list, so twins can share one; give them the same rewiring too. Doom wants `use_combined_action=True`. Where several play at once, there is one move per player, under `players.action`. In the `pgx` games the sides take turns through the ordinary move, and `legal_action_mask` says which moves are allowed.

* Live in all of these at once: Atari, Procgen, Craftax, Doom (`vizdoom`), NetHack (`nle`), football, driving (`highway`), robot arms, hands, legs and whole bodies and muscle-driven limbs (`mujoco.*`; skip poles, pendulums and point masses), teams and societies (`lab2d`, and SMAX and Overcooked from `jaxmarl`), Go, chess and poker (`pgx`, `pettingzoo`).
* Nothing at toy level, not even as a first check: no integer or list tasks, no grid puzzles, no classic control, no little world made up for this project. Leave out `toy_text`, `classic_control`, `gymnax`, `minigrid`, `xminigrid`, `marlgrid`, `mpe2`, `mo_gymnasium`, `jumanji` and `box2d`.
* Every visit is different. When a copy enters a world, rewire it: shuffle the buttons, mirror, turn, recolour and rescale the picture, permute the readings and change their sign and unit, delay the controls, and where the engine allows it change masses, friction and gravity. Above all make time uneven: change the pace within a visit, drop moments and let them come late. That is where liquid cells earn their place. Tell the mind nothing about any of it.
* Leave when learning stops and go on to an unrelated world. A faster learner then sees more worlds in an hour. Aim for 10,000 visits as early as the hardware allows: learners raised on 10,000 different tasks adapted to unseen ones, and those raised on 100 hardly did (arXiv 2502.02869).
* Then go beyond games. ERA5 weather (`gs://weatherbench2/datasets/era5`), and from Hugging Face speech (`openslr/librispeech_asr`) and logs of a real robot arm (`lerobot/droid_1.0.1`), all open without a login. After that symbols and machines, read and written as bytes: a sandboxed Python interpreter, a proof checker, simulators of circuits and chemistry. Then whatever else is foreign to the mind.

Reach for
With one and the same mind, always going on to the next as soon as the last is within reach:

1. Enter a game or a body it has never met and act with sense within minutes.
2. Be in one mind what so far takes a specialist each: strong at Go and chess, winning at football against the hardest built-in team, running and grasping with the bodies of real robots, holding its own in Doom.
3. See very long undertakings through: all of Craftax, Montezuma's Revenge, NetHack to its end.
4. Leave the games: foresee weather, speech and the behaviour of real robots, then make programs and proofs.
5. Do what nobody can explain, and do it well. That is not a fault to be fixed. It is what we are after.

How to work

* Get the heart beating first, in at least ten families at once. Then couple the engines to it one after the other within the same session, without starting the mind over.
* Move to a GPU as soon as it lives. If this machine has none, write one Kaggle notebook (two T4s, 12-hour sessions, a weekly quota) that fetches the branch, resumes the newest checkpoint, lives until shortly before the session ends, and saves. Start it yourself if a Kaggle login is already set up here. Otherwise give me the notebook and the exact clicks, and carry on meanwhile. Never ask for a password or key in the chat.
* The mind goes on. When the program changes, carry its weights and memory over, and start from nothing only when there is no other way.
* Commit and push after every step that works. Keep a short `NOW.md` with what is running, the newest checkpoint and the next change, so that a later session can go straight on.

What stays fixed

* The program is the same for every world. Adapters convert formats and nothing else: no rule tables, no shaped rewards, no settings per world.
* No recursive self-improvement. The mind never edits its source, replaces its optimizer, makes a successor or searches architectures. You change the program; the mind changes only its weights, states and memories.
* No attention, no transformers, no language model and nothing pretrained.
* The mind lives only in its worlds: no network, no shell, no files but its checkpoint.
* `AGENTS.md` holds, including its rules on commit identity and attribution lines. Leave `main`, other branches and other packages alone. No pull request and no merge without my word.

Handing over
Push the branch with the one command that continues the life, and the newest checkpoint on a branch of its own, in parts below GitHub's limit of 100 MB a file. Then tell me in a few lines what the mind does now that it could not do before, what is strange about it, and what you will unleash next. Say only what really ran.
