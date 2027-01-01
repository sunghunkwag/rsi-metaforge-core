**Ready for two T4s.** `kaggle.ipynb` goes on from the newest checkpoint on the branch `liquid-mind/life` (chapter 4647); its first cell has the clicks.

# Now

**At rest.** Nothing runs since 2027-01-01. The work was ended by the word of the one who had given it; only the trial that was under way was still carried through (*Next*, 2.). The life stands at chapter 4647 (18,655
updates, 29.4 M moments, 66,332 visits), as it was saved at 22:30 UTC on 2026-12-31, and goes on from there whenever the command below is given.

**What it has come to in eight days.**

* In a world that the mind has never met a body needs 4,495 real moments, lived and tried together, until three quarters of the most that is brought there; with hands by chance and no mind it needs 8,213. So it finds its
  way for about half of what blind trying costs.
* What the mind has learned has not made a new world cheaper by more than the error, in none of three readings. The leap that the directive asks for has not begun, and nothing that was read points to it.
* What could be shown to be worth something for acting are the small laws that choose hands, try them out and hold what they have brought, 3,526 of 2,174,345 numbers. A newborn that is given nothing but these does as
  well as the mind of chapter 4344, in worlds never met and in the 48 where the life has been most often. Instinct, the upper levels and the library have added nothing to acting that could be shown, and seeing ahead has
  stood still over the last thousand updates that were read.
* Most of what got better did so because the program was changed from outside, one trial after the other. That the mind betters what betters it has not come about.

One command begins the life, or goes on exactly where the newest checkpoint stopped (from the root of the repository, Python 3.12 or 3.13):

```bash
python -m studies.liquid_mind
```

It needs `pip install torch numpy "envpool==1.3.0" "nle==1.3.0" rdkit cantera libroadrunner` and `apt-get install -y libopengl0 libgl1 libegl1 libglu1-mesa libosmesa6 libngspice0 gcc`. What is no game comes in with a
second command, before or while the mind lives (`pip install numcodecs pyarrow soundfile av`): weather, speech, a real robot arm, living cells, and what people wrote for machines.

```bash
python -m studies.liquid_mind.fetch --data runs/liquid_mind/data --room 3000
```

**When it lives** it is one mind in about 220 bodies in some twenty to thirty families of worlds at once, 2124 worlds and those it makes itself by letting two worlds share one body, on four CPU cores without a GPU. The
heart beats and all seven engines are coupled to it: the field, the law of learning, thought, goals of its own and dreams, skills that are called, the library, earlier selves in worlds with several players. Beside the
games it lives in the weather of the whole globe, among people reading aloud, in a real robot arm that others lead, in rooms where it makes music, in chemical reactors that it runs, in 575 living things that biologists
have written down and that it tends, and at one terminal with machines behind it: a fenced Python interpreter, the Metamath checker, a reader of molecules, a circuit simulator.

**Newest checkpoint.** Chapter 4647 on the branch `liquid-mind/life`, in parts; its README says how to put it together. Beside it lie the minds of chapters 3359, 3671, 3920 and 4344 without their lives, for what a new
world costs to be asked of them again. Everything that was read below was read of chapter 4344, some 430 updates before; of the newest nothing has been read. On the machine where it lives: `runs/liquid_mind/mind.pkl`,
and the one laid aside before it `mind.pkl.old`.

**Read on what was laid aside** (`aside.py`): stretches that the mind lived without learning and has never learned from, part a with 1,309 of them and 305 partings in 40 worlds of 27 families, part b with 1,308 and 330
in 38 worlds of 26 families. No change stays in the life unless two trials on such parts, or on lives that are lived twice side by side, have decided for it. The three numbers are the three levels, the lowest first; +-
is one standard error of the least sure of them, every world one witness. Both chapters are read with the mean of their latest weights; the mind of now has learned 640 updates more than that of the push before.

| | part | chapter 3920, the push before | chapter 4344, now |
|---|---|---|---|
| `hand` | a | .04 / .02 / .02 (+- .01) | .04 / .02 / .02 (+- .01) |
|  | b | .04 / .02 / .02 (+- .01) | .04 / .02 / .02 (+- .01) |
| `ranks` | a | .06 (+- .06) | .04 (+- .07) |
|  | b | .04 (+- .04) | .00 (+- .04) |
| `within` | a | .106 / .277 / .384 (+- .023) | .103 / .272 / .386 (+- .023) |
|  | b | .098 / .272 / .369 (+- .017) | .100 / .269 / .368 (+- .017) |
| `lasting` | a | .044 / .020 / .049 (+- .011) | .043 / .019 / .062 (+- .013) |
|  | b | .036 / .016 / .050 (+- .009) | .038 / .019 / .060 (+- .011) |
| `passed_on` | a | .028 / .004 / .034 (+- .007) | .026 / .004 / .048 (+- .006) |
|  | b | .027 / .006 / .045 (+- .006) | .030 / .008 / .061 (+- .007) |
| `far` | a | .17 / -.11 / -.18 (+- .03) | .17 / -.11 / -.18 (+- .03) |
|  | b | .18 / -.10 / -.17 (+- .03) | .18 / -.10 / -.17 (+- .03) |
| `rank` | a | 116 / 118 / 119 (+- 2) | 116 / 118 / 119 (+- 2) |
|  | b | 114 / 119 / 120 (+- 1) | 114 / 119 / 119 (+- 1) |

`hand` is how much of what sets copies of one body apart is foreseen from their hands, `ranks` whether ghosts foresee which hand leads to the better future, `within` what the connections of a visit spare one step ahead
(on the two upper levels mostly by remembering the last moments, so there it is no sign of learning), `lasting` what they spare at another time of the visit, `passed_on` what they spare a body beside it whose wires run
otherwise; these three are shares of what the slow weights leave unforeseen and rise when those foresee worse. `far` is how much of what changes is foreseen far ahead, against an oracle that knows the middle of what will
come; `rank` how many directions the latents fill. The other signs stand in `TRIALS.md`.

* Beside the push before, stretch by stretch: `hand` .000 / .000 / -.001 (.002) in part a and +.002 / -.001 / -.001 (.003) in part b, `ranks` -.027 (.053) and -.041 (.015), `within` -.003 / -.005 / +.002 (.005) and +.002
  / -.003 / -.001 (.006), `lasting` -.001 / -.001 / +.013 (.005) and +.002 / +.003 / +.010 (.006), `passed_on` -.002 / .000 / +.014 (.006) and +.002 / +.002 / +.016 (.007), `far` +.004 / +.004 / +.006 (.003) and +.002 /
  -.002 / +.006 (.004), `rank` -.1 / .0 / -.1 (.2) and +.1 / -.1 / -.3 (.2). What a visit teaches the top level grows from push to push, and it lasts and can be passed on: `lasting` there .044 | .049 | .062 and .040 |
  .050 | .060 in chapters 3671 | 3920 | 4344. The rest stands where it stood, and `ranks` has fallen twice: in these parts nobody has tried hands out, and the ghosts of now have learned to lean on what was tried.
* **What does grow from push to push is what the mind makes of what was tried.** In 104 other worlds, never learned from, where hands are tried out as they are in the life, `leans` stood at .189 | .238 | .263 and .207 |
  .327 | .367 in chapters 3671 | 3920 | 4344 (+.025 (.006) and +.040 (.010) beside the push before), `finds` at .115 | .175 | .191 and .143 | .213 | .226 (+.016 (.007) and +.014 (.009)), `foretells` at .162 | .260 | .305
  and .245 | .309 | .323 (+.045 (.024) and +.014 (.010)). It rises with the looks of a visit: `leans` after none to 3 | 4 to 7 | 8 to 11 | 12 looks and more .12 | .21 | .16 | .32 and .15 | .25 | .43 | .41, `foretells`
  .16 | .20 | .20 | .33 and .03 | .22 | .45 | .28. The sheet of a visit alone tells .15 | .23 | .25 | .38 and .05 | .21 | .45 | .32, so the mind has come close to it and is not ahead of it. The steps have become smaller,
  though more was learned between the last two chapters than between the two before.

**What stays**, each decided by two trials (`TRIALS.md` has all of it, and everything that is out):

* *Copies that stay one and look twice as often* (`stay`, `seldom` and `_try_out` in `life.py`, `futures` in `worlds.py`), since chapter 3831. Where the four copies of a pack are one body with joints, they stay together
  for the whole visit, and sixteen hands are tried from the one place every eight moments, where before each of four had tried eight from its own place every sixteen. In two lists of worlds, each lived twice with the
  same dice, whole visits bring +.296 (.067) and +.342 (.067) more a stretch, 52 of 70 and 49 of 72 worlds ahead, 18 and 14 behind; beside the best of the four lines of the life before +.090 (.050) over both. It tries
  out some 15 % more hands than before. A quarter of these packs go separate ways all the same, for only there it is seen what lasts.
* *A hand of buttons is a course* (`Courses` in `kinds.py`, `_kinds` and `_try_out` in `life.py`, `Sheet` in `habits.py`), since chapter 3786. It says which button is pressed in each of the sixteen moments; a held button
  is one kind of it among twenty-six, and the law that chooses among them goes on learning from every look. In two lists of worlds, each lived twice with the same dice, the best course lies +.474 (.080) and +.409 (.083)
  spreads above the best held button, lived from the very same place: ahead in 42 of 54 worlds and in 37 of 49, behind in 3 and in 3. Whole visits bring +.154 (.045) more a stretch in 106 worlds; looks that tell nothing
  fall from .79 to .72. It costs as many looks, hands and moments as before. It does not climb with the looks of a visit.
* *As long as copies are one, what each of them would try is lived* (`Pack.futures` in `worlds.py`), since chapter 3786. The engine had lived only what the first of them does. The best hand of all four copies then lies
  +.417 (.095) and +.309 (.050) spreads above the best of the first one's eight, in 61 and 69 worlds.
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
  most is taken up and carried through, and all of it teaches the habit. +.44 (.08) and +.49 (.08) spreads more of what a stretch brings than with habits alone; in the first two stretches +.71 (.13) and +.53 (.12). Since
  chapter 3831 nine of ten packs that play for points choose their hand so, where half of them had gone without as the yardstick; that share was set by hand and had no trial of its own.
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

**What a new world costs** (`unmet.py`), the sign of the leap, third reading. In 63 worlds that are kept from the life for good the real moments are counted, lived and tried together, until a body brings three quarters,
or half, of the most that is ever brought there in eight stretches: with the mind of now (chapter 4344), with that of 424 chapters before (3920), and with hands by chance and no mind, all three under the program of
today, in the same worlds with the same dice.

| | now | before | chance | now beside before | now beside chance |
|---|---|---|---|---|---|
| real moments until three quarters of the most that any of the three brought | 4,495 | 4,923 | 8,213 | -.13 (.16) doublings | -.87 (.15) |
| until half of it | 3,059 | 3,115 | 5,180 | -.03 (.17) | -.76 (.14) |
| what a moment brings, in spreads | | | | +.12 (.06) | +.66 (.07) |

For the first time the mind of now stands ahead of the one before, and it is less than the error; that it brings more in a moment is twice the error. At the readings before, the older mind had been even or a little ahead
(5,034 beside 4,531 for the mind of chapter 3359). Beside the mind of chapter 3359 the one of now stands at -.01 (.16) doublings. **A new world has not become cheaper by more than the error through what the mind has
learned. The leap has not begun.** With the program of today it hardly can: of every 33 real moments 32 are tries, however much the mind knows.

**What stays when trying stops** (`unmet.py`, `--until`), second reading: does trying only move the hand, or does it better what moves it? In 64 worlds never met a body tries hands out for four stretches and then no
more. Going on brings +.796 (.099) spreads more a stretch than never having tried; having stopped brings +.346 (.080). **The share that stays is .43 (.09); at the push before it was .33 (.08).** That is a rise within the
error. One part of it is that a body that never tries brings a little less with the mind of now than with the one before (-.09 (.07) spreads), and one that has stopped a little more (+.09 (.05)). What stays is what the
sheet holds, the sheet that all trying of the visit has written: in loops without a mind it alone keeps .3 to .5 of what trying brings. Instinct has no connections of its own in which a visit could write down what paid
where.

**What the mind is worth by itself**, in the same worlds, in spreads a stretch, read at the push before: its own hand, when nothing is ever tried out, stands +.21 (.08) beside hands by chance that try nothing either,
ahead in 36 worlds and behind in 28. Hands by chance that are tried out stand +.43 (.05) beside those, 60 ahead and 3 behind, and the mind that tries out +.54 (.08) beside these again. So blind trying is worth twice as
much as all that instinct knows of a new world, and most of what the mind adds it adds by trying better.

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

**Next.** Nothing is under way. What was added to the directive later on 2026-12-30 (`DIRECTIVE_ADDED.md`) had given the order; this is how far each of its steps has come. Search in what really comes finds far more than
the mind could; what is missing is the loop in which what came of the hands betters what makes the hands. `TRIALS.md` has all that was tried.

* *1. A hand of buttons is a course.* It stays, see above, and is in the life since chapter 3786.
* *2. The mind betters its own hands.* The first form of the cell that writes hands piece by piece is not ahead of the kinds in real engines, and hands made on a chart of the place are not either. For hands that are held
  for sixteen moments there is hardly any room left at one place: sixteen tries find eight to nine tenths of the best of a hundred. So the best hand does not climb with the looks of a visit, and in this form it cannot.
  Plans in pieces, habits, plans thought out beforehand, long tries that sway, gaits, moves that rise by themselves, hands that feel, whether they grow by an evolved law or are taught by thirty-two copies, and hands
  practised at home and remembered from visit to visit are even with the way of today, or too little ahead of it, in loops without a mind (`TRIALS.md`). What had been looked at last, that a body which is known goes
  through its plans in a law of motion practised at home before it tries any, went to a trial with the mind and is out: -.05 (.07) spreads a stretch in 48 worlds, for as many real moments as today. Four things were known
  for the form after it. All that the earlier looks of a visit can tell of a hand is used by now, so what betters the hands has to come from other visits. Seeing ahead has stood still for a thousand updates while what is
  made of tries has grown, so more of the same lessons will not do. And instinct is dead: a newborn that was given nothing but the small laws of the hand does as well as the mind of chapter 4344 in worlds never met
  (+.056 (.042) spreads a moment), and, with nothing tried out, in the 48 worlds in which the life has been most often (+.058 (.099) spreads a stretch, 22 ahead and 22 behind). And exact lessons do not wake it: taught
  again and again by the real worth of all hands tried in up to 270 other worlds it leans no better in a world it has not seen, and taught by a world itself, for which four to eight visits are enough, it leans better
  there but brings hardly more when it lives by itself (+.027 (.122) spreads a stretch). So one practised hand for all bodies with joints was built. Apart from the life, in the plain engines and at their own speed, small
  hands practise one body each, from nothing, by what their own moves bring; one small liquid net (594,121 numbers) learns from them to do the same in every body, and is told nothing of how a body is wired: it finds that
  from sums over what was tried out in the visit, and order, sign and unit make no difference to it. In a visit it takes the place of nothing. After every look copies go ahead, one with the hand that was found by trying
  and three with the practised one, all go on from the best, and tries become rarer as long as the practised hand does no worse. In loops without a mind, in the 22 bodies of its trial that have a teacher, it was +.123
  (.080) spreads a stretch ahead of today's way for .72 of the real moments, after 49,550 lessons. **Its trial with the mind: in the first of two lists +.071 (.047) spreads a stretch are left after the price of its real
  moments, 1.5 errors where more than two were asked, and without a price it is -.023 (.039). So it is out of the life, and the second list was not lived.** The bodies were drawn by lot and nothing of it was designed on
  them; they had practised beforehand and teach it too, and a body whose practice has found nothing counts as no difference. The net, its teachers, the scripts, what the trial said and the program with the hand in it lie
  on `liquid-mind/hand`.
* *3. What stays when trying stops.* Read at every push, see above. In loops without a mind, in 29 bodies with joints, the hand that the sheet likes best keeps .55 (.10) of what trying brings, and a hand that feels and
  was taught by all copies .30 (.08).
* Hope is left alone until something on recordings beats what came lately. What a new world costs is read at every push.

**Out since the push before**, a line each; everything that is out stands in `TRIALS.md`:

* *One practised hand for all bodies with joints*, taught by hands that practise at the engines' own speed, living ahead beside the tries: +.071 (.047) spreads a stretch left after the price of its real moments in the
  first list of its trial, 1.5 errors where more than two were asked; without a price -.023 (.039), for .75 of the real moments.
* *A body that is known thinks before it tries*, with a law of motion, two judges and a hand that it has practised at home: +.35 (.21) spreads a stretch for .38 of the tries in loops without a mind, -.052 (.068) in 48
  worlds of the trial with the mind, 12 ahead and 17 behind, for as many real moments as today. It helps where a body runs and harms where things are handled.
* *Tried hands that feel*, by a law that evolution has found, +.21 to +.30 (.16) and -.00 to +.12 (.14) spreads beside today's way in two lists of bodies it had not seen, and *one hand in the middle that all copies
  teach*, +.32 (.23) and -.10 (.07): loops without a mind, neither was brought to a trial.
* *Plans that change on the way, kept and bettered*, *a habit that sees the place and its own last moves*, *plans thought out before they are tried*: even with the life of today in loops without a mind (+.02 (.12) to
  +.10 (.08) spreads), so none was brought to a trial.
* *A memory of bodies as a hand*, practised at home at the engine's own speed, carried from visit to visit, its wires found again by the mind itself: +.25 (.17) spreads a stretch beside today's way in nine bodies with a
  first form, -.05 (.18) in eleven of 24 drawn by lot. *A hand that learns from nothing within one visit*: -.63 (.16), behind in all ten bodies. Loops without a mind; neither was brought to a trial.

**Known and not mended** in the program of this branch:

* When copies of a body that had parted come together again on another one than the first, the engine lives at the next look the hands of that one where it should live those of the first, so that eight of the hands tell
  nothing (`Pack.futures` and `Pack.gather` in `worlds.py`). It is mended in the program on `liquid-mind/hand`.
* The life has come to learn seldom: some 290 updates in 200 chapters since about chapter 3200, where there were 1,064 in the first three thousand. Trying hands out has taken the time, and nobody has decided it.
* At the terminal (`machines.py`) the law of the hand that came in at chapter 3389 foresees less of what hands bring about than the one before it (`told` from above .20 to .10 and less).
