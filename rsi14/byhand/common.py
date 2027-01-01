"""What the programs of the step by hand share. The chains are those that came to rest in rsi14/perfect/ (grow.py); nothing sealed is read."""
from __future__ import annotations

import json
import sys

from rsi14.perfect.common import C, DEPTHS, L, N, W, enter, found, keep, kept, np, oracle, panels, world
from rsi14.perfect.key import mind_of

RESTED = ("lab_1", "lab_2")                                       # with the acts that the lab had added: relations between terms, whose sets the chain makes itself, and relations between questions
USUAL, MANY = 1e5, 1e7                                           # units for one question; a kind is shut if none of it is found with a hundred times the units


def say(**row) -> None:
    print(json.dumps(row), flush=True)
