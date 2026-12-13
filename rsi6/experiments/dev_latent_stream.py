"""Replay the two interleaved prediction streams fixed in results/latent_stream/PLAN.md."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import fmean
from time import process_time

import numpy as np

from rsi6 import environments, fetch
from rsi6.experiments import paired
from rsi6.kernel import roles, run
from rsi6.kernel.environment import split
from rsi6.kernel.ledger import Ledger, digest
from rsi6.kernel.problem import Meter, view
from rsi6.learner import designs, plug


PACKAGE = Path(__file__).resolve().parents[1]
DOMAINS = ("forecasting", "regression")
ARMS = ("full", "meta_only", "weights_only", "reset", "ridge")
SEED = 20261211
EPISODES = 6
SUPPORT = 6
FRESH = 3
FIELDS = {"predict.diff": 1, "predict.attrs": 0}


def tasks(env):
    count = 2 * EPISODES
    train, fresh = split(env, count * SUPPORT, count * FRESH)
    if (len(train) != count * SUPPORT or len(fresh) != count * FRESH
            or len(set(train + fresh)) != count * (SUPPORT + FRESH)
            or set(map(env.group, train)) & set(map(env.group, fresh))):
        raise ValueError(f"incomplete or overlapping support and query pools for {env.name}")
    return [dict(domain=env.name, support=train[i * SUPPORT:(i + 1) * SUPPORT],
                 fresh=fresh[i * FRESH:(i + 1) * FRESH]) for i in range(count)]


def make_learner(arm, proposal):
    if arm == "ridge":
        return designs.make(plug.incumbent("d1") | FIELDS)
    learner = plug.make(proposal)
    if arm == "meta_only":
        learner.use_memory = False
    if arm == "weights_only":
        learner.learn_policy = False
    return learner


def measure(env, task, learner, memory):
    """One support-only update, followed by evaluation through target-free views."""
    seed = task["seed"]
    training = Meter(0)
    problems = [env.problem(i, training, run._seed(seed, env.name, i, "relabel"), True)[0]
                for i in task["support"]]
    training.limit = run.BUDGET["train"] * sum(p.construction_units() for p in problems)
    rng = np.random.default_rng(run._seed(seed, env.name, "acquire"))
    # Checkpoint round trips isolate ablation arms, resumed episodes and diagnostic probes.
    parent = json.loads(json.dumps(memory, allow_nan=False))
    started = process_time()
    cap, child, report = learner.acquire([view(p) for p in problems], rng, parent)
    acquire_cpu = process_time() - started
    # A valid episode can keep the anchor when every candidate loses on validation.
    if training.used > training.limit or not report["iterations"]:
        raise ValueError(f"failed training or exceeded meter for {env.name} at seed {seed}")
    scores = []
    used = limit = apply_cpu = 0.0
    for i in task["fresh"]:
        meter = Meter(0)
        problem, decode = env.problem(i, meter, run._seed(seed, env.name, i, "relabel"), False)
        if problem.has_feedback() or run.layout(problem) != run.layout(problems[0]):
            raise ValueError(f"invalid evaluation view for {i}")
        meter.limit = run._test_limit(problem, run.BUDGET)
        rng = np.random.default_rng(run._seed(seed, env.name, i, "apply"))
        started = process_time()
        answer = learner.apply(cap, view(problem), rng)
        apply_cpu += process_time() - started
        if meter.used > meter.limit or not run._valid(problem, answer):
            raise ValueError(f"invalid prediction or exceeded meter for {i}")
        scores.append(float(env.score(i, decode(answer))))
        used += meter.used
        limit += meter.limit
    result = dict(scores=scores, mean=fmean(scores), memory_in=digest(memory), memory_out=digest(child),
                  cpu=dict(acquire=acquire_cpu, apply=apply_cpu),
                  units=dict(train=training.used, train_limit=training.limit, apply=used, apply_limit=limit))
    if "actions" in report:
        result.update({k: report[k] for k in ("actions", "transferred", "reward", "rank", "admitted")})
    for key in ("evidence_weight", "evidence_skipped"):
        if key in report:
            result[key] = report[key]
    return result, child


def summarize(rows):
    result = {}
    for arm in ARMS:
        records = [row["arms"][arm] for row in rows]
        actions = Counter(action for rec in records for action in rec.get("actions", []))
        result[arm] = dict(score=fmean(rec["mean"] for rec in records),
                           cpu_seconds=sum(sum(rec["cpu"].values()) for rec in records),
                           units=sum(rec["units"]["train"] + rec["units"]["apply"] for rec in records),
                           actions=dict(actions), transfers=sum(rec.get("transferred", False) for rec in records),
                           admissions=sum(rec.get("admitted", False) for rec in records))
    for arm in ARMS[1:]:
        result[arm]["full_minus_control"] = result["full"]["score"] - result[arm]["score"]
    return result


def panel(index, envs, pools, proposal):
    order = DOMAINS if index == 0 else DOMAINS[::-1]
    tasks_here = [pools[domain][i] for i in range(index * EPISODES, (index + 1) * EPISODES)
                  for domain in order]
    states = dict.fromkeys(ARMS)
    rows = []
    for step, task in enumerate(tasks_here):
        task = dict(task, seed=SEED + 100 * index + step)
        env = envs[task["domain"]]
        offset = step % len(ARMS)
        arms = {}
        for arm in ARMS[offset:] + ARMS[:offset]:
            parent = None if arm == "reset" else states[arm]
            arms[arm], states[arm] = measure(env, task, make_learner(arm, proposal), parent)
        rows.append(dict(task=task, arms=arms))

    summary, probes, differences = {}, {}, {arm: {} for arm in ARMS[1:]}
    for domain in DOMAINS:
        subset = [row for row in rows if row["task"]["domain"] == domain]
        summary[domain] = summarize(subset)
        for arm in ARMS[1:]:
            differences[arm][domain] = [
                row["arms"]["full"]["mean"] - row["arms"][arm]["mean"] for row in subset]
        task = subset[0]["task"]
        cold, _ = measure(envs[domain], task, make_learner("full", proposal), None)
        warm, _ = measure(envs[domain], task, make_learner("full", proposal), states["full"])
        probes[domain] = dict(task=task, cold=cold, final=warm, final_minus_cold=warm["mean"] - cold["mean"])
    return dict(episodes=rows, summary=summary, reacquisition=probes, checkpoint=states["full"],
                paired={arm: paired.sign_flip(values) for arm, values in differences.items()})


def evaluate():
    ledger = Ledger(PACKAGE / "ledger/main.jsonl")
    if any(roles.check(domain, ledger) != "source" for domain in DOMAINS):
        raise PermissionError("both prediction categories must have source status")
    envs = {name: environments.load(name) for name in DOMAINS}
    pools = {name: tasks(env) for name, env in envs.items()}
    proposal = plug.version("latent_stream") | FIELDS
    panels = {name: panel(i, envs, pools, proposal) for i, name in enumerate(("A", "B"))}
    pvalues = {f"{name}/{arm}": test["p"] for name, record in panels.items()
               for arm, test in record["paired"].items()}
    manifests = {name: digest(json.loads(Path(fetch.manifest_path(name)).read_text(encoding="utf-8")))
                 for name in DOMAINS}
    source = Path(plug.file_of(proposal["design"])).read_text(encoding="utf-8").encode("utf-8")
    return dict(purpose="development, matched in units only", ledger=ledger.head(), manifests=manifests,
                seed=SEED, proposal=proposal, source_lf_sha256=hashlib.sha256(source).hexdigest(),
                panels=panels, holm=paired.holm(pvalues))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    result = json.dumps(evaluate(), allow_nan=False, separators=(",", ":"))
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        output.write(result + "\n")
