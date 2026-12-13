"""Extract bounded logical proof trees and solve their substitutions again."""
from bisect import bisect_left

from rsi6.learner.design_x import XModel
from rsi6.learner.prover import _rename, _unify, _walk
from rsi6.learner.typed import TypedXProver


HOLE = ()


class SkeletonBank:
    """An insertion-ordered bank; a source may only contribute to later targets."""

    def __init__(self, world, *, relative=False):
        self.world = world
        self._patterns = {}
        self.relative = relative
        self._indices = {}
        if relative:
            for label in world.db.order:
                entry = world.full.entries.get(label)
                if entry is not None:
                    self._indices.setdefault(len(entry.hyps), []).append(entry.index)

    def __len__(self):
        return len(self._patterns)

    def _relative_tree(self, tree, source_index):
        if tree == HOLE:
            return HOLE
        label, children = tree
        arity = len(children)
        order = self._indices[arity]
        index = self.world.full.entries[label].index
        rank = bisect_left(order, source_index) - bisect_left(order, index) - 1
        rule = (arity, rank) if 0 <= rank < 16 else label
        return rule, tuple(self._relative_tree(child, source_index) for child in children)

    def add(self, label, proof):
        """Certify a normal proof and extract logical subtrees of up to four applications."""
        db, entries = self.world.db, self.world.full.entries
        if not proof or proof[0] == "(" or label not in entries:
            raise ValueError("expected an explicit normal proof of an eligible statement")
        if not db.verify(label, proof):
            raise ValueError(f"invalid source proof for {label}")
        if any(t in db.assertions and db.assertions[t].typecode == "|-" and t not in entries for t in proof):
            raise ValueError("logical source premise is outside the eligible library")
        source_index = entries[label].index
        before = len(self)

        def remember(tree):
            self._patterns.setdefault(tree, source_index)
            if self.relative:
                self._patterns.setdefault(self._relative_tree(tree, source_index), source_index)

        stack = []
        for token in proof:
            if token in db.hyp:
                kind, tc, _ = db.hyp[token]
                stack.append((HOLE, 0) if kind == "e" and tc == "|-" else None)
                continue
            assertion = db.assertions[token]
            arity = len(assertion.hyps)
            args = stack[-arity:] if arity else []
            if arity:
                del stack[-arity:]
            if token not in entries:
                stack.append(None)
                continue
            children = [arg for h, arg in zip(assertion.hyps, args) if db.hyp[h][0] == "e"]
            subtree = None
            if all(c is not None for c in children):
                size = 1 + sum(c[1] for c in children)
                if size <= 4:
                    tree = (token, tuple(c[0] for c in children))
                    remember(tree)
                    subtree = tree, size
            stack.append(subtree)
            remember((token, (HOLE,) * len(children)))
        arity = len(entries[label].hyps)
        self._patterns.setdefault((label, (HOLE,) * arity), source_index)
        if self.relative:
            self._patterns.setdefault(((arity, 0), (HOLE,) * arity), source_index)
        return len(self) - before

    def prove(self, label, limit=3000):
        if type(limit) is not int or limit < 0:
            raise ValueError("match budget must be a nonnegative integer")
        db, library = self.world.db, self.world.full
        target = db.assertions[label]
        e = library.entries[label]
        hyps = [(h, tree) for (h, _, _), tree in zip(target.essentials, e.hyps)]
        checker = TypedXProver(db, library, XModel(), record=False)
        state = {"types": {}, "fresh": [0]}
        spent = 0

        def match(pattern, goal, bindings):
            nonlocal spent
            if not pattern:
                for h, tree in hyps:
                    if spent >= limit:
                        return
                    spent += 1
                    branch = bindings.copy()
                    if _unify(goal, tree, branch, []):
                        yield ("hyp", h, None, None, None), branch
                return
            rule, child_patterns = pattern
            if isinstance(rule, tuple):
                arity, rank = rule
                order = self._indices[arity]
                position = bisect_left(order, target.index) - 1 - rank
                if position < 0:
                    return
                rule = db.order[order[position]]
            entry = library.entries[rule]
            concrete = _walk(goal, bindings)
            if entry.head is not None and isinstance(concrete, tuple) and entry.head != concrete[0]:
                return
            if spent >= limit:
                return
            spent += 1
            rename = checker._rename_typed(entry, state)
            branch = bindings.copy()
            if not _unify(goal, _rename(entry.concl, rename), branch, []):
                return

            def descend(nodes, sub):
                i = len(nodes)
                if i == len(child_patterns):
                    yield ("app", rule, rename, nodes, None), sub
                    return
                required = _rename(entry.hyps[i], rename)
                for node, merged in match(child_patterns[i], required, sub):
                    yield from descend(nodes + (node,), merged)

            yield from descend((), branch)

        for pattern, earliest in self._patterns.items():
            if spent >= limit:
                break
            if earliest >= target.index:
                continue
            for node, bindings in match(pattern, e.concl, {}):
                proof = checker._checked(node, {"S": bindings, "types": state["types"]}, target)
                if proof is not None:
                    return proof, spent
        return None, spent
