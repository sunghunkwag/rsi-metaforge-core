"""Reuse checked proof programs by binding local hypothesis slots on each target."""
from collections import Counter

from rsi6.kernel.metamath import Rejected


def _slots(assertion):
    """Map the mandatory hypothesis labels to portable argument positions."""
    slots = {}
    counts = Counter()
    for label, typecode, _ in assertion.floats:
        slots[label] = ("f", typecode, counts[typecode])
        counts[typecode] += 1
    for i, (label, _, _) in enumerate(assertion.essentials):
        slots[label] = ("e", i)
    return slots


class TemplateBank:
    """An insertion-ordered archive of distinct normal-form proof programs."""

    def __init__(self, db):
        self.db = db
        self._templates = {}

    def __len__(self):
        return len(self._templates)

    def add(self, label, proof):
        """Verify a supplied proof and return whether a new portable program was added."""
        if proof is None:
            raise ValueError("an explicit search proof is required")
        self.db.verify(label, proof)
        slots = _slots(self.db.assertions[label])
        tokens = []
        latest = -1
        for step in proof:
            if step in slots:
                tokens.append(slots[step])
            elif step in self.db.assertions:
                tokens.append(step)
                latest = max(latest, self.db.assertions[step].index)
            else:
                # Optional local hypotheses, and compressed proof instructions,
                # have no portable normal-form argument position.
                return False
        program = tuple(tokens)
        if program in self._templates:
            return False
        self._templates[program] = latest
        return True

    def try_prove(self, label, budget=3000):
        """Return the first accepted instantiation and the tokens sent to the kernel."""
        if type(budget) is not int or budget < 0:
            raise ValueError("token budget must be a nonnegative integer")
        target = self.db.assertions[label]
        bindings = {slot: name for name, slot in _slots(target).items()}
        charged = 0
        for program, latest in self._templates.items():
            if latest >= target.index or charged + len(program) > budget:
                continue
            if any(isinstance(step, tuple) and step not in bindings for step in program):
                continue
            proof = [bindings.get(step, step) for step in program]
            charged += len(proof)
            try:
                self.db.verify(label, proof)
            except Rejected:
                continue
            return proof, charged
        return None, charged
