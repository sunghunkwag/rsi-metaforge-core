"""Replay a proposal batch and inspect the costs actually offered to the improver.

    python -m rsi6.improver.proposal_audit PATH/TO/internal.json

The second preview masks edit features in a copy of the pre-proposal
archive. No proposal is stored or screened. Sampling can consume random
draws differently in the two calls, so this cannot measure a quality gain.
"""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

from rsi6.improver import archive, meta, surface


def replay(batch, *, path=archive.PATH, root=surface.VERSIONS):
    records = archive.open_archive(path).records
    end = next((i for i, r in enumerate(records) if r["h"] == batch["previous_head"]), None)
    if end is None:
        raise ValueError("missing proposal snapshot")
    prior = records[:end+1]
    view = archive.view(SimpleNamespace(records=prior))
    incumbent = meta.incumbent(view)["hash"]
    if incumbent != batch["incumbent"]:
        raise ValueError("different incumbent")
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
    stored = [r["hash"] for r in records[end+1:] if r["type"] == "version" and r["kind"] == "B"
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
    print(json.dumps(replay(json.loads(parser.parse_args().batch.read_bytes())), indent=1, allow_nan=False))
