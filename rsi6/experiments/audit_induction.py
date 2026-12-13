"""Audit program inheritance, counterfactual forks and independent proof checks."""
import json

import numpy as np

from rsi6.experiments import continue_induction as late, dev_recursive_induction as early
from rsi6.experiments import induction_proofs as proofs, induction_reading as stats
from rsi6.kernel.ledger import digest
from rsi6.learner import recursive_induction as core


def check(condition, message):
    if not condition:
        raise ValueError(message)


def chain(first, second):
    check(first["digest"] == second["parent"], "broken G4 boundary")
    seen = set(first["split"]["support"] + first["split"]["guard"] + first["split"]["final"])
    events = []
    for record, offset in ((first, 0), (second, 4)):
        check(record["digest"] == digest({k: v for k, v in record.items() if k != "digest"}),
              "invalid fit digest")
        split = record["split"]
        for a in early.BUILDERS:
            initial = first["states"][a][-1] if offset else core.start()
            check(record["states"][a][0] == initial, "wrong initial state")
        for i, train in enumerate(split["train"]):
            new_ids = train + split["valid"][i]
            check(not seen.intersection(new_ids) and len(set(new_ids)) == len(new_ids), "block reuse")
            seen.update(new_ids)
            for a in early.BUILDERS:
                log = record["logs"][a][i]
                source = "full" if a == "same_evidence" else a
                parent = core.start() if a == "reset" else record["states"][source][i]
                check(log["parent"] == digest(parent), "wrong parent")
                check(log["builder"] == digest(parent["policy"] if a == "full" else None),
                      "wrong builder")
                check(log["train"] == train and log["validation"] == split["valid"][i], "wrong cases")
                v, g = log["before"]
                w, h = log["after"]
                accept = w < v - 1e-12 and h <= g + 1e-12
                expected = dict(generation=parent["generation"]+1, consumed=sorted(parent["consumed"]+new_ids),
                                policy=log["proposal"] if accept else parent["policy"])
                check(accept == log["accepted"] and expected == record["states"][a][i+1]
                      and log["child"] == digest(expected), "decision or rollback mismatch")
            f, c = (record["logs"][a][i] for a in ("full", "same_evidence"))
            check(f["tape_digest"] == c["tape_digest"] and f["before"] == c["before"],
                  "different evidence or reference")
            different = core.topology(f["proposal"]) != core.topology(c["proposal"])
            learned = record["states"]["full"][i]["policy"] is not None
            events.append(dict(generation=offset+i+1, accepted=f["accepted"], distinct=different,
                               counterfactual_accepted=c["accepted"],
                               recursive=bool(learned and different and f["accepted"])))
    check(len(events) == 12 and not events[0]["distinct"], "incorrect generation count or founder")
    return events


def replay_witnesses(scores, split):
    db, checker, library = proofs._world()[:3]
    seen = set()
    for p in stats.PANELS:
        runs = list(scores["raw"][p]["proof"].values())
        runs.extend(item["result"] for item in scores["matched"][p]["proof"].values()
                    if item["status"] == "extra")
        for entry in runs:
            labels = split["probes"][p]
            check(list(entry["results"]) == labels and len(labels) == len(entry["scores"]), "wrong panel")
            for name, value in zip(labels, entry["scores"]):
                proof = entry["results"][name]["proof"]
                check(value == int(proof is not None), "invalid proof count")
                if proof:
                    key = (name, tuple(proof))
                    if key not in seen:
                        proofs._verify(db, checker, library, name, proof)
                        seen.add(key)
    return seen


def measured(scores, start, end):
    tables = {}
    for panel, tasks in scores["raw"].items():
        tables[panel] = {}
        for d, records in tasks.items():
            tables[panel][d] = dict(full=[records[f"G{i}"]["scores"] for i in range(start, end+1)],
                                    **{a: [records[a]["scores"]] for a in stats.CONTROLS})
    return tables


def audit():
    folder = early.FOLDER
    first = early.read_fit(folder / "fit.json")
    second = late.read_fit(folder / "continuation.json")
    events = chain(first, second)
    a, b = [json.loads((folder / name).read_bytes()) for name in ("scores.json", "late_scores.json")]
    check(first["digest"] == a["fit_digest"] and second["digest"] == b["fit_digest"]
          and b["original_digest"] == digest(a), "score linkage mismatch")
    proof_ids = set()
    targets, inputs = early.transfer.load()
    check(inputs == a["inputs"], "changed classification inputs")
    for scores, record in ((a, first), (b, second)):
        proof_ids.update(replay_witnesses(scores, record["split"]))
        for p, domains in targets.items():
            for d, (_, _, q, truth) in domains.items():
                for item in scores["raw"][p][d].values():
                    forecasts = core.predict(item["tree"], q)
                    np.testing.assert_allclose(forecasts, item["probabilities"], rtol=0, atol=1e-12)
                    losses = np.square(forecasts).sum(axis=1) + 1 - 2*forecasts[np.arange(len(q)), truth]
                    np.testing.assert_allclose(-losses, item["scores"], rtol=0, atol=1e-12)
    initial = stats.reading(measured(a, 0, 4))
    final = late.stats.reading(measured(b, 4, 12), initial["holm"])
    check(initial == a["reading"] and final == b["reading"], "statistical mismatch")
    unmatched = {name: [f"{p}/{d}/{key}" for p, panel in record["matched"].items()
                        for d, pairs in panel.items() for key, values in pairs.items() if not values["matched"]]
                 for name, record in (("first", a), ("later", b))}
    return dict(gates=48, accepted=[e["generation"] for e in events if e["accepted"]],
                recursive=[e["generation"] for e in events if e["recursive"]], events=events,
                distinct_proofs=len(proof_ids), unmatched=unmatched, comparisons=len(final["holm"]),
                original_streak=initial["longest_common_streak"], late_streak=final["longest_common_streak"],
                verified=True)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True))
