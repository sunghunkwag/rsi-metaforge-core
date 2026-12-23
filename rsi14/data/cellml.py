"""Whole quantities of published CellML models: how fast every state changes, and every other quantity that a model gives a formula for, written out in full. The same as rsi12/data/build.py does with SBML.

A CellML model is made of components with variables of their own; connections say which of them are one and the same. An equation ``d x / d t = ...`` is a rate, ``x = ...`` a rule; rules are put into the
others until only symbols without a formula are left. Every such symbol is a variable, and so is a number that is not a whole number up to ten or one half.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET

from rsi11.data import biology as B
from rsi12.data.build import BAD, _put


def quantities(source) -> list:
    """[(name, formula)] of one model."""
    root = ET.parse(source).getroot()
    if B._tag(root) != "model" or "cellml" not in root.tag:
        raise ValueError("no CellML model")
    up = {}

    def find(a):
        while up.setdefault(a, a) != a:
            up[a] = up[up[a]]
            a = up[a]
        return a

    parts = {c.get("name"): c for c in root if B._tag(c) == "component"}
    for c in (x for x in root if B._tag(x) == "connection"):
        m = next((x for x in c if B._tag(x) == "map_components"), None)
        if m is None:
            continue
        a, b = m.get("component_1"), m.get("component_2")
        for v in (x for x in c if B._tag(x) == "map_variables"):
            up[find((a, v.get("variable_1")))] = find((b, v.get("variable_2")))
    rules, rates = {}, {}
    for name, c in parts.items():
        known = {v.get("name"): ("v", "%s|%s" % find((name, v.get("name")))) for v in c.iter() if B._tag(v) == "variable"}
        for e in (e for m in c.iter() if B._tag(m) == "math" for e in m if B._tag(e) == "apply" and len(e) == 3 and B._tag(e[0]) == "eq"):
            left, right = e[1], e[2]
            try:
                t = B._tree(right, known, {})
            except BAD:
                t = None
            if B._tag(left) == "ci":
                rules[known.get((left.text or "").strip(), ("v", "?"))[1]] = t
            elif B._tag(left) == "apply" and len(left) and B._tag(left[0]) == "diff":
                x = [y for y in left if B._tag(y) == "ci"]
                if len(x) == 1:
                    rates[known.get((x[0].text or "").strip(), ("v", "?"))[1]] = t
    rules = {k: v for k, v in rules.items() if v is not None and k != "?"}
    whole = []
    for name, t in [("rate " + k, v) for k, v in rates.items() if v is not None and k != "?"] + [("rule " + k, v) for k, v in rules.items()]:
        try:
            whole.append((name, B._plain(_put(t, rules))))
        except (B.Skip, RecursionError):
            pass
    return whole
