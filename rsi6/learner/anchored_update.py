"""Fit an additive correction to the inherited premise-selection model."""
from copy import deepcopy

import numpy as np

from rsi6.learner.design_x import Record, XModel, fit, score_rows


def fit_child(parent: XModel, events) -> XModel:
    """Fit new proof choices with an L2 penalty on displacement from the parent."""
    child = XModel.from_state(deepcopy(parent.state()))
    if not events or not child.specs:
        return child

    record = Record(events)
    sample = record.subset(np.ones(record.n, dtype=bool))
    inherited_scores = score_rows(sample, child.weights)
    correction = fit(sample, child.specs, l2=4.0, offset=inherited_scores)
    for spec in child.specs:
        child.weights[spec] += correction[spec]
    child.l2 = 4.0
    child.events += record.n
    return XModel.from_state(child.state())
