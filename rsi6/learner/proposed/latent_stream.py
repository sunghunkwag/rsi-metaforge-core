"""A continual prediction learner with a shared policy over weight-space updates.

The kernel passes memory explicitly between episodes. Only the fit and validation
parts of the current training episode provide feedback. Inference is read-only.
"""
import numpy as np

from rsi6.learner.learner import Learner as Incumbent


ACTIONS = ("ridge", "damped", "recall", "latent")
MAX_SNAPSHOTS = 32
MAX_RANK = 4
FEATURES = 6


def basis_of(weights):
    """Fit a linear weight autoencoder using only previous accepted snapshots."""
    # Unit rows keep a large-norm task from occupying the entire subspace.
    norms = np.linalg.norm(weights, axis=1, keepdims=True)
    _, values, vectors = np.linalg.svd(weights / np.maximum(norms, 1e-12), full_matrices=False)
    rank = min(MAX_RANK, int(np.count_nonzero(values > 1e-10)))
    return vectors[:rank].T


def refine(x, y, start, penalty, basis=None):
    """Keep the off-subspace residual of start when changing latent coordinates."""
    design = x if basis is None else x @ basis
    gram = design.T @ design + penalty * np.eye(design.shape[1])
    delta = np.linalg.solve(gram, design.T @ (y - x @ start))
    return start + (delta if basis is None else basis @ delta)


def policy_update(policy, trajectory, baseline):
    """REINFORCE with discounted reward-to-go and a previous-episode baseline."""
    gradient = np.zeros_like(policy)
    future = 0.0
    returns = []
    for features, probabilities, action, reward in reversed(trajectory):
        future = reward + 0.9 * future
        returns.append(future)
        score = -probabilities
        score[action] += 1.0
        gradient += (future - baseline) * np.outer(score, features)
    updated = np.clip(policy + 0.3 * gradient / len(trajectory), -5.0, 5.0)
    return updated, float(0.9 * baseline + 0.1 * np.mean(returns))


class Learner(Incumbent):
    use_memory = True
    learn_policy = True

    def _layout(self, problem):
        # Lag and neighbour columns can have the same width but different meanings.
        attrs = problem.ctx_x.shape[1] - int(problem.ordered) if self.v["predict.attrs"] else 0
        layout = [bool(problem.ordered), int(self.v["predict.K"]), bool(self.v["predict.diff"]), attrs]
        if attrs > 1:
            layout.append("attribute_order_statistics")  # Incompatible with older positional weights.
        return layout

    def _describe(self, problem, ctx_x, ctx_y, qry_x):
        features, centre, scale, anchor = super()._describe(problem, ctx_x, ctx_y, qry_x)
        attrs = self._layout(problem)[3]
        if attrs > 1:
            # Each slot represents the same rank even if an instance relabels its covariates.
            # The incumbent appends the standardized attributes immediately before its intercept.
            features[:, -attrs - 1:-1].sort(axis=1)
        return features, centre, scale, anchor

    def _support(self, problems, rng):
        pairs = [pair for p in problems for pair in self._pairs(p, rng)]
        x = np.vstack([features for features, _, _ in pairs])
        y = np.concatenate([t - anchor if self.v["predict.diff"] else t for _, t, anchor in pairs])
        return x, y

    def _loss(self, held, weights):
        cap = None if weights is None else {"coef": weights}
        errors = []
        for p in held:
            prediction = self._apply_predict(cap, p)
            scale = max(float(p.ctx_y.std()), 1e-12)
            errors.append(float(np.mean(p.feedback(prediction))) / scale)
        return float(np.mean(errors))

    def acquire(self, problems, rng, memory=None):
        if not problems:
            raise ValueError("empty episode")
        memory = memory or {}
        if problems[0].kind != "predict":
            capability, assigned, report = super().acquire(problems, rng, memory)
            return capability, {**memory, **assigned}, report
        layout = self._layout(problems[0])
        if any(p.kind != "predict" or self._layout(p) != layout for p in problems):
            raise ValueError("incompatible prediction layouts within one episode")
        if any(not p.has_feedback() for p in problems):
            raise PermissionError("acquisition requires training feedback")
        n = len(problems)
        report = dict(form="predict", actions=[], reward=0.0, rank=0, admitted=False,
                      learned=False, transferred=False, iterations=0, failed=None)
        if n < 2:
            report["failed"] = "validation requires at least two problems"
            return None, memory, report
        order = rng.permutation(n)
        count = min(n - 1, max(1, int(round(n * self.v["assess.holdback"]))))
        held = [problems[i] for i in order[:count]]
        fit = order[count:]
        batches = np.array_split(fit, min(len(fit), 3))
        report.update(fit=len(fit), held_back=count)
        meter = problems[0].meter
        # Each support problem is encoded once. Charge every validation prediction
        # through the kernel's feedback call, including the untrained baseline.
        cost = sum(problems[i].construction_units() for i in fit)
        checks = (len(batches) + 1) * sum(p.n_queries for p in held)
        if meter.left() < cost + checks:
            report["failed"] = "insufficient budget for acquisition and validation"
            return None, memory, report

        state = memory.get("latent_stream", {})
        if state and state.get("version") != 1:
            raise ValueError("unknown latent stream memory version")
        policy = np.asarray(state.get("policy", np.zeros((len(ACTIONS), FEATURES))), dtype=float)
        baseline = float(state.get("baseline", 0.0))
        if (policy.shape != (len(ACTIONS), FEATURES) or not np.isfinite(policy).all()
                or not np.isfinite(baseline)):
            raise ValueError("invalid policy state")
        snapshots = state.get("snapshots", [])
        if len(snapshots) > MAX_SNAPSHOTS:
            raise ValueError("snapshot capacity exceeded")
        recall = self.use_memory and self.v["transfer.on"]
        compatible = [s["coef"] for s in snapshots if s["layout"] == layout] if recall else []
        for i in fit:
            problem = problems[i]
            meter.charge(problem.construction_units())
        initial = previous = best_loss = self._loss(held, None)
        trajectory = []
        best = current = None
        transferred = False
        previous_reward = 0.0
        penalty = 10.0 ** self.v["predict.ridge"]
        for step, batch in enumerate(batches):
            x, y = self._support([problems[i] for i in batch], rng)
            if current is None:
                current = np.zeros(x.shape[1])
                bank = np.asarray(compatible, dtype=float)
                if compatible and (bank.shape != (len(compatible), len(current)) or not np.isfinite(bank).all()):
                    raise ValueError("invalid weight snapshot")
                basis = basis_of(bank) if compatible else np.empty((len(current), 0))
                report["rank"] = basis.shape[1]
            residual = y - x @ current
            relative = np.linalg.norm(residual) / (np.linalg.norm(y) + 1e-12)
            features = np.array([1.0, step / len(batches), float(layout[0]), report["rank"] / MAX_RANK,
                                 min(float(relative), 2.0), previous_reward])
            logits = policy @ features
            if not report["rank"]:
                logits[2:] = -np.inf
            probabilities = np.exp(logits - logits.max())
            probabilities /= probabilities.sum()
            action = int(rng.choice(len(ACTIONS), p=probabilities))
            name = ACTIONS[action]
            report["actions"].append(name)
            if name == "recall":
                # Rank decoded snapshots on this fit shard only.
                decoded = (bank @ basis) @ basis.T
                losses = np.mean((x @ decoded.T - y[:, None]) ** 2, axis=0)
                prior = decoded[int(np.argmin(losses))]
                blend = self.v["transfer.blend"]
                current = refine(x, y, (1 - blend) * current + blend * prior, penalty)
                transferred = transferred or blend > 0
            elif name == "latent":
                current = refine(x, y, current, penalty, basis)
                transferred = True
            else:
                current = refine(x, y, current, penalty * (16 if name == "damped" else 1))
            loss = self._loss(held, current)
            if not np.isfinite(loss) or not np.isfinite(current).all():
                raise ValueError("non-finite update")
            reward = (previous - loss) / (previous + loss + 1e-12)
            trajectory.append((features, probabilities, action, reward))
            previous, previous_reward = loss, reward
            if loss < best_loss:
                best_loss, best = loss, current.copy()
                report["transferred"] = transferred

        if self.learn_policy:
            policy, baseline = policy_update(policy, trajectory, baseline)
        capability = None
        if best is not None:
            capability = dict(kind="predict", coef=best.tolist(), learned=True, layout=layout)
            if recall:
                snapshots = [*snapshots, dict(layout=layout, coef=best.tolist())][-MAX_SNAPSHOTS:]
                report["admitted"] = True
        report.update(iterations=len(trajectory), reward=float(sum(row[-1] for row in trajectory)),
                      learned=best is not None, held_back_start=initial, held_back_learned=best_loss)
        updated = dict(version=1, policy=policy.tolist(), baseline=baseline,
                       episodes=int(state.get("episodes", 0)) + 1, snapshots=snapshots)
        return capability, {**memory, "latent_stream": updated}, report

    def apply(self, capability, problem, rng):
        if capability and "layout" in capability and (
                problem.kind != "predict" or capability["layout"] != self._layout(problem)):
            raise ValueError("capability belongs to another feature layout")
        return super().apply(capability, problem, rng)
