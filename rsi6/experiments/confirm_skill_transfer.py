"""Score the unchanged checkpoints on new series and new rows of the evaluation laws."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6.experiments import paired, transfer_confirmation, transfer_reading
from rsi6.experiments.dev_skill_transfer import STUDY, fingerprints, score_domain
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest


def sensitivity(scores):
    result = {}
    for name, panel in scores.items():
        result[name] = {}
        for domain, arms in panel.items():
            delta = np.diff(np.asarray(arms["full"])[3:7], axis=0)
            n = delta.shape[1]
            excluding = (delta.sum(axis=1, keepdims=True) - delta) / (n - 1)
            retained = np.all(excluding > transfer_reading.EPSILON, axis=0)
            result[name][domain] = dict(items=n, retained=int(retained.sum()),
                                        minimum_step_gains=excluding.min(axis=1).tolist())
    return result


def verify_interval(original, new):
    family = {k: row["p"] for k, row in original["holm"].items()}
    family.update({"repeat/" + k: row["p"] for k, row in new["holm"].items()
                   if k.startswith(("A/", "B/"))})
    if len(family) != 116:
        raise ValueError("unexpected comparison family")
    adjusted = paired.holm(family)
    selected = ("G4-G3", "G5-G4", "G6-G5", "endpoint")
    keys = [f"{panel}/{domain}/{test}" for panel in transfer_reading.PANELS
            for domain in transfer_reading.FLOORS for test in selected]
    positive = all(new["panels"][name][domain]["endpoint"]["gain"] > transfer_reading.EPSILON
                   for name in transfer_reading.PANELS for domain in transfer_reading.FLOORS)
    window = new["transitions"][3:6]
    if [step["generation"] for step in window] != [4, 5, 6]:
        raise ValueError("unexpected generation window")
    passed = positive and all(step["joint_positive"] for step in window)
    significant = all(adjusted[prefix + k]["rejected"] for prefix in ("", "repeat/") for k in keys)
    return dict(fixed_window_passed=passed,
                fixed_floors_passed=positive and all(step["joint_practical"] for step in window),
                both_statistically_supported=passed and original["inferential_passed"] and significant,
                holm_116=adjusted)


def evaluate():
    frozen = json.loads((STUDY / "policies.json").read_bytes())
    first = json.loads((STUDY / "scores.json").read_bytes())
    if (frozen["digest"] != digest({k: v for k, v in frozen.items() if k != "digest"})
            or first["fit_digest"] != frozen["digest"] or frozen["code"] != fingerprints()):
        raise ValueError("changed policies, scoring code or primary record")
    panels, source = transfer_confirmation.load(frozen["source"])
    if (source["ids_sha256"] != "f038c1e3b3b15e4e69185b24427039ce140389bcfd861c83af365da712a1d71a"
            or source["index_sha256"] != "3eb2fd41b375c0120b3a55f51d9e065c3b1d3a1cd061ec251bab12f8fb2c109c"):
        raise ValueError("confirmation examples differ from the frozen split")
    scores, times = {}, {}
    for name, panel in panels.items():
        scores[name], times[name] = {}, {}
        for domain, tasks in panel.items():
            states = frozen["panels"][name]["states"]
            scores[name][domain], times[name][domain] = score_domain(tasks, states)
    original = first["reading"]
    previous = {k.removeprefix("previous/"): v["p"] for k, v in original["holm"].items()
                if k.startswith("previous/")}
    new = transfer_reading.reading(scores, previous)
    checks = verify_interval(original, new)
    for name, panel in new["panels"].items():
        for domain, row in panel.items():
            tests = {f"G{i}-G{i - 1}": step for i, step in enumerate(row["steps"], 1)}
            tests.update(endpoint=row["endpoint"], **row["controls"])
            for test, result in tests.items():
                result.update(checks["holm_116"][f"repeat/{name}/{domain}/{test}"])
    for i, step in enumerate(new["transitions"]):
        step["joint_significant"] = step["joint_positive"] and all(
            row["steps"][i]["rejected"] for panel in new["panels"].values() for row in panel.values())
    code = {path.name: hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
            for path in (Path(__file__), Path(transfer_confirmation.__file__), STUDY / "CONFIRMATION.md")}
    return dict(fit_digest=frozen["digest"], code=code, source=source, scores=scores, cpu=times,
                panels=new["panels"], transitions=new["transitions"],
                leave_one_out=dict(primary=sensitivity(first["scores"]), repeat=sensitivity(scores)),
                **checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output file")
    save_new(args.out, evaluate())
