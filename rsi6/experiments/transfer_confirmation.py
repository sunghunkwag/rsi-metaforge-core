"""Fixed additional inputs for the previously trained prediction policies."""
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6 import fetch
from rsi6.environments.forecasting import Forecasting, MAX_HISTORY, _rows
from rsi6.environments.regression import N_OBSERVED, N_QUERIES, Regression
from rsi6.experiments.transfer_panels import (
    DOMAINS, M4_COUNTS, OLD_COUNT, OLD_SALT, PACKAGE, PANELS, SALT,
    SLOW_FREQUENCIES, Task, interleave, query_indices, ranked,
)
from rsi6.kernel import roles
from rsi6.kernel.environment import relabel
from rsi6.kernel.ledger import Ledger, digest


def new_series(source):
    env = Forecasting()
    seen = {key for p in PANELS for side in ("train", "test")
            for key in source["ids"][p]["forecasting"][side]}
    training_groups = set(source["forecasting"]["train_groups"])
    strata = {name: [] for name in PANELS}
    count = 2 * M4_COUNTS["test"]
    for frequency, (horizon, _) in SLOW_FREQUENCIES.items():
        history, future = [_rows(fetch.path("forecasting", f"{frequency}-{part}.csv"))
                           for part in ("train", "test")]
        excluded = set(env.instance_ids()) | set(ranked(history, OLD_SALT)[:OLD_COUNT])
        keys = [key for key in ranked(history.keys() - excluded)
                if env.group(key) not in training_groups]
        if len(keys) < 2 * count or not set(keys[:count]).issubset(seen):
            raise ValueError("original evaluation prefix or available series changed")
        for i, name in enumerate(PANELS):
            rows = []
            for key in keys[count + i:2 * count:2]:
                y = np.asarray(history[key][-MAX_HISTORY:], dtype=float)
                target = np.asarray(future[key], dtype=float)
                if key in seen or target.shape != (horizon,) or not len(y):
                    raise ValueError(f"invalid confirmation series {key}")
                seen.add(key)
                time = np.arange(len(y) + horizon, dtype=float)[:, None]
                rows.append(Task(key, env.group(key), time[:len(y)], y, time[len(y):], target, True))
            strata[name].append(rows)
    return {name: interleave(parts) for name, parts in strata.items()}


def new_indices(validation, test, old_queries):
    previous = query_indices(validation, test, old_queries)
    seen = set(map(tuple, old_queries))
    seen.update(map(tuple, test[previous, :-1]))
    context = validation[2 * N_OBSERVED:3 * N_OBSERVED, :-1]
    if len(context) != N_OBSERVED or seen.intersection(map(tuple, context)):
        raise ValueError("new context overlaps earlier test inputs")
    seen.update(map(tuple, validation[:3 * N_OBSERVED, :-1]))
    chosen = []
    for index in range(2 * N_OBSERVED, len(test)):
        inputs = tuple(test[index, :-1])
        if inputs not in seen:
            chosen.append(index)
            seen.add(inputs)
            if len(chosen) == N_QUERIES:
                return chosen
    raise ValueError("too few distinct confirmation rows")


def new_law_rows(env, key):
    tier, filename = env.laws[key]
    if tier != "medium":
        raise ValueError("unexpected training law in the evaluation panel")
    validation, test = [np.loadtxt(fetch.path("regression", f"{tier}/{part}/{filename}"))
                        for part in ("val", "test")]
    indices = new_indices(validation, test, env._load(key)[2])
    context = validation[2 * N_OBSERVED:3 * N_OBSERVED]
    query = test[indices]
    seed = int.from_bytes(hashlib.sha256((SALT + key).encode()).digest()[:8], "big")
    width = context.shape[1] - 1
    columns, _ = relabel(np.random.default_rng(seed), width)

    def inputs(rows):
        return np.pad(rows[:, columns], ((0, 0), (0, env.width - width)))

    task = Task(key, tier, inputs(context), context[:, -1].copy(), inputs(query), query[:, -1].copy(), False)
    return task, indices


def load(source):
    ledger = Ledger(PACKAGE / "ledger/main.jsonl")
    for domain in DOMAINS:
        if roles.check(domain, ledger) != "source":
            raise PermissionError("both domains must be released to source")
        manifest = json.loads(Path(fetch.manifest_path(domain)).read_bytes())
        if digest(manifest) != source["manifests"][domain]:
            raise ValueError("data manifest changed")
    forecasts, env = new_series(source), Regression()
    panels, indices = {}, {}
    for name in PANELS:
        laws = []
        for key in source["ids"][name]["regression"]["test"]:
            if key in indices:
                raise ValueError("duplicate confirmation law")
            task, indices[key] = new_law_rows(env, key)
            laws.append(task)
        panels[name] = dict(forecasting=forecasts[name], regression=laws)
    ids = {name: {d: [task.key for task in rows] for d, rows in panel.items()}
           for name, panel in panels.items()}
    return panels, dict(ids=ids, index_sha256=digest(indices), ids_sha256=digest(ids),
                        context=[512, 768], test_start=512, manifest_digests=source["manifests"])
