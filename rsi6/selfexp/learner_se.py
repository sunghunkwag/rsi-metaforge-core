"""The learner that expects itself (study of 2026-12-08).

It is the incumbent (``d1``) with a model of two things about itself. The model is a file of this
folder; nothing is in it that a person wrote down about any kind of problem: it is made from the
learner's own verified runs (``rsi6/selfexp/consolidate.py``).

* **Where its learning ends.** A short list of *ends*: for each kind on which its learning
  verifiably paid, the weights that learning moved, by descriptor name, and where they ended. On
  a new kind, before it learns, the learner tries these ends on its held-back problems against
  the incumbent's starting weights, the same random numbers for all (**the first check**): every
  end that changes a weight of this kind on half of the held-back problems, the best of them on
  the other half, within ``FIRST_SHARE`` of the training units. If the model's rule for that
  evidence says so, the search starts at that end.
* **Whether to believe what it learned.** The incumbent keeps what it learned if it beats the
  start on the held-back problems, one rule for every kind. This learner compares the two under
  the same random numbers, adds the training problems its search drew least recently for as long
  as the units the incumbent leaves unused allow, and asks the model's gate.

Without a model file there are no ends and the gate is the incumbent's rule; the search is then
the incumbent's search, draw for draw (what this learner adds takes its random numbers from a
stream of its own and its units from what the incumbent reserves and does not use).

``START``, ``MODE`` and ``SEARCH`` are for verification only: the loop makes the learner start
where it is told and deploy what it is told, whatever its evidence says, because a model learns
whether its beliefs were right only from runs in which it did not act on them. The report carries
the evidence, the decisions and the weights.

Without a capability, with a known starting answer, with memory handed in, and in the prediction
form, it is ``d1``.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner import learner as base
from rsi6.learner.learner import Layout, construct, _key

HERE = os.path.dirname(os.path.abspath(__file__))
EXTRA = 8                      # at most this many training problems beside the held-back ones in the last comparison
FIRST_SHARE = 0.10             # the first check may use at most this share of the training units on the ends it tries
BLANK = {"ends": [], "start": None, "gate": None}


def load(name: str, expected: str) -> dict:
    path = os.path.join(HERE, name)
    with open(path, "rb") as handle:
        raw = handle.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != expected:
        raise ValueError(f"{path}: the model's file has the hash {sha}, not {expected}")
    return json.loads(raw)


def sign(a, b) -> int:
    """+1 if the key ``a`` is better (smaller) than ``b``, -1 if worse, 0 if they are equal."""
    ta, tb = (float(a[0]), float(a[1])), (float(b[0]), float(b[1]))
    return 1 if ta < tb else (-1 if ta > tb else 0)


def believe(rule: dict | None, evidence: float) -> bool:
    """Whether to start at the end the first check found: the model's threshold on the mean sign of that end
    against the incumbent's start on the held-back problems. Without a rule: never."""
    return rule is not None and rule.get("threshold") is not None and evidence >= float(rule["threshold"])


def decide(gate: dict | None, evidence: dict) -> tuple:
    """``(decision, predicted gain)``: ``"start"`` or ``"learned"``. Without a gate: the incumbent's rule (more
    held-back problems won than lost)."""
    if gate is None:
        return ("learned" if evidence["held"] > 0 else "start"), None
    predicted = float(gate["learned"]["intercept"]
                      + sum(c * float(evidence[name]) for c, name in zip(gate["learned"]["coef"], gate["features"])))
    return ("learned" if predicted > 0.0 else "start"), predicted


class SelfExpecting(base.Learner):
    MODEL = None               # the model's file in this folder; None: the blank model
    EXPECTED = None            # its SHA-256
    START = None               # verification: after the first check, "p0" or "m" (its best end), whatever it found
    MODE = "normal"            # verification: "start" or "learned", whatever the evidence says
    SEARCH = True              # verification: False deploys the start without any search

    def __init__(self, version: dict):
        super().__init__(version)
        self.model = load(self.MODEL, self.EXPECTED) if self.MODEL else dict(BLANK)
        if self.MODE not in ("normal", "start", "learned") or self.START not in (None, "p0", "m"):
            raise ValueError(f"MODE {self.MODE!r}, START {self.START!r}")

    # ---- helpers ------------------------------------------------------------------------------------
    @staticmethod
    def _keys(problems, layouts, theta, seeds, shortlist) -> np.ndarray:
        """Keys of one policy on each problem, each problem under its own fixed random numbers."""
        out = np.zeros((len(problems), 2))
        for i, (P, lay) in enumerate(zip(problems, layouts)):
            totals, _ = construct(P, lay, theta, np.random.default_rng(seeds[i]), shortlist)
            out[i] = _key(totals, P)
        return out

    def _ends(self, lay0, p0) -> list:
        """``(index in the model, weights)`` of every end that changes a weight of this layout, each once."""
        out = []
        for k, end in enumerate(self.model["ends"]):
            vec = p0.copy()
            for i, name in enumerate(lay0.names):
                if name in end:
                    vec[i] = float(end[name])
            if not np.array_equal(vec, p0) and not any(np.array_equal(vec, other) for _, other in out):
                out.append((k, vec))
        return out

    def _first_check(self, held, held_lay, held_seeds, shortlist, keys_p0, ends, meter, report):
        """The end to start at, with its keys on the held-back problems, or ``(None, None)``. Stage one: every end,
        in the model's order, on the first half of the held-back problems, for as long as the share allows. Stage
        two: the best of them (by mean rank; the earlier wins a tie) on the other half."""
        half = (len(held) + 1) // 2
        cost_a = sum(self._cost(P, shortlist) for P in held[:half])
        cost_b = sum(self._cost(P, shortlist) for P in held[half:])
        allowed = FIRST_SHARE * meter.limit
        tried, keys_a, used = [], [], cost_b                             # stage two is paid for before stage one starts
        for k, vec in ends:
            if used + cost_a > allowed or meter.left() < 3.0 * (cost_a + cost_b):
                break
            keys_a.append(self._keys(held[:half], held_lay[:half], vec, held_seeds[:half], shortlist))
            tried.append((k, vec))
            used += cost_a
        report["first_check"] = {"ends": len(ends), "tried": [k for k, _ in tried]}
        if not tried:
            return None, None
        best = int(np.argmax(self._fitness(np.stack(keys_a))))            # the first of the best: the model's order
        k, vec = tried[best]
        keys = np.concatenate([keys_a[best], self._keys(held[half:], held_lay[half:], vec, held_seeds[half:], shortlist)])
        evidence = float(np.mean([sign(keys[i], keys_p0[i]) for i in range(len(held))]))
        report["first_check"].update(best=k, evidence=evidence)
        report["expectation_evidence"] = evidence
        return vec, keys

    # ---- acquiring ------------------------------------------------------------------------------------
    def _acquire_assign(self, problems, rng, memory):
        v = self.v
        if v["model.variant"] != "cem" or (v["transfer.on"] and memory.get("entries")):
            return super()._acquire_assign(problems, rng, memory)
        meter = problems[0].meter
        layouts = [Layout(P, v) for P in problems]
        lay0 = layouts[0]
        shortlist = int(v["shortlist"])
        n = len(problems)
        order = rng.permutation(n)                                     # the incumbent's split, from the incumbent's stream
        n_check = min(max(1, int(round(v["assess.holdback"] * n))), n - 1) if n > 1 else 0
        check, fit = order[:n_check], order[n_check:]
        # this learner's own random numbers: a stream of its own, so that the incumbent's stream is left as it was
        own = np.random.default_rng([int(x) for x in copy.deepcopy(rng).integers(2 ** 62, size=4)])
        seeds = [int(x) for x in own.integers(2 ** 62, size=n)]          # one fixed stream per training problem
        p0 = lay0.prior(v)
        ends = self._ends(lay0, p0)
        report = {"form": "assign", "descriptors": lay0.names, "fit": len(fit), "held_back": len(check), "iterations": 0,
                  "constructions": 0, "transferred": False, "failed": None, "start": "p0",
                  "mode": [self.START, self.MODE, bool(self.SEARCH)]}
        held = [problems[i] for i in check]
        held_lay = [layouts[i] for i in check]
        held_seeds = [seeds[i] for i in check]
        check_cost = sum(self._cost(P, shortlist) for P in held)
        used_before = meter.used
        start, start_keys, keys_p0 = p0, None, None
        try:
            if n_check and meter.left() >= 3.0 * check_cost:
                keys_p0 = start_keys = self._keys(held, held_lay, p0, held_seeds, shortlist)
                if ends:
                    vec, keys = self._first_check(held, held_lay, held_seeds, shortlist, keys_p0, ends, meter, report)
                    told = {"m": True, "p0": False}.get(self.START)
                    if vec is not None and (believe(self.model.get("start"), report["expectation_evidence"]) if told is None else told):
                        start, start_keys, report["start"] = vec, keys, "m"
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside the first check"
        # the incumbent reserves three checks and uses two; what the first check used comes out of that reserve (one
        # check is always kept for the last comparison), so a learner that tried no end has the incumbent's rounds
        reserve = max(3.0 * check_cost - (meter.used - used_before), check_cost)
        d = lay0.size
        mu, sigma = start.copy(), np.full(d, float(v["model.sigma"]))
        pop, batch = int(v["model.pop"]), min(int(v["model.batch"]), len(fit))
        n_elite = max(2, int(round(v["model.elite"] * pop)))
        best_theta = start.copy()
        fit_cost = np.array([self._cost(problems[i], shortlist) for i in fit])
        last_drawn = np.full(len(fit), -1)                             # the round in which the search last drew each problem
        try:
            while d > 0 and len(fit) > 0 and self.SEARCH:
                chosen = rng.choice(len(fit), size=batch, replace=False)
                if meter.left() - reserve < pop * fit_cost[chosen].sum():
                    break
                sub = [problems[fit[i]] for i in chosen]
                sub_lay = [layouts[fit[i]] for i in chosen]
                cands = mu + sigma * rng.standard_normal((pop, d))
                if v["model.keep_best"]:
                    cands[0] = mu
                keys = self._rollouts(sub, sub_lay, cands, rng, shortlist, meter)
                if keys is None:
                    break
                elite = cands[np.argsort(-self._fitness(keys), kind="stable")[:n_elite]]
                mu = elite.mean(axis=0)
                sigma = np.maximum(sigma * v["model.decay"], 0.02)
                last_drawn[chosen] = report["iterations"]
                report["iterations"] += 1
                report["constructions"] += len(cands) * len(sub)
                best_theta = mu.copy()
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside a construction"
        # ---- the evidence, and what the gate makes of it ---------------------------------------------------
        decision = "start"
        if not self.SEARCH:
            pass
        elif report["iterations"] == 0:
            report["failed"] = report["failed"] or "decide: the budget did not allow one round of learning"
        elif n_check == 0:
            decision = "learned"
        elif start_keys is None:
            report["failed"] = report["failed"] or "decide: no budget left for the held-back check"
        else:
            try:
                if meter.left() < check_cost:
                    report["failed"] = "decide: no budget left for the held-back check"
                else:
                    keys_l = self._keys(held, held_lay, best_theta, held_seeds, shortlist)
                    signs = [sign(keys_l[i], start_keys[i]) for i in range(n_check)]
                    extra, drawn = [], []
                    for j in np.argsort(last_drawn, kind="stable"):         # least recently drawn first; never drawn before all
                        i = int(fit[j])
                        if len(extra) >= EXTRA:
                            break
                        if meter.left() < 2.0 * fit_cost[j]:
                            continue
                        a = self._keys([problems[i]], [layouts[i]], best_theta, [seeds[i]], shortlist)[0]
                        b = self._keys([problems[i]], [layouts[i]], start, [seeds[i]], shortlist)[0]
                        extra.append(sign(a, b))
                        drawn.append(int(last_drawn[j]))
                    pooled = signs + extra
                    evidence = {"held": float(np.mean(signs)), "extra": float(np.mean(extra)) if extra else 0.0,
                                "n_extra": len(extra), "fresh_extra": sum(r < 0 for r in drawn), "pooled": float(np.mean(pooled)),
                                "z": float(np.sum(pooled) / math.sqrt(len(pooled))),
                                "rounds": math.log1p(report["iterations"]),
                                "moved": float(np.sqrt(np.mean(((best_theta - start) / float(v["model.sigma"])) ** 2))),
                                "from_m": float(report["start"] == "m")}
                    if report["start"] == "m":
                        evidence["held_p0"] = float(np.mean([sign(keys_l[i], keys_p0[i]) for i in range(n_check)]))
                    report["evidence"] = evidence
                    report["signs"] = {"held": signs, "extra": extra, "extra_last_drawn": drawn}
                    report["held_back_start"] = start_keys.mean(axis=0).tolist()
                    report["held_back_learned"] = keys_l.mean(axis=0).tolist()
                    decision, predicted = decide(self.model.get("gate"), evidence)
                    report["gate"] = {"decision": decision, "predicted": predicted}
                    if decision == "start" and self.MODE == "normal":
                        report["failed"] = "model: the gate kept the starting weights"
            except BudgetExhausted:
                report["failed"] = "decide: the budget ended inside the last check"
        if self.MODE != "normal" and self.SEARCH and report["iterations"] > 0:
            decision = self.MODE
        report["decision"] = decision
        report["learned"] = decision != "start"
        report["weights"] = lay0.weights(best_theta)
        report["start_weights"] = lay0.weights(start)
        capability = {"kind": "assign", "weights": lay0.weights(start if decision == "start" else best_theta),
                      "learned": decision != "start"}
        return capability, report
