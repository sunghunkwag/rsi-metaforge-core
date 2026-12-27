**Ready for two T4s.** `kaggle.ipynb` goes on from the newest checkpoint on the branch `liquid-mind/life` (chapter 1988); its first cell has the clicks.

# Now

One command begins the life, or goes on exactly where the newest checkpoint stopped (from the root of the repository, Python 3.12 or 3.13):

```bash
python -m studies.liquid_mind
```

It needs `pip install torch numpy "envpool==1.3.0" "nle==1.3.0" rdkit cantera libroadrunner` and `apt-get install -y libopengl0 libgl1 libegl1 libglu1-mesa libosmesa6 libngspice0`.

What is no game comes in with a second command, before or while the mind lives (`pip install numcodecs pyarrow soundfile av`): weather, speech, a real robot arm, living cells, and what people wrote for machines.

```bash
python -m studies.liquid_mind.fetch --data runs/liquid_mind/data --room 3000
```

**Running.** One mind in about 220 bodies in some twenty to thirty families of worlds at once, 2124 worlds and those it makes itself by letting two worlds share one body, on four CPU cores without a GPU. The heart beats and all
seven engines are coupled to it: the field, the law of learning, thought, goals of its own and dreams, skills that are called, the library, earlier selves in worlds with several players. Beside the games it
lives in the weather of the whole globe, among people reading aloud, in a real robot arm that others lead, in rooms where it makes music, in chemical reactors that it runs, in 575 living things that biologists
have written down and that it tends, and at one terminal with machines behind it: a fenced Python interpreter, the Metamath checker, a reader of molecules, a circuit simulator.

**Read on what was laid aside.** Since the second addition to the directive no change stays in the life unless a trial decides for it, on stretches the mind has never learned from (`aside.py`). They were lived without
learning at chapter 1377: part a holds 1,222 stretches with 420 partings in 42 worlds of 26 families, part b 1,288 with 343 in 43 worlds of 28 families, and the two have no world in common. Every checkpoint goes through
all of them from the first moment with its own weights, 1202 with its newest, the others with the mean of their latest, which tells the same with less chance in it. The three numbers are the three levels, the lowest first;
+- is one standard error of the least sure of them, every world one witness.

| | part | chapter 1202 | chapter 1765, the push before | chapter 1979, now |
|---|---|---|---|---|
| `same` | a | .04 / .04 / .03 (+- .01) | .15 / .10 / .06 (+- .02) | .14 / .10 / .06 (+- .02) |
|  | b | .04 / .03 / .02 (+- .01) | .18 / .10 / .07 (+- .04) | .19 / .10 / .07 (+- .04) |
| `told` | a | .00 / .00 / .00 (+- .01) | .07 / .04 / .04 (+- .03) | .12 / .10 / .10 (+- .03) |
|  | b | .01 / .01 / .01 (+- .01) | .08 / .05 / .05 (+- .04) | .13 / .11 / .11 (+- .04) |
| `found` | a | .01 / .00 / .00 (+- .01) | .09 / .05 / .04 (+- .04) | .16 / .13 / .14 (+- .04) |
|  | b | .02 / .01 / .01 (+- .01) | .09 / .07 / .07 (+- .04) | .17 / .14 / .14 (+- .05) |
| `hand` | a | .08 / .07 / .07 (+- .05) | .12 / .07 / .06 (+- .06) | .15 / .10 / .08 (+- .07) |
|  | b | .15 / .13 / .12 (+- .08) | .24 / .13 / .10 (+- .09) | .28 / .16 / .12 (+- .09) |
| `ranks` | a | -.01 (+- .03) | -.01 (+- .02) | -.01 (+- .03) |
|  | b | .08 (+- .02) | .00 (+- .04) | -.01 (+- .03) |
| `within` | a | .044 / .046 / .039 (+- .011) | .128 / .293 / .307 (+- .018) | .116 / .282 / .275 (+- .018) |
|  | b | .036 / .040 / .034 (+- .005) | .124 / .293 / .301 (+- .020) | .106 / .282 / .282 (+- .030) |
| `lasting` | a | .030 / .017 / .015 (+- .009) | .062 / .077 / .079 (+- .014) | .056 / .060 / .046 (+- .012) |
|  | b | .020 / .009 / .007 (+- .003) | .065 / .068 / .077 (+- .017) | .051 / .066 / .062 (+- .020) |
| `passed_on` | a | .022 / .014 / .010 (+- .008) | .033 / .017 / .014 (+- .008) | .029 / .018 / .010 (+- .014) |
|  | b | .008 / .002 / .001 (+- .002) | .025 / .021 / .020 (+- .006) | .015 / .022 / .015 (+- .007) |
| `passed_back` | a | .012 / .008 / .005 (+- .004) | .029 / .020 / .018 (+- .006) | .020 / .017 / .012 (+- .007) |
|  | b | .010 / .003 / .002 (+- .002) | .028 / .022 / .022 (+- .004) | .014 / .018 / .015 (+- .004) |
| `alone` | a | .32 / .09 / -.08 (+- .06) | .27 / -.07 / -.20 (+- .03) | .30 / -.05 / -.15 (+- .03) |
|  | b | .40 / .13 / .02 (+- .03) | .34 / -.04 / -.16 (+- .04) | .37 / -.02 / -.15 (+- .06) |
| `taught` | a | .35 / .13 / -.04 (+- .05) | .37 / .24 / .17 (+- .03) | .38 / .24 / .16 (+- .03) |
|  | b | .43 / .17 / .05 (+- .03) | .42 / .26 / .19 (+- .04) | .43 / .27 / .17 (+- .04) |
| `far` | a | -.03 / -.32 / -.39 (+- .10) | .12 / -.18 / -.22 (+- .04) | .12 / -.17 / -.21 (+- .03) |
|  | b | .12 / -.17 / -.24 (+- .05) | .17 / -.14 / -.23 (+- .05) | .19 / -.11 / -.22 (+- .05) |
| `rank` | a | 75 / 86 / 99 (+- 9) | 92 / 94 / 96 (+- 3) | 99 / 101 / 109 (+- 3) |
|  | b | 84 / 98 / 105 (+- 6) | 89 / 93 / 94 (+- 6) | 93 / 100 / 108 (+- 7) |

`same` is how far what a finger brings about at one time goes with what it brings about at another: 1 for quite the same, 0 for chance (the log of the life gives another number under this name, which counts chance as
well). `lasting` is what a body's connections spare it at another time of the visit, `passed_on` what they spare a body beside it whose wires run otherwise, `passed_back` whoever comes to the same world after it. `alone`
is how much of all that the latents do from one step to the next the slow weights foresee by themselves, `taught` the same with what the visit has taught: 1 for all of it, 0 for somebody who always said the mean of the
stretch.

* **What has moved since the push before: the hand.** Both parts together `hand` +.029 / .027 / .019 (+- .009 / .006 / .007), `told` +.05 / .06 / .06 (.02), `found` +.08 / .08 / .09 (.02). It comes from seeing through
  the hand (below), which both trials have decided for, and from nothing else: read on a at chapter 1979 before it, these signs stood about where they stood at 1765. (What is read as now is the checkpoint of chapter 1979
  with the 200 updates that the copy with this change had learned in its first trial; the life goes on with them.) `ranks` -.005 (.021) still tells nothing.
* **`within`, `lasting` and `passed_on` say less than they seem to.** They are shares of what the slow weights leave unforeseen, so they rise when these foresee worse and fall when these foresee better. That is what
  happened since the push before: `within` -.015 / -.011 / -.026 (.004 / .004 / .009), `lasting` -.010 / -.010 / -.024 (.003 / .006 / .009), `passed_on` -.007 / +.001 / -.004 (.005 / .004 / .005), while `alone` rose by
  .029 / .021 / .044 (.013) on a and .029 / .024 / .007 (.005 / .012 / .044) on b, and `taught` by .017 / .003 / -.007 (.009 / .006 / .006) and .014 / .006 / -.018 (.005 / .005 / .013). So `alone` and `taught` stand in
  the table from now on, and a trial is judged by them as well.
* **In these absolute terms** the mind has come far from chapter 1202 to 1619, and then stood still on the upper two levels: with what a visit has taught the uppermost foresaw -.04 of what it does at chapter 1202, .17 at
  1619 and .16 to .17 ever since. And there the slow weights by themselves foresee less than at chapter 1202 (.09 / -.08 then, -.05 / -.15 now): what is foreseen beyond that, every visit has to find out for itself again.
* **Chance is larger than the standard error says, and why.** That error counts how worlds differ, not how two learnings differ. In about one of two copies the running numbers by which the eye of the upper levels evens
  out what it shows jump once within 200 updates (their spread grows to three times what it was). That alone makes `within` +.025 / .076 / .073, `lasting` +.015 / .067 / .074 and `passed_on` +.007 / .025 / .022, and
  `far`, `slots` and `rank` worse, though nothing more is foreseen. From now on both copies of a trial are read once more with the same running numbers wherever that has happened. Some of the older verdicts below were
  read without that; read again by the absolute signs, none of them is turned round.
* **Every wiring has a language of its own**, and that is one part of why so little can be handed on. The same stretches shown once more with other wires: of what the latents do within a stretch 22 % is the same on the
  lowest level in worlds of pictures and nothing on the upper two, 11 / 4 / 3 % in worlds of readings. Bodies that were given the very same wires on purpose: in pictures the connections of another body then spare as much
  as one's own, in lists of numbers hardly more than with other wires (+.010 against +.013). There the other part shows: most of what a body learns in a visit is about the state it is in, and not about the world.
* **Orders 1 and 2 are decided.** 1: the lesson of every moment does in the life what it did for the eye alone. From chapter 1377 to 1578 `same` rose by .103 / .036 / .016 (.016 / .012 / .012) on a and .134 / .059 / .025
  (.020 / .015 / .015) on b, and `hand` with it: .060 / .023 / .027 (.015 / .011 / .016) and .052 / .023 / .030 (.017 / .007 / .014). It lives most in the machines, a little in bodies with joints, and hardly in pictures.
  2: staying is out, see below.

**As the life has it.** The readings above, and all trials until this one, made the connections of a visit and asked them with one and the same weights. In the life the weights go on learning while a visit lasts, a hundred
updates of them, and in that time they wandered so far, by chance alone, that what had been taught at the beginning of a visit meant nothing at its end. So the loop could not turn, whatever was changed, and no reading had
shown it. `aside read --older` makes the connections with the weights of 100 updates before and asks them with the newest, as the life does. The mind of chapter 2157 with 200 updates more, the slow weights as quick as they
were at the push before, and slow as they are now:

| | part | as quick as before | slow, now |
|---|---|---|---|
| `hand` | a | .14 / .09 / .07 (+- .07) | .15 / .08 / .07 (+- .06) |
|  | b | .18 / .10 / .06 (+- .07) | .21 / .11 / .09 (+- .08) |
| `ranks` | a | .04 (+- .02) | .00 (+- .04) |
|  | b | .10 (+- .04) | .07 (+- .05) |
| `within` | a | .120 / .304 / .275 (+- .020) | .119 / .308 / .295 (+- .021) |
|  | b | .117 / .296 / .295 (+- .026) | .114 / .298 / .272 (+- .031) |
| `lasting` | a | .013 / -.020 / -.027 (+- .009) | .058 / .063 / .036 (+- .017) |
|  | b | -.011 / -.057 / -.068 (+- .006) | .054 / .075 / .044 (+- .025) |
| `passed_on` | a | .000 / .007 / .000 (+- .012) | .019 / .014 / .000 (+- .014) |
|  | b | -.020 / -.009 / -.009 (+- .007) | .014 / .028 / .014 (+- .015) |
| `passed_back` | a | .003 / .010 / .001 (+- .005) | .018 / .018 / .005 (+- .006) |
|  | b | -.008 / -.013 / -.008 (+- .005) | .011 / .016 / .007 (+- .004) |
| `far` | a | .09 / -.21 / -.23 (+- .04) | .13 / -.18 / -.24 (+- .03) |
|  | b | .13 / -.17 / -.24 (+- .04) | .17 / -.14 / -.25 (+- .04) |
| `rank` | a | 94 / 101 / 110 (+- 3) | 100 / 108 / 114 (+- 3) |
|  | b | 86 / 101 / 111 (+- 5) | 97 / 107 / 112 (+- 6) |

**Decided by trial.** Two copies of one checkpoint learn from the same 200 times 32 stretches with the same dice, one with the change, and are read on part a; what is ahead there does it once more with other dice and is
read on part b. The numbers say by how much the change is ahead on the three levels; in brackets one standard error of the difference. `TRIALS.md` tells all of it at length.

What stays:

* *Habits* (`habits.py`): what a hand has brought when the copies of a body parted, copy against copy, leads the hand at the next choice, as far as it has told beforehand what came. The mind lived 64 worlds twice side by
  side, with and without: from the third stretch on +.18 (.08) spreads more of what a stretch brings, in 64 other worlds +.17 (.07); where a habit came to be +.38 (.13) and +.32 (.12), where none did nothing. Hopper 185
  a stretch and not 45, ReachWall 338 and not 77, Reacher -37 and not -222. It is the first thing in this mind that makes a body get more because of what it has lived in that visit.
* *The word of a finger has no part in the straight way of the hand* (`straight` in `mind.py`): in a world that is new to the mind, what a finger brings about is told truly by its table and by what is seen through the
  hand, hardly ever by the sixteen numbers that the mind writes into its code. `told` +.005 / .004 / .003 (.002 / .002 / .001) and +.001 / .003 / .002 (.001), `found` +.005 / .004 / .004 (.002) and .000 / +.002 / +.001
  (.001), `hand` +.001 (.001) on every level both times, `far` +.001 / .005 / .012 (.001 / .002 / .004) and -.001 / +.003 / +.015 (.003 / .002 / .004), `rank` and `slots` as they were; one step ahead, with what the visit
  has taught, .5 % less is foreseen on the upper levels. On two new parts, laid aside at chapter 2575 (`TRIALS.md`).
* *The slow weights are slow beside a visit* (`PACES` in `push.py`): the eye goes ten times more slowly than before, with the running numbers by which it evens out what it shows, and all else three times. As the life has
  it: `lasting` +.046 / .084 / .063 (.005 / .017 / .014) on a, +.066 / .131 / .112 (.015 / .028 / .024) on b; `passed_on` +.019 / .007 / .001 (.004 / .002 / .005) and +.034 / .037 / .024 (.015 / .013 / .012); `hand`
  +.004 / -.003 / .003 and +.031 / .016 / .024 (.009 / .007 / .010); `rank` +5.7 / 6.6 / 4.1 and +10.5 / 6.1 / 1.7; `far` +.038 / .035 / -.004 and +.038 / .029 / -.004 (.014 / .016 / .015).
* *The slope of an encoder is that of what it really does* (`Projector` in `cells.py`), the mend of a fault, which had to be no worse in anything: `lasting` +.013 / .014 / -.008 (.005 / .009 / .015), `passed_on` +.017 /
  .010 / .002 (.004 / .003 / .010), `hand` -.007 / -.012 / -.006 (.007 / .012 / .008), `rank` -2.1 / .1 / -1.6 (4), `far` -.008 / -.020 / -.052 (.016 / .023 / .030) on a.
* *Seeing through the hand* (`grasp.py`): `told` +.054 / .062 / .070 (.021 / .019 / .020) and +.056 / .059 / .058 (.021 / .017 / .017), `found` +.078 / .088 / .101 and +.080 / .084 / .081 (.028 / .025 / .025).
* *What was learned with other wires is believed connection by connection, as far as it has held for others* (`trust` in `mind.py`): `passed_on` +.006 / .032 / .037 (.005 / .015 / .009) and +.007 / .040 / .029 (.004 /
  .009 / .010).
* *What every finger brings about is found out number by number* (`find_out` in `mind.py`): `hand` +.068 / .012 / .010 (.020 / .006 / .005) and +.057 / .029 / .021 (.011 / .013 / .011).
* *What all copies of one body have learned since they parted goes on with every one of them* (`follow` in `life.py`): `lasting` +.002 / .011 / .008 (.001 / .002 / .002) and +.000 / .005 / .004 (.001).

What is out:

* Three probes on habits: *they hear where what the hand moves stands and how fast it goes*, -.14 (.08) of what the first hand after a parting brings; *a body's own past* as evidence beside its copies, .26 against .43;
  *copies that have parted for good*, .07 (.06).
* *Quick hands* (half of the packs, chapters 2426 to 2724: as long as nothing is known of the hand, chance goes on to another finger after a moment or two): told of the next moment +.013 (.002) after one stretch, then
  +.012 / +.006 / -.009 (.007 / .008 / .012); not ahead in the second of three gatherings; bodies with joints get less meanwhile, -.32 (.12) of a rank within their family.
* Four probes: *hope hears what has come lately*, +.037 of what comes against +.067 without it in 18 worlds; *connections speak up*, 10 % less left unforeseen one step ahead and nothing farther on; *an echo of what was
  lately seen*, 4 to 17 % less over 9 to 63 moments on part a, -.045 to +.029 on part b with the same weights; *taste*, what pays learned within the visit from what is seen through the hand, +.002 (.004).
* Two more on what pays: *what a finger pays*, learned within the visit from how lately it was used, -.010 (.010) of the next stretch; *a bowl of what pays* over the numbers of the sight, into which a straight law leads
  the hand, no more than chance in Reacher and HalfCheetah (it was lived there without a mind), some more in MetaWorld's ReachWall.
* *Every visit counts the same in foresight*, however loud its latents are: pack by pack `far` +.010 (.010), alone +.025 (.009), but with the connections taught +.001 (.005); `lasting` -.004/-.007/-.003 (.001/.003/.005).
* *A spot that learns to follow oneself* (a small net taught by where the pictures of copies first differ), before a trial: at partings +.0006 (.0057) with the place it finds, and even with the true place out of the
  memory of sixteen Atari machines the fingers would tell no more than +.04 (median .005) of what sets copies apart there.
* Three probes on the hand: *believed as far as it has just answered* +.011 / +.002 / -.056 (.017 / .011 / .027) over 1 / 4 / 16 moments; *a finger does more in a moment that lasts longer* -.011 / -.010 / -.007 (.003),
  at partings -.019 (.008); *where one stands decides what a finger still does* +.006 (.007).
* *What a hand has done wears off* (stopped before its trial was over): independent readers found that the fingers' tables feed themselves where they wear off as well; with the wear for the hand's own numbers alone the
  same weights foresee no better: `alone` -.000 / -.003 / -.004 (.000 / .002 / .003), `far` +.001 / +.002 / .000 (.002 / .004 / .003).
* *What only one copy sees is its own doing* (a probe): learned from that alone the code of the hand is believed less, .115 against .178 on 38 bodies in worlds of pictures.
* *The mirror* (a probe): what first differs between the pictures of copies is oneself, and is followed from there point by point. It is found in .6 to .9 of all moments in worlds seen from outside, but lost again and
  again; its steps are told by the fingers by -.02 / +.03 / -.03 / -.11 over 1 / 4 / 8 / 16 moments.
* *An eye that every visit grows for itself out of what stays* (a probe): the slowest directions of the first half of a visit keep .44 to .70 of what they show in the second, the sight as a whole .51 to .87.
* *The mind finds itself* (the colours that move in step with the hand are one's own body; its place and its walk are one piece of the sight more): `told` -.006 / -.006 / -.006 (.006 / .005 / .005), `found` -.008 / -.008
  / -.007 (.008 / .006 / .006), `hand` -.003 / .000 / -.004 (.002 / .001 / .002), `lasting` -.001 / -.005 / -.001 (.001 / .001 / .002), `passed_on` .000 / -.002 / +.002 (.001). In one world, Starpilot, the hand woke
  (`told` +.20 / .13 / .12); in the weather and in Doom the mind took something else for itself and said wrong things loudly.
* *The hand sees the whole picture beside its pieces* (how far all of it is shifted, which way things move, where every colour lies): as the life has it, `told` +.003 / .002 / .002 (.002), `found` +.003 / .003 / .002
  (.002), `hand` .000 / -.001 / .000 (.002), `lasting` -.002 / -.001 / +.005 (.002 / .001 / .001), `passed_on` -.001 / .000 / +.002 (.001). Only Crafter (`told` .00 -> .04 / .04 / .03) and boards (.00 -> .03) gain by it.
* *Every visit is seen with a contrast of its own*, and *every level takes its steps in the measure of the visit* (probes without learning): `taught` in Atari +.01 / -.30 / -.36 -> -.12 / -1.01 / -2.24, and +.03 / -.12 / -.21
  while robot arms fall from +.53 / +.41 / +.29 to +.48 / +.37 / +.26.
* *Numbers of the sight that answer alike lend each other their weight* (a probe): .075 against .075 bits a moment about which button was pressed (12 worlds, 384 moments of a visit).
* *Former visits tell which numbers of the sight answer to a hand at all* (a probe): .016 / .039 / .056 / .063 bits a moment after 64 / 128 / 192 / 256 moments, against .014 / .037 / .069 / .078 for whoever finds it out
  alone. What takes time is which finger does what, and that every visit shuffles.
* *The visit's own mean*: what changes is measured half about the middle of the stretch and half about where the visit is at other times. `lasting` +.004 / .002 / -.001 (.001 / .005 / .005), `passed_on` +.004 / .003 / .000
  (.002 / .003 / .004); as the life has it `lasting` -.007 / -.024 / -.042 (.004 / .006 / .006).
* *The cell that foresees and the keys of the connections hear the hand as well*: `told` -.001 / -.001 / -.002 (.001), `lasting` +.002 / .002 / .005 (.001 / .004 / .005), `far` -.006 / -.012 / -.017 (.002 / .006 / .009).
* *Ghosts learn parting by parting which hand leads to the better future*, every parting as loud as any other: `ranks` -.029 (.019).
* *One tongue for all wirings*, second form, in which saying less wins nothing: `lasting` +.007 / .010 / .006 (.002 / .007 / .010), `passed_on` +.008 / .008 / .006 (.004 / .005 / .007), `rank` -3.0 / -2.0 / -1.0 (1.3 / .7 /
  .7); as the life has it `lasting` +.013 / .003 / -.032 (.004 / .009 / .008), `passed_on` +.009 / .005 / -.009 (.005 / .002 / .005), `rank` -8.7 / -6.8 / -4.5 (2.5 / 3.1 / 2.3). Out for good.
* *Goals weighed by how a visit wanders by itself* (a probe): a body that does what the ghost of the goal did gets farther than another one in .69 (.04) of all cases, with goals as they are in .63 (.04); .5 would be chance.
* *One tongue for all wirings*, first form: `lasting` +.019 / .027 / .027 and +.006 / .021 / .017, `passed_on` +.018 / .014 / .015 and +.009 / .021 / .019, twice what it was, but `rank` -8.5 / -14.4 / -15.0 (2.8) and -8.5 /
  -18.1 / -16.1 (2.5): two sights agree better already when less is said of them.
* *A thread that remembers where it went astray*, both forms: `lasting` +.003 (.002) and +.006 (.006), `passed_on` +.001 (.002) and +.007 (.002), `far` .000 / -.011 / -.011 and -.008 / -.020 / -.023 (.006 / .009 / .014).
* *A body finds out sooner what its hand does*: `told` +.008 / .005 / .006 (.013), `far` -.004 / -.023 / -.019 (.004 / .008 / .009).
* *The upper two levels foresee what will be seen on average until then*: with one yardstick `lasting` +.004 / .002 / -.005 (.002 / .004 / .005), `passed_on` .000 / -.003 / -.007 (.002 / .006 / .006).
* *Straight eyes for the upper levels* (a small trial): `alone` -.010 / +.206 / +.204, but `lasting` -.005 / -.114 / -.074 (.010 / .027 / .018), `passed_on` -.006 / -.076 / -.050 (.003 / .011 / .007).
* *The eye's measure stands still*: `lasting` -.003 / -.023 / -.011 (.002 / .004 / .005), `passed_on` -.004 / -.010 / -.006 (.002 / .003 / .002).
* *Half of the packs stay in their world, and the next one enters it wired anew* (order 2): `found` +.004 / .007 / -.004 (.034 / .024 / .022), `lasting` -.057 / -.059 / -.050 (.039 / .054 / .052) for those that stayed.
* *Glasses*, through which a picture looks as the first visitor saw it: `passed_on` +.018 / .022 / .019 (.006) and +.012 / .007 / -.001 (.005), but `lasting` +.003 / -.004 / -.025 (.002 / .005 / .005) on b.
* *A thin layer for every world, taught by all who have been there* (a probe): +.010 / .009 / .015 (.003 / .008 / .012) in 20 worlds of pictures, +.005 / -.008 / -.011 (.002 / .003 / .004) in 46 others.
* *The lesson of passing on reaches the eye*: `passed_on` -.009 / -.007 / -.022 (.006 / .009 / .011).
* *The upper two levels show the mean of what they have glanced at over a while*: `lasting` -.006 / -.014 / -.029 (.006 / .010 / .012).
* *What lies farther ahead is told by what connections have said lately on average*: `lasting` +.000 / .024 / .009 (.002 / .013 / .004), then -.009 / +.009 / +.001 (.002 / .003 / .003).
* *Foresight is drawn to where a level usually is in this visit*, second form: `lasting` +.004 / .018 / .014 (.002 / .004 / .004), then -.001 / +.001 / -.008 (.003).
* Out for good: *foresight has no say in what the eye shows in the four slots kept for the hand* (order 1): `hand` +.015 / .011 / .011 (.013 / .009 / .010), `slots` -.56 / -.24 / -.16 (.18 / .08 / .07), `rank` -6.5 / -4.5 /
  -6.0.
* *The lesson of every moment without the two leaks that reward noise*: `same` -.009 / -.002 / +.004 (.003).
* *Half of the pairs that teach passing on have other wires*: `passed_on` +.006 / .011 / .003 (.009 / .007 / .003).
* *The mind lives by the mean of its latest weights*: `hand` -.011 / -.025 / -.024 and -.003 / -.050 / -.041 (.02), read when nobody saw yet that quick weights undo what a visit has taught.
* *Whoever comes to a world after others begins with what those had in common*: `lasting` +.000 (.0005) and +.001 (.0006), `passed_on` +.001 (.0005).
* *What comes by itself is kept out of the fingers' tables*: `lasting` .000 (.004) over all levels, `passed_on` +.007 / .002 / -.006 (.007 / .011 / .012).
* *The quiet of the recurrent drive* while surprise rewrites the plastic connections (`DIRECTIVE_ADDED.md`), both forms, before there was anything laid aside: hope .10 % (.04) worse, then nothing (.01 %).

**What came last.** (`DIRECTIVE_ADDED.md` holds what was added to the directive since it was given.)

* **What a visit had taught was dead before the visit ended**, see above. Between two updates a body lives some five moments, so a visit of 500 sees a hundred of them. Two thirds of the loss came from the eye, in whose
  language connections are written. What is gone with it: the library handed on dead connections, and the law had learned to forget within some sixty moments, because what was older was worth nothing. Whether it learns
  to keep for longer now, the readings to come will show.
* **The breakdowns of the eye had one root** (`whole` 1.3 to 7, `rank` 100 to 55 within 50 updates, in about one of two copies). The slope of the encoders ran through the mean and spread of the part, while what they show
  is divided by running ones. Whoever wants all to move less then pushes the loudest worlds still farther out, because that stretches the spread, and the push goes on until the running spread has come after it, some fifty
  updates later: signs, boards and racetracks moved ten to twenty times as far as before, and all others stood nearly still. Begun just before such a breakdown, a copy with the mend goes on soundly.
* **Laws of its own for every visit** (`other_physics` in `worlds.py`). Wherever an engine lets them be changed, masses, friction, gravity, how strongly joints are held, the number of lanes and cars, the length of a day,
  the health of creatures and the game a machine plays are drawn anew, and time runs unevenly from the first moment. Until now only gym and a few worlds of one other family had any other physics.
* **The diet.** While memory was short the life went only into the cheaper half of its families, and ten families of two to four worlds took half of all visits. A family of few worlds gets a smaller share now. And from
  chapter 2342 on those worlds that take much memory have a room of their own (`choose` in `life.py`), which they enter by turns: until then small worlds filled the little there was, and Procgen, football, MetaWorld, hands,
  muscles, Lab2D, societies and cells had 55 of the 1,822 visits between chapters 2157 and 2285.
* The one law of this machine that cost most: with `sched_autogroup_enabled` at 1, precedence between processes of different sessions counts for nothing (`echo 0 > /proc/sys/kernel/sched_autogroup_enabled`).
* **Pushes hundreds of millions of times too large, in chapters 1576 and 1577**, came from one body that kept falling over: the running words of its three joints flipped from bound to bound. No single moment may ask more
  of the words now than the middle body does at its loudest (`EvenedWords` in `learn.py`; `evened` in the log, the last of the four).
* **The runaway of chapter 1458 had a root that is mended now.** The louder the cells of a level are driven, the more they make of whatever they hear, and where a body sees a loud world, what a level hears of itself comes
  back louder than it was. What drives a level more than three times as loud as usual is turned down as a whole (`calm` in `mind.py`; `driven` in the log). A sound mind it leaves as it is: read on part b with and without
  it, no sign differs by more than .001. The three guards of chapter 1459 stay: hidden partners no larger than twice what they accompany, goals that bend back, and `Evened`.
* **Half of all learning was thrown away from chapter 1342 to 1393**, because the lesson of every moment had no slope where a picture stood quite still. Mended; the log says it aloud should it ever happen again (`lost`).
* A second round of readers found three small faults, all mended: the reading kept every table it had ever made, it lost what copies had found out when they parted in the very last moment of a stretch, and ghosts did not
  know what the last moves had yet to show.
* **The hand.** The first four of the sixteen slots of every level are kept for it, and every moment of every visit teaches the eye to see there in such a way that a finger does the same each time (`daily` in
  `learn.py`). Since chapter 1979 they show, as far as that has proved itself in this visit, what is seen through the hand: whatever answers to the same fingers counts as one, wherever it lies and however it is painted
  (`grasp.py`; `sees` in the log says how many bodies see so, `trusts` how far). Beside its table every finger has a word for what it brings about in those slots, which the levels hear with the code of a move; in the
  straight line it has no say any more. What copies have found out about their fingers at one parting is tried at the next (`told`: with the words the mind had when they parted; `found`: with those it had found by the
  end of the stretch before; `hand`: how much of what sets copies apart was foreseen by all of foresight). One of the eight ghosts does what the goal calls for by what is known of every finger (`led_on`, `led_to`).
* **What a visit teaches.** Every number of every latent has a connection from a key that is always there (`EVER` in `mind.py`), beside the sheets that answer to where the body stands, with a law that every level learns
  for itself. These do nearly all of `lasting`.

**What it stands on.** The field has places, and at each lies what was not foreseen there, what the world gave there and took, and notes in a code that nobody has chosen (`places.py`, `notes.py`). Ghosts run ahead
before a hand moves, one for each of eight chances, and the one that gets to the best place moves it (`ahead.py`); real forks of one life, in which several copies of a body do different things and then go on from the
best, teach them, foresight, skill and hope (`fated`, `ranks`, `gathered`, `fates`). A goal is no place but a change that one ghost has brought about and the others have not, and it lies farther each time it is reached.
Thought walks through its memory, settles whole courses (`course.py`) and invents skills. The law of learning is taught at a distance: what a body has learned by the end of one stretch is tried at another time of the
visit and by another visitor of the same world. Dreams cross two unrelated worlds. The library answers sheet by sheet.

**Newest checkpoint.** On the branch `liquid-mind/life`, in parts; its README says how to put it together. On the machine where it lives: `runs/liquid_mind/mind.pkl`, and the one laid aside before it `mind.pkl.old`.

**Two T4s.** `kaggle.ipynb` fetches this branch and the newest checkpoint (from its own last session, if that was added as an input), lives until shortly before the session ends, and saves; beside the whole checkpoint it leaves
a smaller copy in parts, `home`, that can be put on `liquid-mind/life` as it is. Its first cell has the clicks. It has never run on Kaggle. Here all its cells have run
on the CPU, from the pushed branches to the saved end of a short session of 25 chapters, and living, learning and saving go through on a stand-in for a second device that stops wherever two devices meet; how fast real T4s
are, nobody has measured. There the mind has up to 384 bodies and learns from 64 stretches at once on each GPU, gone through again as often
as the time allows, four times at most. Once it lives there, that is the life; what goes on here serves to try changes.

**Next.** *The law of the hand goes on moment by moment.* In worlds of numbers what a hand brings about is learned well within the visit, and half of it is lost on the way. Rolled on number by number from where copies
part, the law that the visit has taught tells .083 of what sets them apart 1 to 32 moments later (14 worlds, part a of the third set); told by four traces, as it is handed on now, .048, and the mind tells .042. What is
lost is lost far ahead (.077 against .016 after 16 to 32 moments), because all words fade alike there. So every trace is to have a table of its own.

*More habits.* About half of all worlds do not let their copies come together again and again: all moves are made once more in a new engine, and in machines of Atari, muscles, Doom that takes too long or loses memory.
Whatever makes that cheaper gives habits to more worlds.
