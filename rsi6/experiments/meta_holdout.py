"""Third evaluation input block for the learning-rule study."""
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6 import fetch
from rsi6.environments.forecasting import Forecasting, MAX_HISTORY, _rows
from rsi6.environments.regression import N_QUERIES, Regression
from rsi6.experiments.transfer_confirmation import new_indices
from rsi6.experiments.transfer_panels import (
    DOMAINS, M4_COUNTS, OLD_COUNT, OLD_SALT, PACKAGE, PANELS, SALT,
    SLOW_FREQUENCIES, Task, interleave, query_indices, ranked,
)
from rsi6.kernel import roles
from rsi6.kernel.environment import relabel
from rsi6.kernel.ledger import Ledger, digest


CONTEXT_START = 768
CONTEXT_END = 1000
PER_FREQUENCY = 512


def series(source, repeat):
    env = Forecasting()
    groups = set(source["forecasting"]["train_groups"])
    seen = {key for name in PANELS for side in ("train", "test")
            for key in source["ids"][name]["forecasting"][side]}
    seen.update(key for name in PANELS for key in repeat["ids"][name]["forecasting"])
    strata = {name: [] for name in PANELS}
    block = len(PANELS) * M4_COUNTS["test"]
    start = 2 * block
    stop = start + len(PANELS) * PER_FREQUENCY
    for frequency, (horizon, _) in SLOW_FREQUENCIES.items():
        history, future = [_rows(fetch.path("forecasting", f"{frequency}-{part}.csv"))
                           for part in ("train", "test")]
        excluded = set(env.instance_ids()) | set(ranked(history, OLD_SALT)[:OLD_COUNT])
        keys = [key for key in ranked(history.keys() - excluded) if env.group(key) not in groups]
        if len(keys) < stop:
            raise ValueError("insufficient extra series")
        for i, name in enumerate(PANELS):
            primary = source["ids"][name]["forecasting"]["test"]
            second = repeat["ids"][name]["forecasting"]
            if ([key for key in primary if key in history] != keys[i:block:2]
                    or [key for key in second if key in history] != keys[block + i:start:2]):
                raise ValueError("earlier forecasting panel order changed")
            rows = []
            for key in keys[start + i:stop:2]:
                y = np.asarray(history[key][-MAX_HISTORY:], dtype=float)
                target = np.asarray(future[key], dtype=float)
                if key in seen or target.shape != (horizon,) or not len(y):
                    raise ValueError(f"invalid new series {key}")
                seen.add(key)
                time = np.arange(len(y) + horizon, dtype=float)[:, None]
                rows.append(Task(key, env.group(key), time[:len(y)], y, time[len(y):], target, True))
            strata[name].append(rows)
    return {name: interleave(parts) for name, parts in strata.items()}


def holdout_indices(validation, test, kernel_queries):
    first = query_indices(validation, test, kernel_queries)
    second = new_indices(validation, test, kernel_queries)
    seen = set(map(tuple, kernel_queries))
    seen.update(map(tuple, test[first + second, :-1]))
    context = validation[CONTEXT_START:CONTEXT_END, :-1]
    if len(context) != CONTEXT_END - CONTEXT_START or seen.intersection(map(tuple, context)):
        raise ValueError("incomplete context or previously evaluated inputs")
    seen.update(map(tuple, validation[:, :-1]))
    selected = []
    for index in range(CONTEXT_START, len(test)):
        inputs = tuple(test[index, :-1])
        if inputs not in seen:
            seen.add(inputs)
            selected.append(index)
            if len(selected) == N_QUERIES:
                return selected, second
    raise ValueError("insufficient distinct new inputs")


def law_rows(env, key):
    tier, filename = env.laws[key]
    if tier != "medium":
        raise ValueError("training law in evaluation panel")
    validation, test = [np.loadtxt(fetch.path("regression", f"{tier}/{part}/{filename}"))
                        for part in ("val", "test")]
    indices, previous = holdout_indices(validation, test, env._load(key)[2])
    context = validation[CONTEXT_START:CONTEXT_END]
    query = test[indices]
    seed = int.from_bytes(hashlib.sha256((SALT + key).encode()).digest()[:8], "big")
    width = context.shape[1] - 1
    columns, _ = relabel(np.random.default_rng(seed), width)

    def inputs(rows):
        return np.pad(rows[:, columns], ((0, 0), (0, env.width - width)))

    task = Task(key, tier, inputs(context), context[:, -1].copy(), inputs(query), query[:, -1].copy(), False)
    return task, indices, previous


def load(source):
    ledger = Ledger(PACKAGE / "ledger/main.jsonl")
    for domain in DOMAINS:
        if roles.check(domain, ledger) != "source":
            raise PermissionError("both domains must be released to source")
        manifest = json.loads(Path(fetch.manifest_path(domain)).read_bytes())
        if digest(manifest) != source["manifests"][domain]:
            raise ValueError("data manifest changed")
    folder = PACKAGE / "results/skill_transfer"
    frozen = json.loads((folder / "policies.json").read_bytes())
    confirmation = json.loads((folder / "confirmation.json").read_bytes())
    repeat = confirmation["source"]
    if (source != frozen["source"] or confirmation["fit_digest"] != frozen["digest"]
            or digest(repeat["ids"]) != repeat["ids_sha256"]):
        raise ValueError("earlier input records disagree")
    forecasts, env = series(source, repeat), Regression()
    panels, indices, previous = {}, {}, {}
    for name in PANELS:
        keys = source["ids"][name]["regression"]["test"]
        if keys != repeat["ids"][name]["regression"]:
            raise ValueError("earlier law assignment changed")
        laws = []
        for key in keys:
            if key in indices:
                raise ValueError("duplicate evaluation law")
            task, indices[key], previous[key] = law_rows(env, key)
            laws.append(task)
        panels[name] = dict(forecasting=forecasts[name], regression=laws)
    if digest(previous) != repeat["index_sha256"]:
        raise ValueError("earlier query indices changed")
    ids = {name: {domain: [task.key for task in rows] for domain, rows in panel.items()}
           for name, panel in panels.items()}
    return panels, dict(ids=ids, ids_sha256=digest(ids), index_sha256=digest(indices),
                        context=[CONTEXT_START, CONTEXT_END], test_start=CONTEXT_START,
                        query_count=N_QUERIES, manifests=source["manifests"])
