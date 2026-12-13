"""Held-out 500-item instances of the released allocation category."""
import hashlib
from pathlib import Path

from rsi6 import fetch
from rsi6.environments.knapsack import Knapsack, parse, results
from rsi6.experiments.cold_allocation import PACKAGE, SALT, TAU, Problem
from rsi6.kernel import roles
from rsi6.kernel.ledger import Ledger, digest


DATA = "extensions/knapsack500"
FILES = {3: 5, 6: 10, 9: 30}


class LargeKnapsack(Knapsack):
    """Keep the original scoring and reference methods on a separate instance set."""

    def __init__(self):
        base = fetch.fetch("knapsack", quiet=True)
        extra = fetch.fetch(DATA, quiet=True)
        self.manifests = {"knapsack": digest(base), DATA: digest(extra)}
        best = results(Path(fetch.path("knapsack", "mkcbres.txt")).read_text(encoding="ascii"))
        self.instances = {}
        self.width = max(FILES.values())
        for number, m in FILES.items():
            text = Path(fetch.path(DATA, f"mknapcb{number}.txt")).read_text(encoding="ascii")
            rows = parse(text)
            if len(rows) != 30:
                raise ValueError("incomplete 500-item file")
            for i, row in enumerate(rows):
                key = f"{m}.500-{i:02d}"
                if (row["profit"].shape != (500,) or row["use"].shape != (m, 500)
                        or row["limit"].shape != (m,) or key not in best or best[key] <= 0):
                    raise ValueError(f"invalid 500-item instance or missing reference at {key}")
                self.instances[key] = dict(row, best=best[key])


def split(keys):
    """Match the original split by file and ten-instance tightness block."""
    ids = {"A": [], "B": []}
    for m in FILES.values():
        for start in (0, 10, 20):
            block = [f"{m}.500-{i:02d}" for i in range(start, start + 10)]
            block.sort(key=lambda k: hashlib.sha256((SALT + k).encode()).digest())
            for i, name in enumerate(ids):
                ids[name].extend(block[i::2])
    if sorted(ids["A"] + ids["B"]) != sorted(keys):
        raise ValueError("unexpected 500-item instance set")
    return ids


def load():
    ledger = Ledger(PACKAGE / "ledger/main.jsonl")
    if roles.check("knapsack", ledger) != "source":
        raise PermissionError("knapsack must be released to source")
    env = LargeKnapsack()
    ids = split(env.instance_ids())
    panels = {name: [Problem(key, env) for key in keys] for name, keys in ids.items()}
    return panels, dict(ids=ids, ids_sha256=digest(ids), manifests=env.manifests, salt=SALT, tau=TAU)
