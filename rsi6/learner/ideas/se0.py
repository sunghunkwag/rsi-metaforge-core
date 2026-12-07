"""Self-expectation (study of 2026-12-08): the blank learner.

No model: no expectation of where its learning ends, and the incumbent's rule for believing what it
learned. Its search is the incumbent's, draw for draw; what differs is the last comparison (the
same random numbers for both policies). See ``rsi6/selfexp/learner_se.py``.
"""
from rsi6.selfexp.learner_se import SelfExpecting


class Learner(SelfExpecting):
    pass
