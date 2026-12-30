**Ready for two T4s.** `kaggle.ipynb` goes on from the newest checkpoint on the branch `liquid-mind/life` (chapter 3671); its first cell has the clicks.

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

**Newest checkpoint.** Chapter 3671 on the branch `liquid-mind/life`, in parts; its README says how to put it together. It is the first one that is told what was tried. Its readings come with the next push; the table
below is that of chapter 3504. Beside it lie minds of earlier chapters without their lives, for what a new world costs to be asked of them again. On the machine where it lives: `runs/liquid_mind/mind.pkl`, and the one
laid aside before it `mind.pkl.old`.

**Read on what was laid aside** (`aside.py`): stretches that the mind lived without learning and has never learned from, part a with 1,222 of them and 420 partings in 42 worlds of 26 families, part b with 1,288 and 343
in 43 worlds of 28 families. No change stays in the life unless two trials on such parts, or on lives that are lived twice side by side, have decided for it. The three numbers are the three levels, the lowest first; +-
is one standard error of the least sure of them, every world one witness. Chapter 1202 is read with its newest weights, the others with the mean of their latest; the mind of now has learned 157 updates more than that of
the push before.

| | part | chapter 1202 | chapter 3389, the push before | chapter 3504, now |
|---|---|---|---|---|
| `hand` | a | .08 / .07 / .07 (+- .05) | .12 / .06 / .05 (+- .03) | .11 / .06 / .05 (+- .03) |
|  | b | .15 / .13 / .12 (+- .08) | .11 / .06 / .04 (+- .03) | .11 / .05 / .04 (+- .03) |
| `ranks` | a | -.01 (+- .03) | .05 (+- .04) | .05 (+- .05) |
|  | b | .08 (+- .02) | .04 (+- .06) | .05 (+- .05) |
| `within` | a | .044 / .046 / .039 (+- .011) | .108 / .269 / .353 (+- .020) | .108 / .268 / .364 (+- .020) |
|  | b | .036 / .040 / .034 (+- .005) | .102 / .261 / .346 (+- .019) | .101 / .258 / .353 (+- .020) |
| `lasting` | a | .030 / .017 / .015 (+- .009) | .061 / .046 / .053 (+- .013) | .061 / .045 / .059 (+- .014) |
|  | b | .020 / .009 / .007 (+- .003) | .055 / .045 / .049 (+- .014) | .054 / .040 / .049 (+- .013) |
| `passed_on` | a | .022 / .014 / .010 (+- .008) | .033 / .005 / .023 (+- .009) | .032 / .005 / .028 (+- .009) |
|  | b | .008 / .002 / .001 (+- .002) | .027 / .007 / .020 (+- .005) | .026 / .006 / .023 (+- .005) |
| `far` | a | -.03 / -.32 / -.39 (+- .10) | .15 / -.14 / -.24 (+- .05) | .15 / -.13 / -.19 (+- .03) |
|  | b | .12 / -.17 / -.24 (+- .05) | .17 / -.13 / -.30 (+- .07) | .17 / -.11 / -.22 (+- .04) |
| `rank` | a | 75 / 86 / 99 (+- 9) | 111 / 117 / 120 (+- 2) | 111 / 117 / 120 (+- 2) |
|  | b | 84 / 98 / 105 (+- 6) | 111 / 117 / 120 (+- 3) | 111 / 117 / 120 (+- 3) |

`hand` is how much of what sets copies of one body apart is foreseen from their hands, `ranks` whether ghosts foresee which hand leads to the better future, `within` what the connections of a visit spare one step ahead
(on the two upper levels mostly by remembering the last moments, so there it is no sign of learning), `lasting` what they spare at another time of the visit, `passed_on` what they spare a body beside it whose wires run
otherwise; these three are shares of what the slow weights leave unforeseen and rise when those foresee worse. `far` is how much of what changes is foreseen far ahead, against an oracle that knows the middle of what will
come; `rank` how many directions the latents fill. The other signs stand in `TRIALS.md`.

* Beside the push before, stretch by stretch: `hand` -.002 / .000 / .000 (.001) in part a and -.005 / -.001 / .000 (.003) in part b, `ranks` +.004 (.016) and +.007 (.011), `within` .000 / .000 / +.010 (.003) and -.001 /
  -.003 / +.007 (.004), `lasting` -.001 / -.001 / +.006 (.003) and -.001 / -.005 / .000 (.002), `passed_on` -.001 / .000 / +.005 (.002) and -.001 / -.001 / +.003 (.001), `far` +.003 / .014 / .046 (.029) and +.003 / .019
  / .077 (.055), `rank` +.1 / .2 / .0 and +.3 / .1 / -.3. That is little and not nothing. Ahead by more than twice their errors are the shares of the top level in part a, and in both parts `passed_on` of the top level
  and `far` of the two lower ones; there the slow weights alone foresee a little more than before (`alone` +.002 / .012 / .039 (.026) and +.003 / .022 / .059 (.043)). Behind are `hand` of the lowest level in part a, and
  in part b `lasting` of the middle level and `passed_on` of the two lower ones.
* At chapter 3359 `hand` stood at .16 / .08 / .07 and .21 / .10 / .08. It is the new law of the hand that lowers it here, and not the weights. Both parts were lived before hands were tried out, and there the law believes
  itself too much at the terminal, where nothing that a key does adds up; in worlds that can be split it tells more than the old one there too. Going back to the older belief won `told` +.24 / .21 / .19 (.11) in a first
  look and +.01 / .00 / -.01 (.01) in a second one, so it is out.
* In 104 other worlds, never learned from, where hands are tried out as they are in the life now: `told` .125 / .115 / .113 and .124 / .115 / .114, `hand` .065 / .041 / .035 and .054 / .033 / .028, `within` .106 / .373 /
  .409 and .113 / .365 / .388, `lasting` .052 / .064 / .072 and .064 / .076 / .077, `passed_on` .036 / -.013 / .030 and .026 / -.018 / .033, `rank` 108 / 117 / 120 twice. Since the push before `told` and `hand` have not
  moved there; `within` of the top level rose by .011 (.005) and .005 (.002), and hope tells less of what comes: `foretells` fell from .060 to .040 (-.020 (.008)) and from .035 to .025 (-.010 (.015)).
* What a visit teaches is near the most that connections can spare with this eye (.06 to .09 of `lasting`). What a hand finds out in one stroke within the visit, its code and its habits, has brought far more than
  anything the slow weights were taught in the same time. And what is found does not get lost any more: see the way back, below.

**What stays**, each decided by two trials (`TRIALS.md` has all of it, and everything that is out):

* *The mind learns which hands are worth trying* (`kinds.py`, `kind_*` in `mind.py`, `Learner.kinds`), since chapter 3672. The eight hands of a look were a rule written by hand; now a law of the slow weights takes them
  out of twenty-one kinds, one after the other, each for what it may add to those taken before it, and it goes on learning from every look. In two lists of worlds the life had never met, each lived twice with the same
  dice, its best hand lies +.316 (.049) and +.226 (.046) spreads above the best of the eight by hand, lived from the very same place: ahead in 41 of 50 worlds and in 38 of 45. Whole visits bring +.210 (.084) and +.137
  (.086) more. One look in ten still goes by the old rule, as the yardstick and as the way back.
* *The mind is told what was tried* (`Sheet` in `habits.py`, `paid_*` and `sheet_*` in `mind.py`, `looks.py`), since chapter 3591. What hands have brought whenever they were tried out in this visit is held by a sheet of
  connections of a body's own, changed at every look by a law that was learned over many worlds. The running code of every finger says it, and instinct and the gain on the way learn from nothing but the next tried hands
  what to make of it. In two times 52 worlds that neither copy had met: `leans` from .125 to .333 and from .147 to .257, `finds` +.161 (.036) and +.127 (.031), `foretells` from .033 to .312 and from -.001 to .251. Both
  rise with what a visit has shown: `leans` after none to 3 | 4 to 7 | 8 to 11 | 12 looks and more .13 | .26 | .42 | .36 and .11 | .16 | .20 | .30. That is learning to learn from trying.
* *The law of the hand learns from nothing but what sets hands apart* (`Grasp` in `grasp.py`, `_taught` in `life.py`), since chapter 3389. Hands that are tried out from the same moment on, and copies that part,
  differ in nothing but their hands; and whatever a sight gives as a whole counts beside its pieces. In two times 52 worlds that neither copy had met: `told` +.044 / .042 / .042 (.014) and +.045 / .044 / .042
  (.014), `found` +.053 / .051 / .051 (.017) and +.054 / .052 / .050 (.017), `hand` from .034 / .023 / .019 to .052 / .034 / .030 and from .045 / .027 / .023 to .061 / .039 / .035, `rank` +2.9 / 2.8 / 2.9 (.9) and
  +3.0 / 3.0 / 2.2 (.6). In worlds of pictures, where the hand had been as good as dead since the beginning, `hand` has doubled and is still little: .028 / .015 / .013 and .033 / .018 / .017.
* *All that was tried teaches it* (`_taught` in `life.py`): every moment of all eight tried hands, and not only of the one that is carried through. Before the law above, in two times 52 worlds: `told` +.036 / .033 /
  .030 (.011) and +.036 / .038 / .038 (.011), `hand` from .016 / .009 / .007 to .025 / .013 / .013 and from .015 / .009 / .007 to .025 / .019 / .015.
* *Hands are tried out for real* (`_try_out` in `life.py`). Every sixteen moments copies of the whole world that nobody watches live each of the eight hands a body thinks of for sixteen moments. The one that has brought
  most is taken up and carried through, and all of it teaches the habit. +.44 (.08) and +.49 (.08) spreads more of what a stretch brings than with habits alone; in the first two stretches +.71 (.13) and +.53 (.12). Half
  of the packs go without.
* *Habits* (`habits.py`): what a hand has brought when the copies of a body parted leads the hand at the next choice. +.18 (.08) and +.17 (.07) spreads more of what a stretch brings; where a habit comes to be +.38 (.13)
  and +.32 (.12). Since chapter 3591 only where hands cannot be tried out; elsewhere the sheet has taken their place, which tells more: +.026 (.012) and +.056 (.013) of what the next look brings, in two halves of 156
  worlds.
* *Seeing through the hand* (`grasp.py`): whatever answers to the same fingers counts as one, wherever it lies and however it is painted. `told` +.05 / .06 / .07 (.02) twice, `found` +.08 / .09 / .10 (.03) twice.
* *The slow weights are slow beside a visit* (`PACES` in `push.py`): before, what a visit had taught was dead before it ended. `lasting` +.05 / .08 / .06 and +.07 / .13 / .11 (.02).
* *What every finger brings about is found out number by number* (`find_out`), *what others have learned with other wires is believed as far as it has held for others* (`trust`), *what copies have found out goes on with
  all of them* (`follow`), *the word of a finger has no part in the straight way of the hand* (`straight`), and *the slope of an encoder is that of what it really does* (`Projector`).

**Worlds can be split while they live** (`forks.py`, `forkall.c`). Every engine has a process of its own, and where the futures of one life part, that process is split with all its threads, in 1 to 20 thousandths of a
second. When they come together, the others are let go. That is what trying hands out for real rests on: bodies search in what really comes, and their copies have the dice of the world with them. So what a stretch brings
since chapter 2774 (MetaWorld Push 29.9 and not 1.7, CoffeeButton 315 and not 90, LaserGates 147 and not 17) is what a body gets that can look, and not how able its instinct is. An engine that breaks down takes nothing
with it but its own worlds. Doom, NetHack and the worlds of this package are not split.

**What it stands on.** The field has places, and at each lies what was not foreseen there, what the world gave there and took, and notes in a code that nobody has chosen (`places.py`, `notes.py`). Ghosts run ahead before
a hand moves, one for each of eight chances, and the one that gets to the best place moves it (`ahead.py`); real forks of one life, in which several copies of a body do different things and then go on from the best,
teach them, foresight, skill, hope and habits. A goal is no place but a change that one ghost has brought about and the others have not, and it lies farther each time it is reached. Thought walks through its memory,
settles whole courses (`course.py`) and invents skills. The law of learning is taught at a distance: what a body has learned by the end of one stretch is tried at another time of the visit and by another visitor of the
same world. Dreams cross two unrelated worlds. The library answers sheet by sheet.

**Two T4s.** `kaggle.ipynb` fetches this branch and the newest checkpoint (from its own last session, if that was added as an input), lives until shortly before the session ends, and saves; beside the whole checkpoint it
leaves a smaller copy in parts, `home`, that can be put on `liquid-mind/life` as it is. It has never run on Kaggle. Here all its cells have run on the CPU, and living, learning and saving go through on a stand-in for a
second device that stops wherever two devices meet; how fast real T4s are, nobody has measured. There the mind has up to 384 bodies and learns from 64 stretches at once on each GPU. Once it lives there, that is the life;
what goes on here serves to try changes.

*The way back to where the mind has been farthest* is the one loop in which a visit begins where an earlier one ended. 985 ways are kept, 513 of them with gains, and none is forgotten on which something was gained; long
ones are gone through outside the rounds, so that nobody sits and waits meanwhile. Coins inside the life have decided, each the other's trial: on a way with gains all bodies play and try hands out for real (stays, ahead
twice); letting go at the very end, staying as long as the way becomes longer, and going along the same way again and again are out. One coin goes on: when the life in which a pack was led is over in all of its copies,
it returns within its visit, in the same clothes, to the farthest point. That was ahead in its first trial, farther after .37 and .18 of the goings (+.19 (.07)).

*Scouts go ahead of the mind* (`scouts.py`, `--scouts 2`). Processes of their own, for which nobody waits, go along a way or begin whole lives anew, live courses of moves in real futures at the speed of the engine, keep
a map of the places they have seen, and bring home ways that lead farther, a minute at a time. Of 81 such minutes 44 have brought more: MetaWorld HandInsert went from 3.8 to 4,351, StickPush from 17 to 1,406, Alien from
530 to 5,000, NetHackEat with the whole keyboard from 951 to 1,578. One that stayed 44 minutes in Montezuma's Revenge took the first key, opened the door of the first room and came to 500 points, where the mind had never
had any; another came to 11 in Craftax-Classic. The mind is led along the end of such a way and goes on by itself. That is blind search and no skill of the mind, and every way tells whether a scout had a hand in it.
Pieces of what has paid in worlds with the same hands are tried by half of the spells, the other half's trial: 17 of 36 brought more, and 27 of 45 without. Since chapter 3389, a minute each: DrawerClose 4,830, Reach
4,739, WindowOpen 3,670, Push 3,501, MrDo 20,850, ChopperCommand 4,100, Humanoid 831, Breakout 46.
* Since chapter 3729 a coin decides whenever a scout is sent: one half goes by the rule written by hand, the other by a law found anew every time in the scouts' own diary (`forage.py`), which says where to go, how to
  begin there and when to leave. Each half is the other's trial; what counts is what they find in a second.

**Next.** What was added to the directive on 2026-12-30 (`DIRECTIVE_ADDED.md`) gives the order. Search in what really comes finds far more than the mind could; what is missing is the loop in which that makes the mind
search and learn better in worlds it has never met. `TRIALS.md` has all that was tried.

* *1. The mind is told what was tried*: decided, see above. Where, when and in what rhythm a hand was tried adds nothing to that so far, nor does anything general about hands that was learned in other worlds.
* *2. Sleep that the mind finds for itself*: tried twice and out, the gates are open again. A time without input, a gate on every line of connections, and cuts tried out on remembered looks as hands are tried out in the
  world: +.031 (.014) in 83 worlds, -.004 (.017) in 64 others. Both times another time in the same world was foreseen better by 3 %, the next moment worse by 2 %, and what the hand does was told less; the cell never
  learned to propose a cut that was better than its other tries.
* *3. From the hand that writes the program to the mind's*: the first piece is decided, see above. What scouts try in a world needs no law, and paces of the slow weights that find themselves are out, see below. Where
  scouts go, how they begin and when they leave is on trial in the life. Next the mind is to make the hands itself that are tried out, joint by joint, and not only to choose among twenty-one kinds.
* *The sign of the leap* (`unmet.py`), at every push from the next one on: what a new world costs. 64 worlds are kept from the life for good (`unmet.txt`), and in them the real moments are counted, lived and tried
  together, until a body brings three quarters of the most it comes to bring: with the mind of now, with that of 500 chapters before, and with hands by chance.
* *Hope is to be mended.* It is as loud as the gain on the way and tells next to nothing of what comes.

**Out since the push before**, a line each:

* *Sleep that the mind finds for itself*: +.031 (.014) of what is told of hands and foreseen, in 83 worlds, -.004 (.017) in 64 others.
* *Paces of the slow weights that find themselves*: +.002 (.005) of the same in 83 worlds; the next moment is foreseen worse by 1.1 % (.2). What the memory asks for is not what a new world asks for.
* *A law of what scouts try in a world*: +.006 (.044) spreads of gain and +.075 (.036) of new places beside chance, in 48 worlds without the mind; +.1 had been asked for.
* *Pieces of known ways among the hands of a new visit*: +.169 (.082) spreads of what a stretch brings in 45 worlds, -.071 (.086) in 46 others.
* *More hands and longer courses where an engine is quick*: +.045 (.104) spreads of what a stretch brings in 33 worlds, from the third stretch on -.066 (.140).
* *A scout's map by the body*: +.210 (.113) in the logarithm of the best, 44 pairs of equal time.
* *The mind finds itself by forks*: `told` +.022 (.014) and `hand` -.005 (.002) in eight worlds of pictures; no trial was run.
* *The older belief of the hand's law where hands are never tried out*: `told` +.241 / .206 / .193 (.112) in 27 packs, +.008 / -.004 / -.005 (.011) in 64 others.
