**Ready for two T4s.** `kaggle.ipynb` goes on from the newest checkpoint on the branch `liquid-mind/life` (chapter 2774); its first cell has the clicks.

# Now

One command begins the life, or goes on exactly where the newest checkpoint stopped (from the root of the repository, Python 3.12 or 3.13):

```bash
python -m studies.liquid_mind
```

It needs `pip install torch numpy "envpool==1.3.0" "nle==1.3.0" rdkit cantera libroadrunner` and `apt-get install -y libopengl0 libgl1 libegl1 libglu1-mesa libosmesa6 libngspice0 gcc`. What is no game comes in with a
second command, before or while the mind lives (`pip install numcodecs pyarrow soundfile av`): weather, speech, a real robot arm, living cells, and what people wrote for machines.

```bash
python -m studies.liquid_mind.fetch --data runs/liquid_mind/data --room 3000
```

**Running.** One mind in about 220 bodies in some twenty to thirty families of worlds at once, 2124 worlds and those it makes itself by letting two worlds share one body, on four CPU cores without a GPU. The heart beats
and all seven engines are coupled to it: the field, the law of learning, thought, goals of its own and dreams, skills that are called, the library, earlier selves in worlds with several players. Beside the games it lives
in the weather of the whole globe, among people reading aloud, in a real robot arm that others lead, in rooms where it makes music, in chemical reactors that it runs, in 575 living things that biologists have written
down and that it tends, and at one terminal with machines behind it: a fenced Python interpreter, the Metamath checker, a reader of molecules, a circuit simulator.

**Newest checkpoint.** On the branch `liquid-mind/life`, in parts; its README says how to put it together. On the machine where it lives: `runs/liquid_mind/mind.pkl`, and the one laid aside before it `mind.pkl.old`.

**Read on what was laid aside** (`aside.py`): stretches that the mind lived without learning and has never learned from, part a with 1,222 of them and 420 partings in 42 worlds of 26 families, part b with 1,288 and 343
in 43 worlds of 28 families. No change stays in the life unless two trials on such parts, or on lives that are lived twice side by side, have decided for it. The three numbers are the three levels, the lowest first; +-
is one standard error of the least sure of them, every world one witness. Chapter 1202 is read with its newest weights, the others with the mean of their latest; the mind of now has learned for 200 updates after chapter
2724.

| | part | chapter 1202 | chapter 1979, the push before | chapter 2724, now |
|---|---|---|---|---|
| `hand` | a | .08 / .07 / .07 (+- .05) | .15 / .10 / .08 (+- .07) | .15 / .08 / .06 (+- .05) |
|  | b | .15 / .13 / .12 (+- .08) | .28 / .16 / .12 (+- .09) | .21 / .11 / .08 (+- .07) |
| `ranks` | a | -.01 (+- .03) | -.01 (+- .03) | .07 (+- .03) |
|  | b | .08 (+- .02) | -.01 (+- .03) | .03 (+- .04) |
| `within` | a | .044 / .046 / .039 (+- .011) | .116 / .282 / .275 (+- .018) | .105 / .267 / .295 (+- .021) |
|  | b | .036 / .040 / .034 (+- .005) | .106 / .282 / .282 (+- .030) | .097 / .251 / .277 (+- .020) |
| `lasting` | a | .030 / .017 / .015 (+- .009) | .056 / .060 / .046 (+- .012) | .058 / .068 / .058 (+- .016) |
|  | b | .020 / .009 / .007 (+- .003) | .051 / .066 / .062 (+- .020) | .049 / .061 / .056 (+- .017) |
| `passed_on` | a | .022 / .014 / .010 (+- .008) | .029 / .018 / .010 (+- .014) | .025 / .013 / .015 (+- .011) |
|  | b | .008 / .002 / .001 (+- .002) | .015 / .022 / .015 (+- .007) | .017 / .009 / .008 (+- .004) |
| `far` | a | -.03 / -.32 / -.39 (+- .10) | .12 / -.17 / -.21 (+- .03) | .15 / -.13 / -.17 (+- .03) |
|  | b | .12 / -.17 / -.24 (+- .05) | .19 / -.11 / -.22 (+- .05) | .19 / -.08 / -.16 (+- .04) |
| `rank` | a | 75 / 86 / 99 (+- 9) | 99 / 101 / 109 (+- 3) | 103 / 112 / 117 (+- 3) |
|  | b | 84 / 98 / 105 (+- 6) | 93 / 100 / 108 (+- 7) | 101 / 111 / 117 (+- 6) |

`hand` is how much of what sets copies of one body apart is foreseen from their hands, `ranks` whether ghosts foresee which hand leads to the better future, `within` what the connections of a visit spare one step ahead,
`lasting` what they spare at another time of the visit, `passed_on` what they spare a body beside it whose wires run otherwise; these three are shares of what the slow weights leave unforeseen and rise when those foresee
worse. `far` is how much of what changes is foreseen far ahead, against an oracle that knows the middle of what will come; `rank` how many directions the latents fill. The other signs stand in `TRIALS.md`.

* Beside the push before, stretch by stretch: `rank` has grown on every level and in both parts (+4.6 / 10.5 / 8.4 (2.0) and +8.2 / 10.4 / 8.3 (2.3)), and `far` is better in part a (+.023 / .038 / .038 (.014)) and at the
  top of part b (+.068 (.031)). `ranks` reads .07 (.03) and .03 (.04): perhaps a little more than nothing.
* `hand` has fallen in part b by .065 / .043 / .034 (.023 / .021 / .015); in part a it stands where it stood (-.002 / -.011 / -.019 (.02)). What the two upper levels foresee one step ahead with all they have learned has
  fallen as well, by .03 and .05 (.01). More directions are alive in them now, and what has been added is harder to foresee.
* What a visit teaches is near the most that connections can spare with this eye (.06 to .09 of `lasting`). What a hand finds out in one stroke within the visit, its code and since chapter 2753 its habits, has brought
  far more than anything the slow weights were taught in the same time.

**What stays**, each decided by two trials (`TRIALS.md` has all of it, and everything that is out):

* *Hands are tried out for real* (`_try_out` in `life.py`). Every sixteen moments copies of the whole world that nobody watches live each of the eight hands a body thinks of for sixteen moments. The one that has brought
  most is taken up and carried through, and all of it teaches the habit. +.44 (.08) and +.49 (.08) spreads more of what a stretch brings than with habits alone; in the first two stretches +.71 (.13) and +.53 (.12). Half
  of the packs go without.
* *Habits* (`habits.py`): what a hand has brought when the copies of a body parted leads the hand at the next choice. +.18 (.08) and +.17 (.07) spreads more of what a stretch brings; where a habit comes to be +.38 (.13)
  and +.32 (.12).
* *Seeing through the hand* (`grasp.py`): whatever answers to the same fingers counts as one, wherever it lies and however it is painted. `told` +.05 / .06 / .07 (.02) twice, `found` +.08 / .09 / .10 (.03) twice.
* *The slow weights are slow beside a visit* (`PACES` in `push.py`): before, what a visit had taught was dead before it ended. `lasting` +.05 / .08 / .06 and +.07 / .13 / .11 (.02).
* *What every finger brings about is found out number by number* (`find_out`), *what others have learned with other wires is believed as far as it has held for others* (`trust`), *what copies have found out goes on with
  all of them* (`follow`), *the word of a finger has no part in the straight way of the hand* (`straight`), and *the slope of an encoder is that of what it really does* (`Projector`).

**What came last.**

* *Hands are tried out for real* since chapter 2774. What a stretch brings from the third one on, without and with it, the slow weights being the same: MetaWorld Push 1.7 and 29.9, CoffeeButton 90 and 315, FaucetOpen 205
  and 833; Go1 on rough ground .11 and .92, Walker2d 37 and 147, the hand of muscles with a large cube -5.5 and 11.6; SafetyRacecarRun -45 and 101; NinjaHard 0 and 9.2, LaserGates 17 and 147, MarioBros 0 and 133. Worse
  on racetracks, where a hand that is held does not follow the curve, and in a few others. These bodies search in what really comes, and their copies have the dice of the world with them: that is what a body gets that
  can look, and not how able its instinct is.
* *Worlds can be split while they live* (`forks.py`, `forkall.c`). Every engine has a process of its own, and where the futures of one life part, that process is split with all its threads, in 1 to 20 thousandths of a
  second. When they come together, the others are let go. Before, a new engine had to make all moves once more, and about half of all worlds did not let their copies come together again and again. An engine that breaks
  down takes nothing with it but its own worlds. Doom, NetHack and the worlds of this package are not split.
* Four rounds of readers have gone over the program; what they found and what was mended is told at the end of `TRIALS.md`.

**What it stands on.** The field has places, and at each lies what was not foreseen there, what the world gave there and took, and notes in a code that nobody has chosen (`places.py`, `notes.py`). Ghosts run ahead before
a hand moves, one for each of eight chances, and the one that gets to the best place moves it (`ahead.py`); real forks of one life, in which several copies of a body do different things and then go on from the best,
teach them, foresight, skill, hope and habits. A goal is no place but a change that one ghost has brought about and the others have not, and it lies farther each time it is reached. Thought walks through its memory,
settles whole courses (`course.py`) and invents skills. The law of learning is taught at a distance: what a body has learned by the end of one stretch is tried at another time of the visit and by another visitor of the
same world. Dreams cross two unrelated worlds. The library answers sheet by sheet.

**Two T4s.** `kaggle.ipynb` fetches this branch and the newest checkpoint (from its own last session, if that was added as an input), lives until shortly before the session ends, and saves; beside the whole checkpoint it
leaves a smaller copy in parts, `home`, that can be put on `liquid-mind/life` as it is. It has never run on Kaggle. Here all its cells have run on the CPU, and living, learning and saving go through on a stand-in for a
second device that stops wherever two devices meet; how fast real T4s are, nobody has measured. There the mind has up to 384 bodies and learns from 64 stretches at once on each GPU. Once it lives there, that is the life;
what goes on here serves to try changes.

**Next.** On this machine the life has stood still at chapter 2774 since the evening of 27 December: its memory does not suffice for a life and a trial at once. Two trials are over since then. Instinct and hope do not
learn from hands that were really tried (`leans` -.019 (.007), `finds` -.015 (.004), `foretells` -.032 (.022) in new worlds), though foresight does (`led` +.011 / .009 / .008 (.002)); and to go where it is really new
when all hands bring the same finds something in 18 worlds and not 11, then in 13 and not 12: both out.

*All that was tried teaches what the hand does.* Of eight hands that are lived for real a body carries one through, and until now only that one told it what its hand does. Learned from every moment of all eight, the law
of the hand (`grasp.py`) foretells in the second stretch of a visit .35 of what will set the ends of the next eight hands apart, and not .06 (the middle one of 15 worlds of numbers; from .02 to .63, and from .00 to .22),
in Pong and Coinrun .43 and not .08 and .00, in four other worlds of pictures next to nothing either way. It needs no slow weights. Two copies of the newest checkpoint are to learn side by side, one of them seeing by
such laws.

*Goals of one's own are tried for real*, as points are now: of eight hands the one is taken that has really come nearest. It runs on the stage. And *the lesson of where hands lead*, by itself.

*The law of the hand goes on moment by moment.* In worlds of numbers what a hand brings about is learned well within the visit, and half of it is lost on the way: rolled on number by number it tells .083 of what sets
copies apart 1 to 32 moments later, as it is handed on now .048, and the mind tells .042.
