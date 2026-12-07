"""Idea 3: the learner that simulates itself before it learns, with the self-model S0.

S0 (``rsi6/selfsim/s0.json``) was fitted on the two single-field scans of 2026-11-22 only
(``rsi6/selfsim/fit.py``). See ``rsi6/selfsim/learner_ss.py``.
"""
from rsi6.selfsim.learner_ss import SelfSimulating


class Learner(SelfSimulating):
    MODEL = "s0.json"
    EXPECTED = "bf214b960e6917fb361fd614f87f2aea31aa711106e744f148c1ec49f6ecbedf"
