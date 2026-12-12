"""Lemma invention, attempt 2: candidates kept by their measured use in search (Track A; instruction 34).

Domain-independent, like ``invention.py``, whose fragments, anti-unification and lemma statements it uses unchanged.
Nothing here names a domain.

**Why.** Attempt 1 (``rsi6/results/lemma_invention_20261211/``) kept every shape that recurred in at least two of the
system's own solutions, ranked by the steps it would have saved in them (retrospective compression). Its records show
the cost of that rule: with the model held fixed, the 28 lemmas moved the generation's reach by one theorem, and 35 of
their 53 citations re-solved the very problems they were made from. Nothing in the rule asked whether a lemma helps
on a problem it was not made from. That is the utility problem of learned macro-operators (Minton, 1988): what
compresses past solutions need not pay on new problems, and the remedy is to measure each one's utility on other
problems and keep only those that pay.

**The selection of attempt 2.**

1. *Candidates* (``pool``): one per fragment shape of the solutions (2 to ``max_steps`` steps; a shape seen in one
   solution is a candidate too), its instances anti-unified into the most general statement they share
   (``invention.build_lemma``), with attempt 1's filters: at most ``max_holes`` premises, a conclusion that is not one
   of them, and a statement not already in the library. Shapes that give the same statement (up to names and premise
   order) give one candidate, made from the shape with the larger support (then the smaller shape text); its sources
   are every solution any of those shapes occurs in.
2. *A trial.* The domain solves its training problems once with every candidate in the library (``trial``: for each
   problem, whether it was solved, at what cost, and which candidates the solution cites), and once without them
   (``baseline``).
3. *Utility* (``utility``): the number of training problems, other than the candidate's sources, whose solution in the
   trial cites the candidate and which the baseline did not solve, or solved at a greater cost. A citation is
   required: adding statements also changes which problems are solved without being used (attempt 1's random
   fragments moved ten problems without being cited), and only a citation ties a problem to a candidate.
4. *Selection* (``select``): candidates with utility at least ``min_utility``, the larger utility first, then fewer
   premises, then the shape text; at most ``count``.
"""
from __future__ import annotations

from rsi6.learner.invention import _admissible, _holes_of, build_lemma, instances, shape_text, statement_key


def pool(solutions: dict, domain, known_keys: set, max_steps: int = 4, max_holes: int = 3):
    """Every admissible candidate (``invention.Lemma``, with ``sources`` set), in the order of their shape text, and
    a record of every shape considered."""
    inst = instances(solutions, max_steps)
    by_key, considered = {}, []
    for shape in sorted(inst, key=shape_text):
        occ = inst[shape]
        names = sorted({name for name, _ in occ})
        lem = build_lemma(shape, [f for _, f in occ], domain, len(names))
        ok, why, key = _admissible(lem, max_holes, known_keys, set(), domain.var_sort)
        considered.append({"shape": shape_text(shape), "support": len(names), "size": lem.size if lem else None,
                           "admissible": ok, "why": why})
        if not ok:
            continue
        lem.sources = tuple(names)
        held = by_key.get(key)
        if held is None:
            by_key[key] = [lem, set(names)]
            continue
        held[1] |= set(names)
        if (lem.support, shape_text(held[0].shape)) > (held[0].support, shape_text(lem.shape)):
            held[0] = lem
    out = []
    for lem, names in by_key.values():
        lem.sources = tuple(sorted(names))
        out.append(lem)
    out.sort(key=lambda x: shape_text(x.shape))
    return out, {"fragment_shapes": len(inst), "considered": considered, "candidates": len(out)}


def utility(candidates: dict, trial: dict, baseline: dict) -> dict:
    """``candidates``: name -> its sources (problem names). ``trial`` and ``baseline``: problem name -> ``(solved,
    cost, cited)`` with ``cited`` the candidate names the solution cites (ignored for the baseline). Returns, for every
    candidate, the problems that count for it (``helped``) and those whose trial solution cites it at all (``cited``),
    sources excluded from both."""
    out = {name: {"helped": [], "cited": []} for name in candidates}
    for prob in sorted(trial):
        solved, cost, cited = trial[prob]
        if not solved:
            continue
        b_solved, b_cost = baseline.get(prob, (False, None, ()))[:2]
        better = (not b_solved) or (b_cost is not None and b_cost > cost)
        for name in sorted(set(cited)):
            if name not in out or prob in candidates[name]:
                continue
            out[name]["cited"].append(prob)
            if better:
                out[name]["helped"].append(prob)
    return out


def select(lemmas: dict, util: dict, count: int, min_utility: int = 1) -> list:
    """The names of the candidates kept: utility (``len(util[name]["helped"])``) at least ``min_utility``, ordered by
    larger utility, then fewer premises, then shape text; at most ``count``. ``lemmas``: name -> ``Lemma``."""
    keep = [n for n in lemmas if len(util[n]["helped"]) >= min_utility]
    keep.sort(key=lambda n: (-len(util[n]["helped"]), len(lemmas[n].premises), shape_text(lemmas[n].shape), n))
    return keep[:count]


def holes(lemma) -> int:
    return len(list(_holes_of(lemma.shape)))


__all__ = ["pool", "utility", "select", "holes", "statement_key"]
