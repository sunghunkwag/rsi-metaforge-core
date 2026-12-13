"""Check the G28 disk boundary and reproduce all G25 to G32 decisions."""
import json

from rsi6.experiments import annual_momentum as study
from rsi6.kernel.ledger import digest


def check(ok, message):
    if not ok:
        raise ValueError(message)


def audit():
    folder = study.ROOT / "results/annual_momentum"
    mid, final = [study.read(folder / f"g{g}.json") for g in (28, 32)]
    data = study.load()
    _, parents, _, meta = data
    check(digest(meta) == study.SOURCE, "unexpected data")
    for record, g in ((mid, 28), (final, 32)):
        check(record["through"] == g, "wrong generation")
        study.resume(record, meta, parents)
    direct = study.run(data, 32)
    check(direct["sessions"] == final["sessions"], "uninterrupted states differ")
    seen, report = set(), {}
    for p in study.PANELS:
        current = final["sessions"][p]
        keys = set(current["consumed"])
        check(len(keys) == 4160 and not keys.intersection(seen), "wrong case partition")
        seen.update(keys)
        trace = final["logs"][p]
        check(trace[:4] == mid["logs"][p] and mid["sessions"][p]["digest"] == trace[3]["digest"],
              "G28 checkpoint differs from the G32 prefix")
        admitted, rejected = [], []
        for g, (item, other) in enumerate(zip(trace, direct["logs"][p]), 25):
            check(item["digest"] == other["digest"] and item["decision"] == other["decision"],
                  f"different replay at G{g}")
            decision = item["decision"]
            (admitted if decision["accepted"] else rejected).append(g)
        report[p] = dict(accepted=admitted, rejected=rejected, digest=current["digest"],
                         used=len(keys), validation_improvements=sum(
                             r["decision"]["after"] < r["decision"]["before"] - 1e-12 for r in trace),
                         retention_failures=sum(r["decision"]["retention_after"] >
                                                r["decision"]["retention_before"] + 1e-12 for r in trace))
    return dict(panels=report, unique_ids=len(seen), through=32, replay_equal=True)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True))
