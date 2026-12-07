"""Self-expectation (study of 2026-12-08): the learner with the model its loop made.

``rsi6/selfexp/model_g.json`` was made by ``rsi6/experiments/dev_selfexp_loop.py make`` from the
verification runs in ``rsi6/results/selfexp_20261208/records`` and from nothing else: the ends of
the kinds on which learning verifiably paid, the threshold of the first check, and the gate. See
``rsi6/selfexp/learner_se.py``.
"""
from rsi6.selfexp.learner_se import SelfExpecting


class Learner(SelfExpecting):
    MODEL = "model_g.json"
    EXPECTED = "25b375659ef9606d14392e32d8358ff87e76b8cd48cb3c836b61ea136ed084fd"
