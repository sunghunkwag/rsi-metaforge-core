"""Accumulate residual evidence even when a whole predictor fails admission."""
import numpy as np

from rsi6.learner.proposed.latent_stream import Learner as StreamLearner, MAX_SNAPSHOTS


def prior_from(record, width, penalty):
    """Decode the previous normal equations before including any current labels."""
    gram = np.array(record["gram"], dtype=float, copy=True)
    rhs = np.array(record["rhs"], dtype=float, copy=True)
    odds = float(record["log_odds"])
    if (gram.shape != (width, width) or rhs.shape != (width,)
            or not np.isfinite(gram).all() or not np.isfinite(rhs).all()
            or not -5 <= odds <= 5 or not np.allclose(gram, gram.T)):
        raise ValueError("invalid residual evidence")
    prior = np.linalg.solve(gram + penalty * np.eye(width), rhs)
    return prior, gram, rhs, odds


class Learner(StreamLearner):
    def acquire(self, problems, rng, memory=None):
        capability, child, report = super().acquire(problems, rng, memory)
        if (problems[0].kind != "predict" or not report["iterations"]
                or not self.v["predict.diff"] or not self.v["transfer.on"] or not self.use_memory):
            return capability, child, report
        if problems[0].meter.left() < sum(p.construction_units() for p in problems):
            report["evidence_skipped"] = "insufficient budget for the second support pass"
            return capability, child, report

        layout = self._layout(problems[0])
        history = child.get("residual_evidence", [])
        matches = [entry for entry in history if entry["layout"] == layout]
        if len(history) > MAX_SNAPSHOTS or len(matches) > 1:
            raise ValueError("invalid residual history")
        prior = None
        gains = []
        for index, problem in enumerate(problems):
            problem.meter.charge(problem.construction_units())
            x, centre, scale, anchor = self._describe(
                problem, problem.ctx_x, problem.ctx_y, problem.qry_x)
            y = (problem.qry_y - centre) / scale - anchor
            if index == 0:
                width = x.shape[1]
                gram, rhs, odds = np.zeros((width, width)), np.zeros(width), 0.0
                if matches:
                    prior, gram, rhs, odds = prior_from(matches[0], width, 10.0 ** self.v["predict.ridge"])
            if prior is not None:
                cold = np.mean(np.abs(y))
                warm = np.mean(np.abs(y - x @ prior))
                gains.append((cold - warm) / (cold + warm + 1e-12))
            # One problem contributes one average, irrespective of its query count.
            gram += (x.T @ x) / len(y)
            rhs += (x.T @ y) / len(y)

        if not np.isfinite(gram).all() or not np.isfinite(rhs).all():
            raise ValueError("non-finite residual moments")
        if prior is not None:
            odds = float(np.clip(odds + np.mean(gains), -5, 5))
            weight = float(self.v["transfer.blend"] / (1 + np.exp(-odds)))
            if weight > 0:
                local = np.zeros_like(prior) if capability is None else np.asarray(capability["coef"])
                mixed = (1 - weight) * local + weight * prior
                if not np.isfinite(mixed).all():
                    raise ValueError("non-finite residual prediction")
                capability = dict(kind="predict", coef=mixed.tolist(), learned=True, layout=layout)
                report.update(learned=True, transferred=True, evidence_weight=weight)
        updated = dict(layout=layout, gram=gram.tolist(), rhs=rhs.tolist(), log_odds=odds)
        others = [entry for entry in history if entry["layout"] != layout]
        child["residual_evidence"] = [*others, updated][-MAX_SNAPSHOTS:]
        return capability, child, report
