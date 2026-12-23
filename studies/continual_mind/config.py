"""Every number that is set from outside and stays fixed for a whole life. Nothing in here is changed by the learner."""
from __future__ import annotations

import dataclasses
import json
from dataclasses import dataclass


@dataclass
class Config:
    # sizes
    embed: int = 64            # what every sense is turned into
    act: int = 12              # the common latent action, whatever a field calls its actions
    fast: int = 96
    slow: int = 96
    slots: int = 8
    slot: int = 32
    belief: int = 96
    hidden: int = 128
    ops: int = 12              # shared transformations
    hands: int = 4             # how many of them are applied side by side when the outcome of a move is worked out
    op_rank: int = 24
    routine: int = 20          # a sequence of operations as one vector
    key: int = 24              # a response pattern as one vector
    message: int = 12
    question: int = 8
    echo: int = 5              # how many of its last moves the mind has at hand
    ensemble: int = 4          # world models that may disagree

    # inner steps
    thoughts: int = 2          # most operations in a row at one moment
    thoughts_imagined: int = 1
    thought_cost: float = 0.002
    sparse_after: int = 2000   # updates with a full mixture of operations, then only the strongest few
    sparse_ops: int = 4

    # memory
    window: int = 12           # moments in one half of a fragment (a fragment is an earlier and a later half)
    fragments: int = 400       # episodic fragments kept by a worker
    patterns: int = 512        # reusable patterns kept
    recalled: int = 2          # candidates that compete with the mind's own reading (which is always there)
    evidence: float = 8.0      # how much one observation weighs in the competition
    forget: float = 0.97       # how slowly old evidence fades

    # steering (a fixed function, nothing in it is learned)
    plans: int = 7             # first actions that are simulated
    minds: int = 2             # readings (hypotheses) every one of them is simulated under
    horizon: int = 5
    gamma: float = 0.97
    lam: float = 0.92
    curiosity: float = 0.35
    effort: float = 1.0        # weight of observable cost against utility
    margin: float = 0.05       # plans closer than this are simulated once more
    doubt: float = 0.65        # share of the largest entropy over readings from which it recalls again
    random: float = 0.03

    # learning (the rule never changes)
    streams: int = 4           # copies of the current field a worker lives in at once
    batch: int = 18            # fragments in an update: recent ones, old ones
    recent: int = 4
    common: int = 6            # ... and observations that both workers have in common, which keeps them one mind in between
    lr: float = 1e-3
    clip: float = 20.0
    ema: float = 0.03          # target encoder and slow values
    train_every: int = 4       # moments between two updates

    # one mind out of two workers
    workers: int = 2
    talk_every: int = 16       # moments between two messages; with each, every worker lends a few real observations
    lent: int = 3
    nap_every: int = 128       # moments between two short consolidations: the changes of both, weighed and tested on real observations
    sleep_every: int = 1024    # moments between two long ones: distillation, in which what memory had to supply moves into the core
    sleep_steps: int = 24
    distill: float = 1.0

    device: str = "cpu"
    seed: int = 0

    def save(self) -> dict:
        return dataclasses.asdict(self)


PRESETS = {
    "cpu": Config(),
    # a few minutes on two cores: for the tests
    "tiny": Config(embed=24, act=6, fast=24, slow=24, slots=4, slot=12, belief=24, hidden=32, ops=5, op_rank=8, routine=8, key=8, message=6, ensemble=2, thoughts=2, window=8, fragments=24,
                   patterns=32, plans=3, horizon=2, streams=2, batch=6, recent=2, common=2, nap_every=16, sleep_every=32, sleep_steps=2, talk_every=8),
    # one T4 or P100 on Kaggle, 16 GB
    "kaggle": Config(embed=192, act=24, fast=384, slow=384, slots=12, slot=96, belief=384, hidden=512, ops=24, op_rank=64, routine=48, key=48, message=32, ensemble=5, thoughts=5, window=24,
                     fragments=1500, patterns=1024, recalled=3, plans=12, horizon=8, streams=16, batch=64, recent=16, common=20, lr=4e-4, ema=0.01, sparse_after=10000, sleep_every=4096, sleep_steps=100, device="cuda"),
}


def load(name_or_file: str, **changes) -> Config:
    base = PRESETS[name_or_file] if name_or_file in PRESETS else Config(**json.load(open(name_or_file)))
    return dataclasses.replace(base, **changes)
