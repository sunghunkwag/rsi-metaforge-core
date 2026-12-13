"""Paired G16 to G24 measurements and a separate fresh allocation check."""
from numbers import Real

import numpy as np

from rsi6.experiments import paired, transfer_reading
from rsi6.experiments.optimizer_reading import _window
from rsi6.experiments.transfer_reading import EPSILON, PANELS


START, END = 16, 24
GENERATIONS = END - START
ARMS = ("full", "plain", "ordinary", "restart", "frozen", "accelerated")
CONTROLS = ARMS[1:]
CLASSES = ("digits", "chess")
ALLOCATION = ("bound", "feasible")
DOMAINS = (*CLASSES, *ALLOCATION)
PRIMARY = (*CLASSES, "bound")
PREVIOUS = 588


def _validate(scores, prefix, confirmation):
    if set(scores) != set(ARMS):
        raise ValueError(f"{prefix} needs all six arms")
    arms = {a: np.asarray(scores[a], dtype=float) for a in ARMS}
    full = arms["full"]
    count = 1 if confirmation else GENERATIONS + 1
    if full.ndim != 2 or full.shape[0] != count or not full.shape[1]:
        raise ValueError(f"{prefix} needs {count} generations on a nonempty panel")
    if any(v.shape != full.shape or not np.isfinite(v).all() for v in arms.values()):
        raise ValueError(f"{prefix} needs matched finite scores by item")
    if not confirmation and not np.all(arms["frozen"] == full[0]):
        raise ValueError(f"{prefix} frozen scores must reproduce G16 on every item")
    return arms


def _compare(arms, prefix, tests, confirmation):
    full = arms["full"]
    deltas = {f"G{START+i}-G{START+i-1}": full[i] - full[i-1] for i in range(1, len(full))}
    # In development full G16 is the frozen control, so it consumes just one slot.
    deltas.update({a: full[-1] - arms[a][-1] for a in CONTROLS})
    pvalues = transfer_reading._sign_flips(np.column_stack(list(deltas.values())))
    rows = {}
    for (name, values), p in zip(deltas.items(), pvalues):
        wins = int(np.count_nonzero(values > EPSILON))
        losses = int(np.count_nonzero(values < -EPSILON))
        key = "endpoint" if name == "frozen" and not confirmation else name
        tests[f"{prefix}/{key}"] = rows[name] = dict(gain=float(values.mean()), wins=wins,
                                                     losses=losses, ties=len(values)-wins-losses,
                                                     p=float(p))
    return dict(n=full.shape[1], means={a: v.mean(axis=1).tolist() for a, v in arms.items()},
                steps=[rows[f"G{i}-G{i-1}"] for i in range(START+1, START+len(full))],
                endpoint=rows["frozen"], controls={a: rows[a] for a in CONTROLS})


def _joint(rows):
    positive = all(r["gain"] > EPSILON for r in rows)
    return dict(joint_positive=positive, joint_significant=positive and all(r["rejected"] for r in rows))


def _read(scores, prior, confirmation):
    metrics = ALLOCATION if confirmation else DOMAINS
    if set(scores) != set(PANELS) or any(set(row) != set(metrics) for row in scores.values()):
        raise ValueError("missing or unexpected panels or measurements")
    if len(prior) < PREVIOUS or any(
            not isinstance(k, str) or not isinstance(v, dict) or not isinstance(v.get("p"), Real)
            or not 0 <= v["p"] <= 1 for k, v in prior.items()):
        raise ValueError("expected at least 588 previous raw p-values in [0, 1]")
    arms = {(p, d): _validate(scores[p][d], f"{p}/{d}", confirmation) for p in PANELS for d in metrics}
    if any(arms[p, "bound"]["full"].shape != arms[p, "feasible"]["full"].shape for p in PANELS):
        raise ValueError("bound and feasible require the same allocation instances")
    tests = {}
    panels = {p: {d: _compare(arms[p, d], f"{p}/{d}", tests, confirmation) for d in metrics}
              for p in PANELS}
    raw = {"prior/" + k: float(v["p"]) for k, v in prior.items()}
    raw.update({k: v["p"] for k, v in tests.items()})
    adjusted = paired.holm(raw)
    for k, row in tests.items():
        row.update(adjusted[k])

    domains = {}
    for d in metrics:
        domains[d] = {}
        for a in CONTROLS:
            rows = {p: panels[p][d]["controls"][a] for p in PANELS}
            domains[d][a] = dict(gains={p: row["gain"] for p, row in rows.items()},
                                 **_joint(rows.values()))
    gate = [domains[d]["accelerated"] for d in ALLOCATION]
    return dict(panels=panels, domains=domains, allocation_passed=all(g["joint_positive"] for g in gate),
                allocation_significant=all(g["joint_significant"] for g in gate), holm=adjusted,
                method=dict(test="two-sided paired sign flip per query or instance", correction="Holm",
                            seed=transfer_reading.SEED, resamples=transfer_reading.RESAMPLES, alpha=.05,
                            epsilon=EPSILON, previous=len(prior), family_size=len(raw)))


def reading(scores, prior):
    """Intersect the two panels and three primary domains before counting a run."""
    result = _read(scores, prior, confirmation=False)
    cells = result["panels"]
    result["retention_passed"] = all(cells[p][d]["endpoint"]["gain"] >= 0
                                     for p in PANELS for d in CLASSES)
    result["transitions"] = [
        dict(generation=START+i+1,
             **_joint([cells[p][d]["steps"][i] for p in PANELS for d in PRIMARY]))
        for i in range(GENERATIONS)]
    for flag, length_key, window_key in (
            ("joint_positive", "longest_common_streak", "window"),
            ("joint_significant", "longest_significant_streak", "significant_window")):
        length, window = _window(t[flag] for t in result["transitions"])
        result[length_key] = length
        result[window_key] = [START + g for g in window] if window else None
    return result


def confirm(scores, prior):
    """Compare only G24 on fresh allocations, carrying the earlier tests forward."""
    return _read(scores, prior, confirmation=True)
