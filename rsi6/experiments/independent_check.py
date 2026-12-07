"""A second Metamath checker, written independently of ``rsi6/kernel/metamath.py``.

    python -m rsi6.experiments.independent_check                 # every committed proof file below
    python -m rsi6.experiments.independent_check FILE [FILE ...] # proof files of the same layouts

Every count of the proof form rests on the kernel's checker. A search that is optimised against
one checker can find that checker's mistakes, so the proofs that count are checked a second time
here by a checker that shares no code with the kernel: it was written from the Metamath
specification (Megill and Wheeler, *Metamath*, 2nd ed., section 4) and it imports nothing from
this package except the path of the data.

What it checks, for a proof given as a list of labels (normal form) or in compressed form:

* every step is a hypothesis of the theorem being proved (an active ``$f`` or one of its ``$e``)
  or an assertion that comes before it in the database;
* an assertion's mandatory hypotheses are taken from the stack, its floating hypotheses fix the
  substitution (type codes must match), its essential hypotheses must equal their substitutions,
  and every mandatory disjoint-variable pair must be met: the variables of the two substitutions
  are distinct and each pair is declared ``$d`` where the theorem is proved;
* exactly one statement is left at the end, and it is the theorem's.

``self_check`` verifies the database's own proofs; ``mutants`` checks that altered proofs are
refused; the test ``rsi6.tests.test_independent_check`` runs both and checks every committed
proof of the registered tests (amendments 7 and 8) and of the generation chains that made their
models.
"""
from __future__ import annotations

import glob
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
SETMM = os.path.join(PACKAGE, "data", "setmm", "set.mm")
RESULTS = os.path.join(PACKAGE, "results")
REGISTERED = ("registered_proof_7_20261130", "registered_proof_8_20261201")
CHAINS = ("design_p_20261129/proofs_chain.json", "generations_20261201/proofs_chain.json",
          "generations_20261201/proofs_control_r.json", "generations_20261201/proofs_control_q6.json")


class Refused(Exception):
    """The proof does not follow the rules of the language."""


def _without_comments(text: str) -> str:
    parts, i = [], 0
    while True:
        j = text.find("$(", i)
        if j < 0:
            parts.append(text[i:])
            return " ".join(parts)
        parts.append(text[i:j])
        k = text.find("$)", j + 2)
        if k < 0:
            raise Refused("a comment is not closed")
        i = k + 2


class Database:
    def __init__(self, path: str = SETMM):
        with open(path, encoding="utf-8") as handle:
            toks = _without_comments(handle.read()).split()
        self.hyp = {}            # label -> ("f", typecode, variable) | ("e", statement)
        self.asr = {}            # label -> dict
        self.order = []
        self.variables = set()
        scopes = [{"f": [], "e": [], "d": set()}]
        rank, seq = {}, 0
        i, n = 0, len(toks)

        def upto(end):
            nonlocal i
            out = []
            while toks[i] != end:
                out.append(toks[i])
                i += 1
            i += 1
            return out

        while i < n:
            t = toks[i]
            i += 1
            if t == "${":
                scopes.append({"f": [], "e": [], "d": set()})
            elif t == "$}":
                scopes.pop()
            elif t == "$c":
                upto("$.")
            elif t == "$v":
                self.variables.update(upto("$."))
            elif t == "$d":
                vs = upto("$.")
                for x in range(len(vs)):
                    for y in range(x + 1, len(vs)):
                        if vs[x] == vs[y]:
                            raise Refused("a $d repeats a variable")
                        scopes[-1]["d"].add(frozenset((vs[x], vs[y])))
            elif t.startswith("$"):
                raise Refused(f"unexpected {t}")
            else:
                label, kw = t, toks[i]
                i += 1
                if kw == "$f":
                    tc, var = upto("$.")
                    self.hyp[label] = ("f", tc, var)
                    scopes[-1]["f"].append(label)
                    rank[label], seq = seq, seq + 1
                elif kw == "$e":
                    self.hyp[label] = ("e", tuple(upto("$.")))
                    scopes[-1]["e"].append(label)
                    rank[label], seq = seq, seq + 1
                elif kw in ("$a", "$p"):
                    stmt = tuple(upto("$." if kw == "$a" else "$="))
                    proof = upto("$.") if kw == "$p" else None
                    act_f = [h for s in scopes for h in s["f"]]
                    act_e = [h for s in scopes for h in s["e"]]
                    act_d = frozenset().union(*(s["d"] for s in scopes))
                    mvars = {x for x in stmt[1:] if x in self.variables}
                    for h in act_e:
                        mvars |= {x for x in self.hyp[h][1][1:] if x in self.variables}
                    mand_f = [h for h in act_f if self.hyp[h][2] in mvars]
                    if {self.hyp[h][2] for h in mand_f} != mvars:
                        raise Refused(f"{label}: a variable has no type")
                    self.asr[label] = {
                        "kind": kw, "stmt": stmt, "proof": proof, "idx": len(self.order),
                        "mand": tuple(sorted(mand_f + act_e, key=rank.__getitem__)),
                        "mdv": frozenset(p for p in act_d if p <= mvars),
                        "act_f": frozenset(act_f), "act_e": frozenset(act_e), "act_d": act_d}
                    self.order.append(label)
                else:
                    raise Refused(f"{label}: unknown keyword {kw}")

    @staticmethod
    def _subst(stmt, sub):
        out = [stmt[0]]
        for x in stmt[1:]:
            out.extend(sub.get(x, (x,)))
        return tuple(out)

    def _step(self, thm, label, stack):
        h = self.hyp.get(label)
        if h is not None:
            if h[0] == "f":
                if label not in thm["act_f"]:
                    raise Refused(f"{label}: not an active $f")
                return (h[1], h[2])
            if label not in thm["act_e"]:
                raise Refused(f"{label}: not a hypothesis of the theorem")
            return h[1]
        a = self.asr.get(label)
        if a is None:
            raise Refused(f"{label}: unknown label")
        if a["idx"] >= thm["idx"]:
            raise Refused(f"{label}: does not come before the theorem")
        k = len(a["mand"])
        if len(stack) < k:
            raise Refused(f"{label}: too few entries on the stack")
        args = stack[len(stack) - k:]
        del stack[len(stack) - k:]
        sub = {}
        for h_label, got in zip(a["mand"], args):
            hh = self.hyp[h_label]
            if hh[0] == "f":
                if got[0] != hh[1]:
                    raise Refused(f"{label}: type code {got[0]} where {hh[1]} is wanted")
                sub[hh[2]] = got[1:]
        for h_label, got in zip(a["mand"], args):
            hh = self.hyp[h_label]
            if hh[0] == "e" and self._subst(hh[1], sub) != got:
                raise Refused(f"{label}: hypothesis {h_label} does not match")
        for pair in a["mdv"]:
            x, y = sorted(pair)
            vx = {v for v in sub[x] if v in self.variables}
            vy = {v for v in sub[y] if v in self.variables}
            for p in vx:
                for q in vy:
                    if p == q or frozenset((p, q)) not in thm["act_d"]:
                        raise Refused(f"{label}: disjoint variables {p}, {q}")
        return self._subst(a["stmt"], sub)

    def verify(self, label: str, proof=None) -> bool:
        thm = self.asr.get(label)
        if thm is None or thm["kind"] != "$p":
            raise Refused(f"{label}: not a theorem of the database")
        proof = list(thm["proof"] if proof is None else proof)
        stack = []
        if proof and proof[0] == "(":
            k = proof.index(")")
            labels = list(thm["mand"]) + proof[1:k]
            numbers, cur = [], 0
            for c in "".join(proof[k + 1:]):
                if "A" <= c <= "T":
                    numbers.append(cur * 20 + ord(c) - 64)
                    cur = 0
                elif "U" <= c <= "Y":
                    cur = cur * 5 + ord(c) - 84
                elif c == "Z":
                    numbers.append(0)
                else:
                    raise Refused(f"{label}: character {c!r} in a compressed proof")
            if cur:
                raise Refused(f"{label}: a compressed number is not finished")
            saved = []
            for x in numbers:
                if x == 0:
                    if not stack:
                        raise Refused(f"{label}: nothing to save")
                    saved.append(stack[-1])
                elif x <= len(labels):
                    stack.append(self._step(thm, labels[x - 1], stack))
                elif x - len(labels) - 1 < len(saved):
                    stack.append(saved[x - len(labels) - 1])
                else:
                    raise Refused(f"{label}: step {x} refers to nothing")
        else:
            for step in proof:
                if step == "?":
                    raise Refused(f"{label}: the proof is incomplete")
                stack.append(self._step(thm, step, stack))
        if len(stack) != 1 or stack[0] != thm["stmt"]:
            raise Refused(f"{label}: the proof does not end on the theorem")
        return True

    def self_check(self) -> dict:
        ok, refused = 0, []
        for label in self.order:
            if self.asr[label]["kind"] != "$p":
                continue
            try:
                self.verify(label)
                ok += 1
            except Refused as e:
                refused.append(str(e))
        return {"verified": ok, "refused": refused}

    def mutants(self, count: int = 300, seed: int = 7) -> dict:
        """Proofs of the database with one label replaced by another earlier assertion: every one
        must be refused."""
        rng = random.Random(seed)
        theorems = [x for x in self.order if self.asr[x]["kind"] == "$p"][:5000]
        accepted = []
        for label in rng.sample(theorems, count):
            proof = list(self.asr[label]["proof"])
            earlier = self.order[: self.asr[label]["idx"]]
            if proof[0] == "(":
                k = proof.index(")")
                if k > 1:
                    j = rng.randrange(1, k)
                    proof[j] = rng.choice([x for x in earlier if x != proof[j]])
                else:
                    proof = proof[:-1] + [proof[-1] + "A"]
            else:
                j = rng.randrange(len(proof))
                proof[j] = rng.choice([x for x in earlier if x != proof[j]])
            try:
                self.verify(label, proof)
                accepted.append(label)
            except Refused:
                pass
            except (IndexError, KeyError, ValueError):
                pass
        return {"tried": count, "accepted": accepted}


def committed_proof_files() -> list:
    files = []
    for folder in REGISTERED:
        files += sorted(glob.glob(os.path.join(RESULTS, folder, "outputs", "*.json")))
    files += [os.path.join(RESULTS, f) for f in CHAINS]
    return files


def proofs_of(path: str) -> dict:
    """``{group: {label: proof}}`` from an output of a registered test (``proofs`` at the top) or a
    chain's file (``proofs`` by model)."""
    with open(path) as handle:
        data = json.load(handle)
    proofs = data["proofs"]
    if proofs and all(isinstance(v, list) for v in proofs.values()):
        return {data.get("test", os.path.basename(path)): proofs}
    return proofs


def check_files(db: Database, paths) -> dict:
    out = {}
    for path in paths:
        for group, proofs in proofs_of(path).items():
            refused = []
            for label, proof in proofs.items():
                try:
                    db.verify(label, proof)
                except Refused as e:
                    refused.append(str(e))
            out[f"{os.path.relpath(path, RESULTS)}:{group}"] = {"proofs": len(proofs), "refused": refused}
    return out


def main(argv) -> int:
    db = Database()
    paths = argv or committed_proof_files()
    report = check_files(db, paths)
    total = sum(r["proofs"] for r in report.values())
    refused = sum(len(r["refused"]) for r in report.values())
    for name, r in report.items():
        print(f"{name}: {r['proofs']} proofs, {len(r['refused'])} refused")
        for reason in r["refused"][:5]:
            print("   ", reason)
    print(f"total: {total} proofs, {refused} refused")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
