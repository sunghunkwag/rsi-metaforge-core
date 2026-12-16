"""Replay a proposal batch and inspect the costs actually offered to the improver.

    python -m rsi6.improver.proposal_audit PATH/TO/internal.json

The second preview masks edit features in a copy of the pre-proposal
archive. No proposal is stored or screened. Sampling can consume random
draws differently in the two calls, so this cannot measure a quality gain.
"""
import argparse
from itertools import combinations
import json
from pathlib import Path
from types import SimpleNamespace

from rsi6.improver import archive, meta, surface


def _snapshot(batch, path):
    records = archive.open_archive(path).records
    end = next((i for i, r in enumerate(records) if r["h"] == batch["previous_head"]), None)
    if end is None:
        raise ValueError("missing proposal snapshot")
    prior = records[:end+1]
    view = archive.view(SimpleNamespace(records=prior))
    incumbent = meta.incumbent(view)["hash"]
    if incumbent != batch["incumbent"]:
        raise ValueError("different incumbent")
    return view, records[end+1:]


def evidence(batch, *, path=archive.PATH):
    """Account for I0's available edit groups without changing any reward or proposal."""
    view, _ = _snapshot(batch, path)
    if batch["improver"] != "ca054502e2e6c79d8a85ec1e8085aeb4560cc6cce965c4dd91ed4b5b45810fae":
        raise ValueError("the group rule is specific to I0")
    groups = {}
    for v in view:
        if v["kind"] == "B" and v["parent"] and v["screen"] and v["features"]:
            groups.setdefault((v["meta_generation"], v["parent"]), []).append(v)
    rows = []
    for (generation, parent), kids in sorted(groups.items()):
        gains = [k["gain"] for k in kids]
        best = max(kids, key=lambda k: k["gain"])
        unequal = [(a, b) for a, b in combinations(kids, 2) if a["gain"] != b["gain"]]
        rows.append(dict(generation=generation, parent=parent, children=len(kids),
                         smallest_gain=min(gains), largest_gain=max(gains),
                         pairs=len(kids) * (len(kids) - 1) // 2, unequal_pairs=len(unequal),
                         unequal_with_identical_features=sum(a["features"] == b["features"] for a, b in unequal),
                         eligible=len(kids) >= 2 and best["beats_parent"]))
    events = sum(row["eligible"] for row in rows)
    if events != batch["edit_events"]:
        raise ValueError("group count disagrees with the proposal worker")
    return dict(archive_head=batch["previous_head"], edit_events=events,
                groups_with_different_scores=sum(row["unequal_pairs"] > 0 for row in rows),
                totals={key: sum(row[key] for row in rows)
                        for key in ("children", "pairs", "unequal_pairs", "unequal_with_identical_features")},
                groups=rows)


def replay(batch, *, path=archive.PATH, root=surface.VERSIONS):
    view, later = _snapshot(batch, path)
    incumbent = batch["incumbent"]
    job = dict(improver=batch["improver"], incumbent=incumbent, seed=batch["seed"],
               root=str(Path(root).resolve()), trace_costs=True)

    def preview(rows):
        result = meta.preview(dict(job, view=rows))
        seen = {v["hash"] for v in view}
        entered = []
        for kid in result["children"]:
            src = surface.read("B", kid["parent"], root)
            h = surface.digest(surface.set_genome(src, kid["genome"]))
            if h not in seen:
                entered.append(h)
                seen.add(h)
        pools = result["costs"]
        return dict(parents=result["parents"], edit_events=result["edit_events"],
                    model=result["edit_model"], costs=pools, preview_cpu_ns=result["cpu_ns"],
                    pools_with_distinct_costs=sum(len(set(p["values"])) > 1 for p in pools),
                    ranked_slots=sum(c["ranked"] for c in result["children"]), novel_hashes=entered)

    actual = preview(view)
    if (actual["parents"] != batch["parents"] or actual["edit_events"] != batch["edit_events"]
            or actual["novel_hashes"] != batch["made"]):
        raise ValueError("proposal replay differs from the batch")
    stored = [r["hash"] for r in later if r["type"] == "version" and r["kind"] == "B"
              and r["origin"] == "internal" and r["meta_generation"] == batch["generation"]]
    if stored != batch["made"]:
        raise ValueError("archive differs from the batch")
    masked = preview([dict(v, features=None) for v in view])
    return dict(archive_head=batch["previous_head"], incumbent=incumbent, improver=batch["improver"],
                seed=batch["seed"], observed=actual, without_edit_features=masked,
                identical_parents=actual["parents"] == masked["parents"],
                shared_hashes=sorted(set(actual["novel_hashes"]) & set(masked["novel_hashes"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("--evidence", action="store_true", help="count I0 training groups in the original snapshot")
    args = parser.parse_args()
    reader = evidence if args.evidence else replay
    print(json.dumps(reader(json.loads(args.batch.read_bytes())), indent=1, allow_nan=False))
