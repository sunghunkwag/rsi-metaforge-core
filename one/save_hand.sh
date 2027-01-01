#!/bin/bash
# a safe copy of the one hand in the making on a branch of its own, as one commit without a past (it takes the place of the one before): its net, the practised hands that teach it, and every script of it ; argv: none
S=/tmp/claude-0/s/727497978870/scratchpad; R=/home/user/rsi-metaforge-core; L=$S/hand_branch
rm -rf $L; mkdir -p $L/net $L/teachers/judged $L/teachers/new $L/one $L/craft $L/master $L/trial $L/program; cd $L; git init -q -b liquid-mind/hand; git remote add origin $(git -C $R remote get-url origin)
for k in user.name user.email; do git config $k "$(git -C $R config $k)"; done
for k in $(git -C $R config --local --name-only --get-regexp '^(http|credential|url)\.' 2>/dev/null | sort -u); do git config --add "$k" "$(git -C $R config $k)"; done
cp $S/one/k3/net.pkl $S/one/k3/all.pkl $S/one/k3/bodies.txt net/; cp $S/one/even.pkl net/ 2>/dev/null; tail -n 400 $S/one/k3/learn.log > net/learn.log; cp $S/one/held/course.txt net/
cp $S/master/judged/*.pkl teachers/judged/; cp $S/master/new/*.pkl teachers/new/; cp $S/spine/laws4344.pkl net/
cp $S/one/*.py $S/one/*.sh one/; cp $S/craft/*.py $S/craft/*.sh craft/; cp $S/master/*.py $S/master/*.sh $S/master/*.txt master/; cp $S/plans/trial/*56* $S/plans/trial/p1.txt $S/plans/trial/p2.txt $S/plans/trial/q1.txt $S/plans/trial/q2.txt trial/ 2>/dev/null
cp -a $S/ways/next62/studies program/next62; cp -a $S/ways/next63/studies program/next63; cp $S/craft/proved.pkl net/; cp $S/write/trial_hand62.txt trial/ 2>/dev/null; cp -a $S/ways/next55/studies program/next55; find . -name __pycache__ -prune -exec rm -rf {} +; rm -rf program/*/continual_mind
cat > README.md <<'T'
# One liquid hand for all bodies

Not part of the mind: its trial, read on 2027-01-01, did not pass. In the first of two lists +.071 (.047) spreads a stretch were left after the price of its real moments, 1.5 errors where more than two were asked, and -.023 (.039) without a price; the second list was not lived. What it is and what has been found about it stands in `studies/liquid_mind/TRIALS.md` and `NOW.md` on the branch `liquid-mind/one-mind`.

* `net/proved.pkl`: the hand as it went to the trial, with what its practice had brought in every body; `net/net.pkl`: the same hand; `net/all.pkl`: with the state of its steps, to learn on.
* `teachers/`: the practised hands of single bodies, with their judges. They teach the one hand.
* `one/`: how it learns (`hand80.py`, `learn80.py`, `shaken76.py`; with the mended sums of a look and the looks on the disk, not tried yet: `hand90.py`, `sums90.py`, `shaken93.py`, `learn93.py`, `school93.py`, and a wider net, `widen.py`), what it lives (`live76.py`, `looks72.py`, `gather79.py`), how the program finds what leaves a body the same (`even78.py`, `ways76.py`, `relabel76.py`), and older forms.
* `craft/`, `master/`, `trial/`: visits without a mind, where the hand may lead (`craft/prove88.py`), the practice of single bodies, the trial.
* `program/next62`: the program of the mind with this hand in it, as it went to the trial; `program/next63`: the same with the mended sums, for a hand that has been taught with them; `program/next55`: the engines and pools used by the scripts.
* `trial/`: the harness, the lists, the yardstick, and what it said (`trial_hand62.txt`).

The scripts are working files with paths of the machine they ran on. What was seen and put down to learn from (some gigabytes) is not here; the scripts make it anew.
T
git add -A; git -c core.safecrlf=false commit -q -m "The one hand for all bodies in the making: $(/home/user/venv/bin/python -I -c "import pickle; print(pickle.load(open('net/net.pkl','rb'))['lessons'])") lessons"; du -sh .git | cut -f1
set -o pipefail; for i in 1 2 3 4; do git push -f -u origin liquid-mind/hand 2>&1 | tail -n 2 && { echo sent; break; }; echo "again after attempt $i"; sleep $((2 ** i)); done
git ls-remote origin liquid-mind/hand; cd /; rm -rf $L
