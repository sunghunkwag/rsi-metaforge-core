A mind unlike ours
Bring about a qualitative leap: one learning mind that comes to do, in real general domains, kinds of things it could not do at all before, by ways of learning and thinking that no human designed and no human needs to understand.
More of the same is not the goal, and neither is a slightly better version of a known method. Wherever you can choose between a familiar mechanism and a stranger one that could open a new kind of ability, build the stranger one and make it run.
Throw out judging and measuring altogether. No benchmark, no baseline, no comparison, no ablation, no score table, no curve, no pass mark, no evaluation run. Every hour of computing goes into making the mind more able. What it does in its worlds shows all that needs to be seen.
Work in this repository. Start with code, not with a plan or a document. Do not ask me questions: decide, act, and tell me what you decided. Save this text unchanged as `studies/many_worlds/DIRECTIVE.md`.
Where the last build stopped
`studies/continual_mind` on the branch `continual-mind/one-life` got better in several bodies it knew and was no lasting help in one it had never worn. Each worker met four new bodies in its whole life, it lived about two steps a second, and every way it had of learning and thinking was laid out by hand. Do not repair it. Branch off from it, start the new package `studies/many_worlds`, and take over only its exact saving and resuming.
Six engines
Build all six, small and fast, and have them running together from the first run. Thousands of moments a second matter more than size.

1. One mind in hundreds of bodies at once. Copies live in different worlds at the same moment. They share their slow weights and one live field of latent vectors, which every copy writes to and reads from at every moment. What one body finds out, all the others can use the next moment. The copies speak to each other only through this field, in a code that nobody reads.
2. Its own law of learning. Every plastic connection carries a small state of its own and changes at every moment by one small recurrent cell that all connections share. The cell is given what passed through, what was foreseen wrongly and how utility moved, and finds out for itself what to make of that. Write no learning formula into it. The slow weights, this cell among them, are trained by one fixed gradient rule on how well things go later in the visit.
3. Its own way of thinking. Between two moments the core runs on by itself for as long as it finds worthwhile. Do not say what these inner steps have to mean. They need not be a forecast, a plan or a sentence. The world model is there for thought to consult: to start an imagined course, drop it and start another. Then train the first inner step to arrive at once where long thought arrived, so that thought starts from higher ground every time, without end.
4. Goals and worlds of its own. Half of the bodies ignore the points of the game. They go for goals that the mind draws in its own latent space, just beyond what it can reach. The mind also dreams worlds that do not exist, by crossing what it has learned in two unrelated ones, and practises in them. What it finds there is tried in the real ones at once. Dreams train thought and skill, never the world model.
5. Skills that swallow skills. A course of action that works again and again becomes one single move with a code of its own, and thought uses it like any button. Moves are made of moves, with no limit to the depth. The mind draws the borders and nobody names them. The same few steps of thought then reach from seconds to hours.
6. Against itself. Wherever a world takes several players, the mind plays itself and its earlier selves: Go, chess, poker, Atari duels, team battles, societies. The opponent is always as strong as the mind, so the next challenge never runs out. Football and Doom take one player in this engine; there it meets the built-in opponents.

The engines feed each other, and that loop is the leap. Thought finds a new course, the stack makes it a move, the field carries it into every body, a dream crosses it with something foreign, self-play demands the next one, and the law of learning makes each round faster than the last.
Footholds, not limits. A learned model with search went beyond human play in Go and chess without being told the rules (doi 10.1038/s41586-020-03051-4). Laws of learning found by training work in ways unlike gradient descent (arXiv 2012.14905). Six rounds of new strategy came out of hide-and-seek by self-play alone (arXiv 1909.07528). Three stacked levels of a world model raised success in a maze from 18% to 73% (arXiv 2610.06805). Learners raised on 10,000 different tasks adapted to unseen ones, and those raised on 100 hardly did (arXiv 2502.02869). Take the ideas, leave the transformers, and go past them.
Making it leap

* Follow what is strange and strong. When the mind does something nobody expected and it works, do not smooth it away or bring it back to a familiar form. Give it more bodies and more time, and let the other engines build on it.
* When progress turns gradual, change the kind. Do not tune constants. Couple two engines that were not yet coupled, open a deeper level of moves, let thought run longer, cross worlds that have nothing in common, or bring in a world unlike all before.
* When an engine goes dead, get it running again. A field nobody reads, thought that stops at once, moves that are never used: find the cause and fix it before anything else.
* Never settle. If a mechanism fails, do not lower the goal and do not stop at a report. Build a stranger one.

How it is built
PyTorch, recurrent throughout.

* One sense for every body. Any sight is cut into small pieces: a patch of a picture, a group of readings, a stretch of symbols. The same small recurrent column reads every piece, so nothing is newborn when the body is new.
* One hand for every body. A button or joint is known only by what it has done so far in this visit, in a running code kept up by one shared rule. Number and order make no difference.
* A recurrent world model with fast and slow states foresees sights, utility and cost several steps ahead. There is something to learn from at every moment, even where reward is rare.
* Gates, not comparisons. Writing to and reading from the field goes through gates set by a copy's own state.
* Steering kept apart. A fixed function weighs utility, cost and what can still be learned. Utility is scaled by its own past, so that no world's points outweigh another's.

The worlds
Real general domains from the first run. `pip install envpool nle` brings 3,094 registered worlds in 29 families, variants included, behind one fast batched interface, and NetHack beside them. It needs `apt-get install -y libopengl0 libgl1 libegl1 libglu1-mesa libosmesa6`. On 24 December 2026, on two CPU cores with Python 3.13, worlds from every family named in the next point started and ran, most at 1,000 to 50,000 moments a second. Worlds where several play at once take one move per player, under `players.action`; in Go, chess and poker the sides take turns through the ordinary move.

* Live in all of these at once: Atari, Procgen, Craftax, Doom (`vizdoom`), NetHack (`nle`), football, driving (`highway`), robot arms, hands, legs and whole bodies and muscle-driven limbs (`mujoco.*`; skip poles, pendulums and point masses), teams and societies (`lab2d`, and SMAX and Overcooked from `jaxmarl`), Go, chess and poker (`pgx`, `pettingzoo`).
* Nothing at toy level, not even as a first check: no integer or list tasks, no grid puzzles, no classic control, no little world made up for this project. Leave out `toy_text`, `classic_control`, `gymnax`, `minigrid`, `xminigrid`, `marlgrid`, `mpe2`, `mo_gymnasium`, `jumanji` and `box2d`.
* Every visit is different. When a copy enters a world, rewire it: shuffle the buttons, mirror, turn, recolour and rescale the picture, permute the readings and change their sign and unit, delay the controls, change the pace, and where the engine allows it change masses, friction and gravity. Tell the mind nothing about it.
* Leave when learning stops and go on to an unrelated world. A faster learner then sees more worlds in an hour. Aim for 10,000 visits as early as the hardware allows.
* Then go beyond games. ERA5 weather (`gs://weatherbench2/datasets/era5`), and from Hugging Face speech (`openslr/librispeech_asr`) and logs of a real robot arm (`lerobot/droid_1.0.1`), all open without a login. After that symbols and machines, read and written as bytes: a sandboxed Python interpreter, a proof checker, simulators of circuits and chemistry. Then whatever else is foreign to the mind.

Reach for
With one and the same mind, always going on to the next as soon as the last is within reach:

1. Enter a game or a body it has never met and act with sense within minutes.
2. Be in one mind what so far takes a specialist each: strong at Go and chess, winning at football against the hardest built-in team, running and grasping with the bodies of real robots, holding its own in Doom.
3. See very long undertakings through: all of Craftax, Montezuma's Revenge, NetHack to its end.
4. Leave the games: foresee weather, speech and the behaviour of real robots, then make programs and proofs.
5. Do what nobody can explain, and do it well. That is not a fault to be fixed. It is what we are after.

How to work

* Let the whole mind live in at least ten families at once from its first run, however small it is.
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
