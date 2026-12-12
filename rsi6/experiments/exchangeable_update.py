"""Fix 2. Disallow learned preferences based on predictor identity."""
from rsi6.experiments import replay_update as replay
from rsi6.learner import exchangeable_rule, update_rule


FOLDER = replay.base.ROOT / "results/update_rule_fix2"


def code():
    return {**replay.code(), **replay.fingerprint(["experiments/exchangeable_update.py",
            "learner/exchangeable_rule.py", "results/update_rule_fix2/PLAN.md",
            "results/update_rule_fix1/scores.json"])}


def evolve(arm, parent, prefix):
    if arm not in replay.base.LEARNED:
        raise ValueError("unknown learned arm")
    return exchangeable_rule.learn(update_rule.initial() if arm == "reset" else parent, prefix,
                                   isolated=arm == "isolated", reverse=arm == "reversed",
                                   linearize=arm == "batch")


if __name__ == "__main__":
    replay.run(FOLDER, code, evolve, replay.FOLDER, 212)
