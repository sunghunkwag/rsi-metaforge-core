p = "/tmp/claude-0/s/727497978870/scratchpad/one/save_hand.sh"; s = open(p).read()
for a, b in [("* `one/`: how it learns (`hand76.py`, `learn76.py`, `shaken76.py`), what it lives (`live76.py`, `looks72.py`, `gather77.py`), how the program finds what leaves a body the same (`even76.py`, `ways76.py`, `relabel76.py`), and older forms.",
              "* `one/`: how it learns (`hand80.py`, `learn80.py`, `shaken76.py`), what it lives (`live76.py`, `looks72.py`, `gather79.py`), how the program finds what leaves a body the same (`even78.py`, `ways76.py`, `relabel76.py`), and older forms."),
             ("* `craft/`, `master/`, `trial/`: visits without a mind, the practice of single bodies, the trial.", "* `craft/`, `master/`, `trial/`: visits without a mind, where the hand may lead (`craft/prove78.py`), the practice of single bodies, the trial."),
             ("$S/plans/trial/p1.txt $S/plans/trial/p2.txt trial/", "$S/plans/trial/p1.txt $S/plans/trial/p2.txt $S/plans/trial/q1.txt $S/plans/trial/q2.txt trial/"),
             ("cp -a $S/ways/next59/studies program/next59;", "cp -a $S/ways/next60/studies program/next60;"),
             ("* `program/next59`: the program of the mind with this hand in it;", "* `program/next60`: the program of the mind with this hand in it;")]:
    assert s.count(a) == 1, (s.count(a), a[:70]); s = s.replace(a, b)
open(p, "w").write(s)
