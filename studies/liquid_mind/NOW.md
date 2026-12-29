**Ready for two T4s.** `kaggle.ipynb` goes on from the newest checkpoint on the branch `liquid-mind/life` (chapter 3389); its first cell has the clicks.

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
is one standard error of the least sure of them, every world one witness. Chapter 1202 is read with its newest weights, the others with the mean of their latest; the mind of now has learned 956 updates more than that of
the push before.

| | part | chapter 1202 | chapter 2936, the push before | chapter 3359, now |
|---|---|---|---|---|
| `hand` | a | .08 / .07 / .07 (+- .05) | .15 / .08 / .06 (+- .05) | .16 / .08 / .07 (+- .05) |
|  | b | .15 / .13 / .12 (+- .08) | .20 / .09 / .07 (+- .07) | .21 / .10 / .08 (+- .07) |
| `ranks` | a | -.01 (+- .03) | .09 (+- .04) | .06 (+- .03) |
|  | b | .08 (+- .02) | .04 (+- .04) | .03 (+- .04) |
| `within` | a | .044 / .046 / .039 (+- .011) | .106 / .256 / .321 (+- .020) | .105 / .268 / .395 (+- .020) |
|  | b | .036 / .040 / .034 (+- .005) | .100 / .245 / .308 (+- .021) | .099 / .253 / .381 (+- .020) |
| `lasting` | a | .030 / .017 / .015 (+- .009) | .059 / .053 / .052 (+- .014) | .060 / .054 / .085 (+- .016) |
|  | b | .020 / .009 / .007 (+- .003) | .049 / .048 / .052 (+- .014) | .055 / .049 / .081 (+- .015) |
| `passed_on` | a | .022 / .014 / .010 (+- .008) | .027 / .008 / .018 (+- .010) | .029 / .007 / .050 (+- .010) |
|  | b | .008 / .002 / .001 (+- .002) | .020 / .008 / .017 (+- .003) | .026 / .007 / .046 (+- .007) |
| `far` | a | -.03 / -.32 / -.39 (+- .10) | .15 / -.12 / -.17 (+- .03) | .15 / -.12 / -.16 (+- .02) |
|  | b | .12 / -.17 / -.24 (+- .05) | .18 / -.09 / -.16 (+- .04) | .19 / -.08 / -.16 (+- .04) |
| `rank` | a | 75 / 86 / 99 (+- 9) | 104 / 112 / 117 (+- 3) | 105 / 113 / 117 (+- 3) |
|  | b | 84 / 98 / 105 (+- 6) | 102 / 111 / 116 (+- 6) | 102 / 112 / 116 (+- 6) |

`hand` is how much of what sets copies of one body apart is foreseen from their hands, `ranks` whether ghosts foresee which hand leads to the better future, `within` what the connections of a visit spare one step ahead,
`lasting` what they spare at another time of the visit, `passed_on` what they spare a body beside it whose wires run otherwise; these three are shares of what the slow weights leave unforeseen and rise when those foresee
worse. `far` is how much of what changes is foreseen far ahead, against an oracle that knows the middle of what will come; `rank` how many directions the latents fill. The other signs stand in `TRIALS.md`.

* Beside the push before, stretch by stretch: `hand` +.006 / .006 / .002 (.006 / .006 / .003) in part a and +.015 / .009 / .002 (.007 / .003 / .001) in part b, `ranks` -.029 (.034) and -.015 (.026), `far` +.005 / .005 /
  .005 (.005 / .006 / .004) and +.002 / .003 / .008 (.004 / .004 / .004), `rank` +.9 / 1.1 / -.3 (.8 / .9 / .6) and -.1 / .6 / .0 (.5 / .4 / .4).
* At the top the connections of a visit spare more than before: `within` +.075 and +.073 (.004), `lasting` +.033 (.006) and +.028 (.003), `passed_on` +.032 (.005) and +.030 (.004). That is no gain. The slow weights alone
  foresee the top level worse by .163 (.016) and .154 (.013) of what changes there, and with the connections it stands where it stood (-.001 (.002) and -.004 (.003)): the slow weights lean on what every body finds again
  within some ten moments of a visit.
* As the life has it, the connections made by the weights of a hundred updates before: `hand` .150 / .079 / .068 and .205 / .100 / .080, `ranks` .07 and .02, `within` .108 / .264 / .439 and .104 / .254 / .430, `lasting`
  .053 / .016 / .049 and .051 / .023 / .061, `passed_on` .029 / .002 / .070 and .024 / .004 / .063.
* Since chapter 2936 a stretch is learned from only as often as the machine allows while the mind lives, and the signs hold. Behind, as the life has it, are `lasting` on the middle level, by .023 (.007) and .014 (.004),
  and what the two upper levels foresee with their connections, by .006 to .011 (.004).
* What a visit teaches is near the most that connections can spare with this eye (.06 to .09 of `lasting`). What a hand finds out in one stroke within the visit, its code and its habits, has brought far more than
  anything the slow weights were taught in the same time. And what is found does not get lost any more: see the way back, below.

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

*The way back to where the mind has been farthest* is the one loop in which a visit begins where an earlier one ended. 939 ways are kept, 495 of them with gains, and none is forgotten on which something was gained; long
ones are gone through outside the rounds, so that nobody sits and waits meanwhile. Coins inside the life have decided, each the other's trial: on a way with gains all bodies play and try hands out for real (stays, ahead
twice); letting go at the very end, staying as long as the way becomes longer, and going along the same way again and again are out. One coin goes on: when the life in which a pack was led is over in all of its copies,
it returns within its visit, in the same clothes, to the farthest point. That was ahead in its first trial, farther after .37 and .18 of the goings (+.19 (.07)).

*Scouts go ahead of the mind* (`scouts.py`, `--scouts 2`). Processes of their own, for which nobody waits, go along a way or begin whole lives anew, live courses of moves in real futures at the speed of the engine, keep
a map of the places they have seen, and bring home ways that lead farther, a minute at a time. Of 81 such minutes 44 have brought more: MetaWorld HandInsert went from 3.8 to 4,351, StickPush from 17 to 1,406, Alien from
530 to 5,000, NetHackEat with the whole keyboard from 951 to 1,578. One that stayed 44 minutes in Montezuma's Revenge took the first key, opened the door of the first room and came to 500 points, where the mind had never
had any; another came to 11 in Craftax-Classic. The mind is led along the end of such a way and goes on by itself. That is blind search and no skill of the mind, and every way tells whether a scout had a hand in it.
Pieces of what has paid in worlds with the same hands are tried by half of the spells, the other half's trial: 17 of 36 brought more, and 27 of 45 without.

**Next.** The life has gone on from chapter 3389, the newest that is pushed. `TRIALS.md` has all that was tried.

* *The hand in worlds of pictures, first form: out.* There `hand` is about 0. A law learned from nothing but what sets eight hands apart that began at the same moment, which also reads 45 smooth sums over the whole
  picture, told .15 (.02) of what the next eight hands would do differently where the law of today tells -.02 (.04), on recordings of 22 worlds of pictures. In the mind it brought nothing: two copies learned 200 updates
  from the same stretches, one with each law, and were read in 52 worlds that neither had met: `told` +.001 / -.000 / -.001 (.009 / .008 / .008), `found` -.002 / -.003 / -.003 (.010 / .009 / .009), `hand` -.001 / -.000 /
  -.001 (.002). It failed the first trial, so no second one was run.
* *Why it was too weak*, on the same recordings: what it foretold went the right way but was far too small, and it believed itself by half where it could have been believed almost wholly. The next law finds out within
  the visit how much must be seen of a finger before it counts, believes itself as far as its forecasts have come true, and is taught by copies that part while they live as well as by hands that were tried out. It comes
  to its first trial next.
* *More hands.* In a loop without a mind 24 tried hands bring more than eight in 13 of 14 worlds, and hands that are held three times as long are far ahead where something has to be reached. Next, where an engine is
  quick.
