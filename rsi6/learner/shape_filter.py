"""Optional typed search using the existing depth-three structural fit test."""
from rsi6.learner.design_x import FIT3_NONE
from rsi6.learner.typed import TypedXProver


class ShapeFilteredProver(TypedXProver):
    """Keep learned costs and recording indices; omit known unification failures."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._filtered_orders = {}

    def _ordered(self, goal, substitutions, context):
        candidates, costs, order, codes = super()._ordered(goal, substitutions, context)
        if codes is None or not order:
            return candidates, costs, order, codes

        # The upstream order is cached by substituted goal shape and search
        # context. Retain its identity alongside the filtered arrays so a freed
        # list's id cannot alias another entry after upstream cache eviction.
        key = id(order)
        cached = self._filtered_orders.get(key)
        if cached is None:
            if len(self._filtered_orders) >= self.CACHE_MAX:
                self._filtered_orders.clear()
            fit = codes["fit3"]
            kept_costs, kept_indices = [], []
            for cost, index in zip(costs, order):
                if fit[index] != FIT3_NONE:
                    kept_costs.append(cost)
                    kept_indices.append(index)
            cached = (order, kept_costs, kept_indices)
            self._filtered_orders[key] = cached
        return candidates, cached[1], cached[2], codes
