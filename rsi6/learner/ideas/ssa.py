"""Idea 3: the learner that simulates itself, with the self-model SA.

SA (``rsi6/selfsim/sa.json``) is the self-model of arm A of the loop (P3.2,
``results/ideas_20261207/records/p32_loop.json``) after its last refit on its own measurements:
the global part only (``rsi6/selfsim/export_a.py``). See ``rsi6/selfsim/learner_ss.py``.
"""
from rsi6.selfsim.learner_ss import SelfSimulating


class Learner(SelfSimulating):
    MODEL = "sa.json"
    EXPECTED = "2b10aae10cffc3baa8ef5e9c8a4c0ea1730f989e05961418ee8042011866d754"
