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

**Running.** One mind in about 220 bodies in some twenty to thirty families of worlds at once, 2121 worlds and those it makes itself by letting two worlds share one body, on four CPU cores without a GPU. The heart beats and all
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

**Decided by trial.** Two copies of one checkpoint learn from the same 200 times 32 stretches with the same dice, one with the change, and are read on part a; what is ahead there does it once more with other dice and is
read on part b. The numbers say by how much the change is ahead on the three levels; in brackets one standard error of the difference.

* Stays: *seeing through the hand* (`grasp.py`). Every number of a sight is known by what the hand has done to it so far in this visit, in the words of the fingers, and the slots kept for the hand go over to what is seen
  through that, as far as one half of the past has foretold the other. `told` +.054 / .062 / .070 (.021 / .019 / .020) on a, +.056 / .059 / .058 (.021 / .017 / .017) on b; `found` +.078 / .088 / .101 (.028 / .025 / .025)
  and +.080 / .084 / .081 (.028 / .023 / .023); `hand` +.008 / .011 / .021 (.006 / .010 / .008) and -.001 / -.004 / -.001 (.008); `taught` .000 / -.008 / -.011 (.004 / .004 / .005) and .000 / -.002 / -.001 (.003 / .005 /
  .006); `rank` +5.1 / 3.8 / 3.8 and +5.5 / 4.5 / 2.9; `far` +.005 / .010 / .014 and +.013 / .013 / .008. It is the first change that makes foresight at a distance better too: 1.2 / 2.0 / 2.1 % (.4 / 1.0 / 1.2) less is
  left unforeseen on a, 1.8 / .4 / .2 % (.8 / 1.5 / 2.0) on b.
* Stays: *what was learned with other wires is believed connection by connection, as far as it has held for others* (`trust`, `lent` in `mind.py`). One slow number for each of the 1,408 connections says how much of it a body
  with other wires takes over; the lesson of passing on teaches it. `passed_on` +.006 / .032 / .037 (.005 / .015 / .009) on a, +.007 / .040 / .029 (.004 / .009 / .010) on b, `lasting` +.004 (.004) and +.006 (.003) over all
  levels, `within` +.008 / .020 / .021 and +.002 / .013 / .010. `rank` +1.3 / -1.0 / -3.8 and +.6 / -1.3 / -1.7 (.8), judged over both together as below.
* Stays: *what every finger brings about is found out number by number* (`find_out`, `work` in `mind.py`). Every button and joint has a table of what it does to all 128 numbers of the lowest level, at once and in each of
  the three moments after, filled within the visit by one rule, in two halves that learn from different moments; only what both have in common is believed. `hand` +.068 / .012 / .010 (.020 / .006 / .005) on a, +.057 /
  .029 / .021 (.011 / .013 / .011) on b, read once more after faults in it had been mended. `rank` was behind by 4.0 / 5.0 / 6.1 of about 100 on a and ahead by .3 / 2.9 / 3.7 on b; the dice alone move it as far, so it was
  judged over both together. The connections have less left to spare: `lasting` -.013 / +.011 / +.020 (.003) on a, -.013 / -.007 / -.007 (.003) on b, `passed_on` -.008 / -.001 / -.008 and -.011 / -.009 / -.010 (.002 /
  .002 / .004), while foresight at a distance as a whole is ahead (`far` +.026 / .006 / .000 and +.031 / .007 / .017).
* Stays: *what all copies of one body have learned since they parted goes on with every one of them* (`follow` in `life.py`). `lasting` +.002 / .011 / .008 (.001 / .002 / .002) on a, +.000 / .005 / .004 (.001) on b.
* Out before a full trial: *straight eyes*, by which each of the upper two levels reads the sum over the pieces of a sight by lines of its own, seen from where the visit usually is and as loud as it usually moves, in
  place of a curved look through the level below. Both ways learned from the same 60 times 16 stretches, beginning with the same small copy of the mind, and were read on 439 stretches of part a. One moment ahead the slow
  weights then foresee the upper levels far better: `alone` -.010 / +.206 / +.204 (.018 / .052 / .043), `taught` -.018 / +.029 / +.042 (.013 / .029 / .026). But what a visit teaches lasts less and is handed on less:
  `lasting` -.005 / -.114 / -.074 (.010 / .027 / .018), `passed_on` -.006 / -.076 / -.050 (.003 / .011 / .007), `hand` -.007 / -.010 / -.006 (.009). And farther ahead, all that the stretches before have taught counted,
  somebody who has lived in a world leaves .039 / -.027 / -.105 (.01 / .03 / .04) less unforeseen than a newborn there, against .024 / .056 / .068 (.01 / .03 / .03) with the eye as it is: where a visit was on average in
  former stretches is a worse place to see from than its first sight of the present one.
* Out in this form, though it is the first change that makes what a visit teaches last longer and pass on farther in both trials: *one tongue for all wirings.* One of four stretches is seen once more at every fourth moment
  as a body with other wires would have seen it (another size, turned, mirrored, in other colours; numbers in another order and with the other sign; other signs; other layers of a board), and the upper two levels are to say
  the same of both, but for the four slots kept for the hand. Counted anew, `lasting` +.019 / .027 / .027 (.004 / .007 / .011) on a and +.006 / .021 / .017 (.002 / .006 / .012) on b; `passed_on` +.018 / .014 / .015 (.005
  / .004 / .008) and +.009 / .021 / .019 (.003 / .004 / .006), twice what it was over all levels; `passed_back` +.009 / .013 / .015 (.003 / .005 / .005) and +.007 / .025 / .020 (.001 / .004 / .003); `hand` +.011 / .008 / .011
  (.005 / .003 / .003) and +.030 / .040 / .026 (.007 / .013 / .010); `taught` -.008 / +.020 / +.026 (.010 / .009 / .007) and -.018 / +.014 / +.028 (.011 / .011 / .007). But `rank` -8.5 / -14.4 / -15.0 (2.8 / 2.9 / 2.8) and
  -8.5 / -18.1 / -16.1 (2.0 / 3.0 / 2.1), `far` -.014 / -.032 / -.058 (.006 / .012 / .018) and -.008 / -.021 / -.030 (.012 / .012 / .017), and `alone` -.033 / -.039 / -.057 (.010 / .012 / .015) and -.025 / -.018 / -.006
  (.013 / .013 / .017): a part of what it wins is that the slow weights foresee less. The lesson has a hole: two sights agree better already when less is said of them. (Of the 200 updates one on a and two on b were thrown away
  in the copies with the lesson, because a stretch without a sure moment gave no number.)
* Out, in both its forms: *a thread that remembers where it went astray.* The upper two levels foresee from an anchor that is three to five ticks old in the middle, up to sixteen, and make no use of what they have seen since
  then; the plastic connections were used up as a short memory for that. So every level carried what had gone astray of its thread along beside it, slot by slot, until its next anchor, and the law heard only what was new
  beyond it. One moment ahead that did what it was made for: `taught` +.018 / .094 / .085 (.003 / .014 / .015) on a and +.011 / .084 / .074 (.003 / .014 / .016) on b; in the second form, in which the field no longer hears
  its own last words, +.011 / .068 / .049 (.004 / .009 / .008) and +.004 / .049 / .033 (.004 / .008 / .009). But what decides hardly moved: `lasting` over all levels +.001 (.003) and +.007 (.004), then +.003 (.002) and +.006
  (.006); `passed_on` +.002 (.001) and +.007 (.002), then +.001 (.002) and +.007 (.002). And farther ahead the second form was worse, `far` .000 / -.011 / -.011 (.002 / .004 / .007) and -.008 / -.020 / -.023 (.006 / .009 /
  .014). Both copies were read with the running numbers of the eye counted anew. A long memory of what went wrong a moment ago helps the next moment and nothing beyond it.
* Out: *a body finds out sooner what its hand does*: four guesses side by side about what every number of a sight answers to, three of them with one course over the moments after a move that all fingers share, mixed and
  believed as far as three quarters of the past foretell the fourth. At chapter 2157 on a: `told` +.008 / .005 / .006 (.013), `found` +.011 / .008 / .008 (.019), `hand` +.002 / -.006 / -.004 (.005 / .010 / .006): not
  ahead in what it was made for. `lasting` +.005 / .014 / .007 (.002 / .003 / .005) only because the slow weights foresee less: `alone` -.007 / -.032 / -.051 (.004 / .010 / .012), `far` -.004 / -.023 / -.019 (.004 /
  .008 / .009), `rank` -1.3 / -3.5 / -3.4 (1.2 / .9 / .6), and at a distance .6 / 5.7 / 5.6 % (.7 / 1.2 / 1.1) more is left unforeseen. No second trial.
* Out: *the upper two levels foresee what will be seen on average until then* (what was seen lately counting most, over 4 and 16 ticks), not the sight of one moment. Each copy read by its own program, the one with the
  change was far ahead on a: `lasting` +.004 / .039 / .059 (.002 / .009 / .011), `within` +.007 / .152 / .231. But an average is easier to teach in a visit than a moment, and that was all: the copy without the change
  rises as much when it is read that way. With one yardstick for both, `lasting` +.004 / .002 / -.005 (.002 / .004 / .005) by moments and +.004 / .002 / -.016 (.002 / .005 / .008) by averages, `passed_on` .000 / -.003 /
  -.007 (.002 / .006 / .006) and .000 / -.004 / -.016 (.002 / .008 / .009), `rank` +1.2 / -2.0 / -1.8 (.7 / .9 / .7). At a distance a newborn leaves 1 to 4 % less unforeseen on the uppermost level by moments and 8 to 11
  % by averages, but 1 to 3 % more on the lowest. No second trial.
* Out: *the eye's measure stands still*, that is, the running numbers by which it evens out what it shows no longer move under the levels. `lasting` -.003 / -.023 / -.011 (.002 / .004 / .005), `passed_on` -.004 / -.010 /
  -.006 (.002 / .003 / .002), and `taught` behind by .008 / .013 / .016 (.002 / .002 / .004). *An eye that does not learn at all* for 200 updates is behind as well (`taught` -.004 / +.008 / +.023 unforeseen (.007 / .004
  / .005)). So it is not the trembling of the eye that holds the mind back.
* Out: *half of the packs stay in their world for as long as their past can be gone through again, and the next pack enters it wired anew* (order 2). At chapter 1703, 201 chapters after the last fault in it was mended,
  in the same families: `found` +.004 / .007 / -.004 (.034 / .024 / .022) for those that stayed, `lasting` -.057 / -.059 / -.050 (.039 / .054 / .052). All packs go by the old rule again.
* Out: *glasses.* At its first glance a body turned, resized and recoloured its picture until it looked as the world had looked to the first who ever saw it. On a `passed_on` +.018 / .022 / .019 (.006 / .007 / .005) and
  `lasting` +.005 / .009 / .013 (.004 / .006 / .008); on b `passed_on` +.012 / .007 / -.001 (.005 / .005 / .004), but `lasting` +.003 / -.004 / -.025 (.002 / .005 / .005) and `far` -.008 / -.001 / -.015 (.003 / .005 /
  .008), which is worse. Learning through them did that: one and the same copy, read with and without them, hands on .011 / .011 / .009 (.005 / .004 / .004) more on a and .009 / .005 / .004 (.004 / .003 / .003) on b. The
  program as it was tried is the commit before the one that took it out.
* Out before a trial: *a thin layer for every world in the hidden layer of foresight, taught by all who have been there.* It spares a newborn .03 to .08, and on the upper levels in its first moments more than it can have
  learned by itself; but beside what a body's own connections spare over a visit it adds +.010 / .009 / .015 (.003 / .008 / .012) in 20 worlds of pictures and +.005 / -.008 / -.011 (.002 / .003 / .004) in 46 others. *And
  a field that every world keeps for whoever comes next*: +.002 (.003).
* Out: *the lesson of passing on reaches the eye.* `passed_on` -.009 / -.007 / -.022 (.006 / .009 / .011), `lasting` +.002 / .000 / -.002 (.002 / .007 / .006).
* Out: *the upper two levels show the mean of what they have glanced at over a while* (400 updates). `lasting` -.006 / -.014 / -.029 (.006 / .010 / .012), `passed_on` -.015 / -.028 / -.002 (.012 / .016 / .014).
* Out: *what lies farther ahead than the next moment is told by what connections have said lately on average, not by what they say now.* `within` +.007 / .098 / .090 (.003 / .009 / .009) and -.009 / +.070 / +.060 (.002 /
  .009 / .009), the strongest change yet while a visit lasts; but `lasting` +.000 / .024 / .009 (.002 / .013 / .004), then -.009 / +.009 / +.001 (.002 / .003 / .003), and `passed_on` +.003 / .027 / .000, then -.011 /
  +.002 / -.001. It has shown that what a connection says holds for one moment, is half wrong after two or three and worth nothing after four.
* Out: *every level knows where it usually is in this visit, and foresight is drawn there.* First form: `lasting` +.014 / .047 / .040 (.004 / .007 / .005), then -.003 / -.002 / -.012 (.003). Second form, which presses
  neither the eye nor foresight: +.004 / .018 / .014 (.002 / .004 / .004), then -.001 / +.001 / -.008 (.003).
* Out for good: *foresight has no say in what the eye shows in the four slots kept for the hand* (order 1, with the lesson of every moment). `hand` +.015 / .011 / .011 (.013 / .009 / .010), but `slots` -.56 / -.24 / -.16
  (.18 / .08 / .07) and `rank` -6.5 / -4.5 / -6.0 (4.4 / 3.5 / 1.6).
* Out: *the lesson of every moment without the two leaks that reward noise.* `same` -.009 / -.002 / +.004 (.003), `hand` -.001 (.001).
* Out: *half of the pairs that teach passing on have other wires.* `passed_on` +.006 / .011 / .003 (.009 / .007 / .003), `lasting` +.003 / .003 / .000 (.004).
* Out: *the mind lives by the mean of its latest weights.* At chapter 1505 the mean is behind the newest in `hand` by .011 / .025 / .024 on a and .003 / .050 / .041 on b (.02), and in `within` on the two lower levels. It
  stays beside them as a way back.
* Out: *whoever comes to a world after others begins with what those had in common.* `lasting` +.000 (.0005) and +.001 (.0006), `passed_on` +.001 (.0005). It has shown that what the connections of a visit spare is there
  after the first 64 to 128 moments and grows no further.
* Out: *what comes by itself is kept out of the fingers' tables, so that connections learn it and hand it on.* `lasting` +.007 / -.003 / -.005 (.002 / .004 / .009), all levels together .000 (.004); `passed_on` +.007 /
  +.002 / -.006 (.007 / .011 / .012). What it seemed to win when only read, the connections of its counterpart had learned by themselves.
* Out, both forms, before there was anything laid aside: *the quiet of the recurrent drive* while surprise rewrites the plastic connections (`DIRECTIVE_ADDED.md`). First form (how loud a level hears itself): hope .10 %
  (.04) worse. Second form (the drive itself, slot by slot): the mind turned it down by itself to the floor, and what was left helped nothing (.01 %).

**What came last.** (`DIRECTIVE_ADDED.md` holds what was added to the directive since it was given.)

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
  (`grasp.py`; `sees` in the log says how many bodies see so, `trusts` how far). Beside its table every finger has a word for what it brings about in those slots, which foresight reads in a straight line. What copies
  have found out about their fingers at one parting is tried at the next (`told`: with the words the mind had when they parted; `found`: with those it had found by the end of the stretch before; `hand`: how much of what
  sets copies apart was foreseen by all of foresight). One of the eight ghosts does what the goal calls for by what is known of every finger (`led_on`, `led_to`).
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

**Next.** *One tongue in which saying less wins nothing* (being tried; not in the life): what two kinds of wires do not have in common is counted along every direction in which a level moves alike, however loud it is, so
a level that falls silent where it fails wins nothing by it. Then *the visit's own mean.* The directive takes it off before anything is measured; the program takes off the mean of 64 moments in a row, with no more than
two glimpses of other times of the visit beside them. So the test against collapse presses every level to fill its 128 directions with what comes and goes within a stretch, and what lasts longer counts for nothing. Of a
sight itself 78 % is still there one moment later in worlds of pictures and 76 % in worlds of signs, 31 and 40 % after sixteen moments; of what the uppermost level shows of it 57 and 23 %, then 9 and 5 %: the level that
is to look farthest shows the least of what lasts. A small lesson (60 updates of 16 stretches, read on 439 stretches of part a) with the mean of other times of the visit in its place: `passed_on` +.008 / .006 / .007
(.003 / .003 / .002), `lasting` +.004 / .003 / .012 (.004 / .004 / .008), `ranks` +.014 (.003), `far` -.003 / -.011 / -.032 (.004 / .008 / .017). After it `ranks`: nobody can tell from a visit's own past which hand
*pays* more (cosine -.08 to +.02), but which one does what is wished can be told (.12 to .29), so goals of its own are where ghosts can learn to choose first.
