"""Apply one previously certified lemma using the target's explicit assumptions."""
from rsi6.kernel.metamath import Rejected
from rsi6.learner.prover import _rename, _unify


def try_lemmas(db, label, entries, limit=100):
    """Search earlier typed entries newest first. Each unification costs one unit.

    The caller supplies the certified lemma bank. Local integer variables belong
    only to the lemma, so the variables in the target's syntax trees stay rigid.
    """
    if type(limit) is not int or limit < 0:
        raise ValueError("limit must be a nonnegative integer")
    if not limit:
        return None, 0
    target = db.assertions[label]
    goal = db.parse("wff", target.stmt[1:])
    available = [(name, db.parse("wff", stmt[1:])) for name, _, stmt in target.essentials
                 if stmt[0] == "|-"]
    used = 0
    for lemma in sorted(entries, key=lambda e: e.index, reverse=True):
        if lemma.index >= target.index:
            continue
        if used == limit:
            break
        local = {v: i for i, v in enumerate(lemma.vars)}
        bindings = {}
        used += 1
        if not _unify(_rename(lemma.concl, local), goal, bindings, []):
            continue
        patterns = [_rename(h, local) for h in lemma.hyps]

        def join(bound, matched):
            nonlocal used
            if len(matched) == len(patterns):
                proof = []
                for kind, slot in lemma.seq:
                    if kind == "f":
                        proof.extend(db.syntax_proof(bound[local[slot]], target.active_floats))
                    else:
                        proof.append(matched[slot])
                proof.append(lemma.label)
                try:
                    if db.verify(label, proof):
                        return proof
                except Rejected:
                    pass
                return None
            pattern = patterns[len(matched)]
            for hypothesis, tree in available:
                if used == limit:
                    break
                branch = bound.copy()
                used += 1
                if _unify(pattern, tree, branch, []):
                    proof = join(branch, matched + (hypothesis,))
                    if proof is not None:
                        return proof
            return None

        proof = join(bindings, ())
        if proof is not None:
            return proof, used
    return None, used
