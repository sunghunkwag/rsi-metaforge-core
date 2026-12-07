"""Self-expectation (study of 2026-12-08): the learner with the model its loop made, without the ends.

``rsi6/selfexp/model_g_gate.json`` is ``model_g.json`` with no ends and no rule for the first check:
the gate alone. Measured beside ``seg`` so that what the gate does can be read apart; it decides
nothing. See ``rsi6/selfexp/learner_se.py``.
"""
from rsi6.selfexp.learner_se import SelfExpecting


class Learner(SelfExpecting):
    MODEL = "model_g_gate.json"
    EXPECTED = "580fb4ff630abfe574b65bf454f6381fad981a2875347e37e057624e3d7eacf0"
