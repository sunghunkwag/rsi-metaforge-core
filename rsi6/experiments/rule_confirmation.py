"""Unused M4 series and fresh SRSD queries on the same laws and contexts."""
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6 import fetch
from rsi6.environments.forecasting import Forecasting, MAX_HISTORY, _rows
from rsi6.environments.regression import N_QUERIES, Regression
from rsi6.experiments import meta_holdout as prior
from rsi6.experiments.transfer_panels import (
    DOMAINS, M4_COUNTS, OLD_COUNT, OLD_SALT, PACKAGE, PANELS, SALT,
    SLOW_FREQUENCIES, Task, interleave, query_indices, ranked,
)
from rsi6.kernel import roles
from rsi6.kernel.environment import relabel
from rsi6.kernel.ledger import Ledger, digest


PER_FREQUENCY = 177
IDS = "b2052938058b3d6fab5eebf4399228ea1a5be36baf81941bba1d057599617b53"
INDICES = "76d77af562b43af2e3dc967e3e8660d2987967085bb39ec5bdf75a4beca752d1"


def previous(source, folder, fit, reading):
    root = PACKAGE / "results" / folder
    frozen = json.loads((root / fit).read_bytes())
    result = json.loads((root / reading).read_bytes())
    info = result["source"]
    if (frozen.pop("digest") != result["fit_digest"] or digest(frozen) != result["fit_digest"]
            or source != frozen["source"] or digest(info["ids"]) != info["ids_sha256"]):
        raise ValueError("earlier input records disagree")
    return info


def series(source, second, third):
    env = Forecasting()
    groups = set(source["forecasting"]["train_groups"])
    earlier = {name: (source["ids"][name]["forecasting"]["test"]
                      + second["ids"][name]["forecasting"] + third["ids"][name]["forecasting"])
               for name in PANELS}
    seen = {key for keys in earlier.values() for key in keys}
    seen.update(key for name in PANELS for key in source["ids"][name]["forecasting"]["train"])
    strata = {name: [] for name in PANELS}
    start = len(PANELS) * (2 * M4_COUNTS["test"] + prior.PER_FREQUENCY)
    stop = start + len(PANELS) * PER_FREQUENCY
    for freq, (horizon, _) in SLOW_FREQUENCIES.items():
        history, future = [_rows(fetch.path("forecasting", f"{freq}-{part}.csv"))
                           for part in ("train", "test")]
        excluded = set(env.instance_ids()) | set(ranked(history, OLD_SALT)[:OLD_COUNT])
        keys = [key for key in ranked(history.keys() - excluded) if env.group(key) not in groups]
        if len(keys) < stop:
            raise ValueError("insufficient unused series")
        for i, name in enumerate(PANELS):
            if [key for key in earlier[name] if key in history] != keys[i:start:2]:
                raise ValueError("earlier forecasting panel order changed")
            rows = []
            for key in keys[start + i:stop:2]:
                y = np.asarray(history[key][-MAX_HISTORY:], dtype=float)
                target = np.asarray(future[key], dtype=float)
                if key in seen or target.shape != (horizon,) or not len(y):
                    raise ValueError(f"invalid confirmation series {key}")
                seen.add(key)
                time = np.arange(len(y) + horizon, dtype=float)[:, None]
                rows.append(Task(key, env.group(key), time[:len(y)], y, time[len(y):], target, True))
            strata[name].append(rows)
    return {name: interleave(parts) for name, parts in strata.items()}


def fresh_indices(validation, test, kernel_queries):
    first = query_indices(validation, test, kernel_queries)
    third, second = prior.holdout_indices(validation, test, kernel_queries)
    seen = set(map(tuple, validation[:, :-1]))
    seen.update(map(tuple, kernel_queries))
    seen.update(map(tuple, test[first + second + third, :-1]))
    chosen = []
    for index, row in enumerate(test[:, :-1]):
        key = tuple(row)
        if key not in seen:
            seen.add(key)
            chosen.append(index)
            if len(chosen) == N_QUERIES:
                return chosen, second, third
    raise ValueError("insufficient distinct unused queries")


def law_rows(env, key):
    tier, filename = env.laws[key]
    if tier != "medium":
        raise ValueError("training law in confirmation")
    validation, test = [np.loadtxt(fetch.path("regression", f"{tier}/{part}/{filename}"))
                        for part in ("val", "test")]
    indices, second, third = fresh_indices(validation, test, env._load(key)[2])
    context = validation[prior.CONTEXT_START:prior.CONTEXT_END]
    query = test[indices]
    seed = int.from_bytes(hashlib.sha256((SALT + key).encode()).digest()[:8], "big")
    width = context.shape[1] - 1
    columns, _ = relabel(np.random.default_rng(seed), width)

    def inputs(rows):
        return np.pad(rows[:, columns], ((0, 0), (0, env.width - width)))

    task = Task(key, tier, inputs(context), context[:, -1].copy(), inputs(query), query[:, -1].copy(), False)
    return task, indices, second, third


def load(source):
    ledger = Ledger(PACKAGE / "ledger/main.jsonl")
    if any(roles.check(d, ledger) != "source" for d in DOMAINS):
        raise PermissionError("both domains must be released to source")
    for domain in DOMAINS:
        manifest = json.loads(Path(fetch.manifest_path(domain)).read_bytes())
        if digest(manifest) != source["manifests"][domain]:
            raise ValueError("data manifest changed")
    second = previous(source, "skill_transfer", "policies.json", "confirmation.json")
    third = previous(source, "update_rule", "rules.json", "scores.json")
    forecasts, env = series(source, second, third), Regression()
    panels, chosen, repeat, old = {}, {}, {}, {}
    for name in PANELS:
        keys = source["ids"][name]["regression"]["test"]
        if any(keys != info["ids"][name]["regression"] for info in (second, third)):
            raise ValueError("earlier law assignment changed")
        laws = []
        for key in keys:
            if key in chosen:
                raise ValueError("duplicate confirmation law")
            task, chosen[key], repeat[key], old[key] = law_rows(env, key)
            laws.append(task)
        panels[name] = dict(forecasting=forecasts[name], regression=laws)
    if digest(repeat) != second["index_sha256"] or digest(old) != third["index_sha256"]:
        raise ValueError("earlier query inputs changed")
    ids = {name: {d: [task.key for task in rows] for d, rows in panel.items()}
           for name, panel in panels.items()}
    if digest(ids) != IDS or digest(chosen) != INDICES:
        raise ValueError("confirmation inputs changed")
    return panels, dict(ids=ids, ids_sha256=IDS, index_sha256=INDICES, test_start=0,
                        context=[prior.CONTEXT_START, prior.CONTEXT_END], query_count=N_QUERIES,
                        manifests=source["manifests"])
