"""Build immutable search libraries from individual kernel-verified proofs."""
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.prover import Library
from rsi6.learner.typed import TypedXProver


class CapsuleBank:
    def __init__(self, world):
        self.world = world
        self._capsules = []
        self._seen = set()

    def __len__(self):
        return len(self._capsules)

    def add(self, label, proof):
        """Keep the source theorem and its usable premises in one small library."""
        if proof is None or not self.world.db.verify(label, proof):
            raise ValueError(f"a verified explicit proof is required for {label}")
        entries = self.world.full.entries
        if label not in entries:
            raise ValueError(f"{label} has no typed library entry")
        labels = tuple(sorted({label} | {step for step in proof if step in entries}))
        if labels in self._seen:
            return False
        library = Library()
        for step in labels:
            library.add(entries[step])
        self._capsules.append((max(entries[k].index for k in labels), library))
        self._seen.add(labels)
        return True

    def extend_search(self, label, start, stop, remaining):
        """Search an appended range in order, returning the proof and work done."""
        if not 0 <= start <= stop <= len(self) or remaining < 0 or remaining != int(remaining):
            raise ValueError("invalid capsule range or remaining budget")
        db = self.world.db
        index = db.assertions[label].index
        spent = 0
        for latest, library in self._capsules[start:stop]:
            cap = min(25, remaining - spent)
            if cap == 0:
                break
            if latest >= index:
                continue
            meter = Meter(cap)
            prover = TypedXProver(db, library, XModel(), record=False)
            proof = prover.prove(label, meter)
            spent += min(int(meter.used), cap)
            if proof is not None:
                if not db.verify(label, proof):
                    raise ValueError(f"kernel rejected {label}")
                return proof, spent
        return None, spent
