"""Regression tests for structural pruning against the typed search's unifier."""
import unittest
from types import SimpleNamespace

from rsi6.learner.design_x import XModel
from rsi6.learner.prover import Library, _rename, _unify
from rsi6.learner.shape_filter import ShapeFilteredProver
from rsi6.learner.typed import TypedXProver


class TestShapeFilter(unittest.TestCase):
    def setUp(self):
        self.library = Library()
        for index, conclusion in enumerate((
            "x", ("outer", "x"), ("outer", ("a",)), ("outer", ("b",)),
            ("outer", ("inner", ("a",))), ("outer", ("inner", ("b",))),
        )):
            self.library.add(SimpleNamespace(
                label=f"shape-filter-test-{index}", index=index, concl=conclusion,
                head=None if isinstance(conclusion, str) else conclusion[0], hyps=(),
            ))
        self.ctx = ("^c", 0)

    def test_pruned_candidates_fail_real_unification_and_survivors_keep_costs(self):
        model = XModel(specs=[("age",)], weights={("age",): list(range(7))})
        source = TypedXProver(None, self.library, model)
        filtered = ShapeFilteredProver(None, self.library, model)
        rejected = 0
        for child in ("fixed", 1, ("a",), ("b",), ("inner", 1), ("inner", ("a",))):
            goal = ("outer", child)
            for bindings in ({}, {1: ("b",)}):
                cands, costs, order, _ = source._ordered(goal, bindings, self.ctx)
                kept_cands, kept_costs, kept, _ = filtered._ordered(goal, bindings, self.ctx)
                self.assertEqual(cands, kept_cands)
                self.assertNotEqual(order, sorted(order))
                self.assertEqual(list(zip(kept_costs, kept)),
                                 [(cost, i) for cost, i in zip(costs, order) if i in kept])
                for i in order:
                    if i not in kept:
                        rejected += 1
                        self.assertFalse(_unify(goal, _rename(cands[i].concl, {"x": 2}),
                                                dict(bindings), []))
                    if isinstance(cands[i].concl, str):
                        self.assertIn(i, kept)
        self.assertGreater(rejected, 0)

    def test_fast_path_without_features_preserves_uniform_order(self):
        model = XModel()
        source = TypedXProver(None, self.library, model, record=False)
        filtered = ShapeFilteredProver(None, self.library, model, record=False)
        args = (("outer", ("a",)), {}, self.ctx)
        self.assertEqual(filtered._ordered(*args), source._ordered(*args))
