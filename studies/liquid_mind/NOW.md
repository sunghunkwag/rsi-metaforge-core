**Ready for two T4s.** `kaggle.ipynb` goes on from the newest checkpoint on the branch `liquid-mind/life` (chapter 2936); its first cell has the clicks.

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
is one standard error of the least sure of them, every world one witness. Chapter 1202 is read with its newest weights, the others with the mean of their latest; the push before was the mind of chapter 2724 after 200
more updates, and the mind of now has learned about 1,050 updates more than that.

| | part | chapter 1202 | chapter 2724, the push before | chapter 2936, now |
|---|---|---|---|---|
| `hand` | a | .08 / .07 / .07 (+- .05) | .15 / .08 / .06 (+- .05) | .15 / .08 / .06 (+- .05) |
|  | b | .15 / .13 / .12 (+- .08) | .21 / .11 / .08 (+- .07) | .20 / .09 / .07 (+- .07) |
| `ranks` | a | -.01 (+- .03) | .07 (+- .03) | .09 (+- .04) |
|  | b | .08 (+- .02) | .03 (+- .04) | .04 (+- .04) |
| `within` | a | .044 / .046 / .039 (+- .011) | .105 / .267 / .295 (+- .021) | .106 / .256 / .321 (+- .020) |
|  | b | .036 / .040 / .034 (+- .005) | .097 / .251 / .277 (+- .020) | .100 / .245 / .308 (+- .021) |
| `lasting` | a | .030 / .017 / .015 (+- .009) | .058 / .068 / .058 (+- .016) | .059 / .053 / .052 (+- .014) |
|  | b | .020 / .009 / .007 (+- .003) | .049 / .061 / .056 (+- .017) | .049 / .048 / .052 (+- .014) |
| `passed_on` | a | .022 / .014 / .010 (+- .008) | .025 / .013 / .015 (+- .011) | .027 / .008 / .018 (+- .010) |
|  | b | .008 / .002 / .001 (+- .002) | .017 / .009 / .008 (+- .004) | .020 / .008 / .017 (+- .003) |
| `far` | a | -.03 / -.32 / -.39 (+- .10) | .15 / -.13 / -.17 (+- .03) | .15 / -.12 / -.17 (+- .03) |
|  | b | .12 / -.17 / -.24 (+- .05) | .19 / -.08 / -.16 (+- .04) | .18 / -.09 / -.16 (+- .04) |
| `rank` | a | 75 / 86 / 99 (+- 9) | 103 / 112 / 117 (+- 3) | 104 / 112 / 117 (+- 3) |
|  | b | 84 / 98 / 105 (+- 6) | 101 / 111 / 117 (+- 6) | 102 / 111 / 116 (+- 6) |

`hand` is how much of what sets copies of one body apart is foreseen from their hands, `ranks` whether ghosts foresee which hand leads to the better future, `within` what the connections of a visit spare one step ahead,
`lasting` what they spare at another time of the visit, `passed_on` what they spare a body beside it whose wires run otherwise; these three are shares of what the slow weights leave unforeseen and rise when those foresee
worse. `far` is how much of what changes is foreseen far ahead, against an oracle that knows the middle of what will come; `rank` how many directions the latents fill. The other signs stand in `TRIALS.md`.

* Beside the push before, stretch by stretch, the slow weights stand where they stood. `hand` +.001 / -.008 / .000 (.008 / .006 / .002) in part a and -.013 / -.019 / -.008 (.004 / .010 / .004) in part b, `ranks` +.024
  (.031) and +.013 (.028), `far` +.003 / +.010 / +.006 (.002 / .004 / .006) and -.001 / -.005 / -.008 (.003 / .004 / .004), `rank` +1.1 / .0 / .0 (.6 / .7 / .4) and +1.1 / +.5 / -.5 (.4 / .4 / .3).
* `lasting` has fallen on the middle level, by .014 (.006) and .012 (.004), and `passed_on` has risen at the top, by .003 (.003) and .009 (.002). At the top the slow weights foresee less alone than they did, by .036
  (.009) and .051 (.009) of what changes there, and the connections of a visit make up for it: with them the top level foresees +.008 (.003) and +.003 (.003) more, and `within` has risen by .026 (.003) and .032 (.004).
* As the life has it, the connections made by the weights of a hundred updates before: `hand` .146 / .074 / .061 and .199 / .097 / .079, `ranks` .09 (.05) and .05 (.04), `within` .122 / .268 / .369 and .118 / .253 /
  .349, `lasting` .058 / .038 / .031 and .050 / .037 / .032, `passed_on` .024 / .007 / .020 and .018 / .007 / .016.
* What a visit teaches is near the most that connections can spare with this eye (.06 to .09 of `lasting`). What a hand finds out in one stroke within the visit, its code and since chapter 2753 its habits, has brought
  far more than anything the slow weights were taught in the same time. And what is found does not get lost any more: see the way back, below.

**What stays**, each decided by two trials (`TRIALS.md` has all of it, and everything that is out):

* *All that was tried teaches what the hand does* (`_taught` in `life.py`, `Grasp.tried` in `grasp.py`). The law of the hand is learned from every moment of all eight tried hands, and not only of the one that is carried
  through. In two times 52 worlds that neither copy had met: `told` +.036 / .033 / .030 (.011) and +.036 / .038 / .038 (.011), `found` +.042 / .039 / .036 (.013) and +.044 / .046 / .046 (.013), `hand` from .016 / .009 /
  .007 to .025 / .013 / .013 and from .015 / .009 / .007 to .025 / .019 / .015.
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

* *All that was tried teaches what the hand does*, from chapter 2774 on. Read as the life has it on part a of another laying aside, 1,309 stretches in 40 worlds where nobody had tried anything out, without and with it:
  `hand` .042 / .020 / .020 and .042 / .020 / .021, `ranks` .016 and .031 (.020), `within` .106 / .261 / .288 and .108 / .270 / .295, `lasting` .044 / .019 / .021 and .044 / .021 / .023, `passed_on` .028 / .008 / .009
  and .027 / .008 / .012. So nothing is lost where hands are not tried out, and nothing gained. Behind are what the slow weights foresee alone there, by .004 / .011 / .007 (.001 / .002 / .003), and in the second trial
  how instinct leans among tried hands, by .016 (.004) in 17 worlds.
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

**Next.** The life has gone on from chapter 2936, the newest that is pushed, to chapter 3273. Out since the push of chapter 2774, all of it in `TRIALS.md`:

* *A course of moves, changed every few moments* for the best of eight that were really lived: -.011 (.114) spreads in 25 worlds. This first trial was ended early, after 28 of its 52 worlds, and the second was not begun.
* *Goals of one's own, tried for real* as points are: +.064 (.071) and +.053 (.057) spreads nearer in two times 52 worlds.
* *Foresight learns from where tried hands have led*: `hand` +.002 / .000 / .001 (.001), then +.001 (.001) with `rank` -.33 / -.33 / -.38 (.12 / .14 / .13).
* *What is new counts only as far as the hand sets it*: something was given in 16 of 43 worlds with it and in 17 without, +.022 (.136) spreads a stretch in 27 worlds. The second trial was not begun, the first had failed.
* *Going back to the newest of all ends, old and new*, dropped by a loop without a mind: found in .67 of the lives beside .70 with the present ends alone.
* *Hope judges the places to which tried hands have led*, dropped by a probe: beside what the last sixteen moments brought it adds r +.03 (.03).
* *Reflexes*, laws from what is read to the joints, asked at every moment, dropped by a loop without a mind: under the conditions of the life -.03 (.14) spreads in six worlds.
* *More passes through the same memory*: after one more a copy was no better in 52 new worlds (`hand` .000 (.001), `lasting` -.007 / -.009 / -.020 (.003)). What two T4s can bring has to come from worlds that cost less.

*The way back to where the mind has been farthest* turns again since chapter 2917. It is the one loop in which a visit begins where an earlier one ended, and it was all but blocked since chapter 876: the library of ways
was full, and a way gone along once in vain was forgotten. Now none is forgotten on which something was gained, and 504 forgotten ways out of older checkpoints that still lead where they led are back. Since chapter 3047
up to sixteen ways, one of a family, are *undertakings*: what has just been brought farther is gone along again and again until six goings in a row have brought nothing. Long ways are gone through outside the rounds, so
that nobody sits and waits meanwhile. Since chapter 3096 a pack can also go back *within its visit*: when the life in which it was led is over in all of its copies, it returns in the same clothes to the farthest point,
so that a second try knows what the first has learned. Four coins inside the life decide what comes next, each the other's trial: hands that are let go at the very end of the way, packs that all play there and try their
hands out for real, packs that stay for as long as their way becomes longer, and packs that go back within the visit. After 170 goings the second was ahead once by more than twice the error (a going made the logarithm of
the best larger by .28 and not by .06, +.22 (.10)); the goings since chapter 3096 are its second trial. The others are open.

*Scouts go ahead of the mind* since chapter 3191 (`scouts.py`, `--scouts 2`). Processes of their own, for which nobody waits, go along a way, live courses of moves from there in real futures at the speed of the engine,
keep a map of the places they have seen, and bring home ways that lead farther; since chapter 3273 they also begin whole lives anew, walk through NetHack, and by turns search every world that has never given anything,
such as Montezuma's Revenge. Half of their spells also try pieces of what has paid in worlds with the same hands, the other half's trial. The mind is led along the end of such a way and goes on by itself. That is blind
search and no skill of the mind, and every way tells whether a scout had a hand in it. In one minute each PrivateEye went from 123 to 14,800, Qbert from 925 to 4,250 and Walker2d from 738 to 1,345. And where a world only
takes, as most robot hands do, what is gained is now measured against what is usual there: before that no way could ever begin in 81 worlds.

*Living and learning no longer wait for each other*, since chapter 2936 (`--again 0`, the rule that two T4s have, and the default now) and wholly since chapter 3047, when the learners began to get one update as soon as
less than two lie before them. Here every stretch was learned from four times, and the life stood still for more than a third of every chapter until the learners had done. Now a stretch is learned from as often as the
machine allows while the mind lives. No trial of its own has decided this: it rests on the reading that one more pass brings nothing in new worlds, and the readings of the next push will show whether the signs hold. The
life lived 8,300 moments a minute before, 11,200 in chapters 2950 to 3040 and 14,100 in chapters 3075 to 3088.

*The law of the hand goes on moment by moment.* In worlds of numbers what a hand brings about is learned well within the visit, and half of it is lost on the way: rolled on number by number it tells .083 of what sets
copies apart 1 to 32 moments later, as it is handed on now .048, and the mind tells .042.
