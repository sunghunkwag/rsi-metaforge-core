"""Reproduce the two proposal previews at the exact generation-two archive head.

Run from the repository root with python -m rsi6.results.track_r.mg03_20261214.replay_proposals.
Only the proposal worker runs. No version, result or archive entry is written.
"""
import json
from pathlib import Path
from types import SimpleNamespace

from rsi6.improver import archive, meta, surface


def main():
    folder = Path(__file__).resolve().parent
    trace = json.loads((folder / "ranking.json").read_bytes())
    actual = json.loads((folder / "internal.json").read_bytes())
    records = archive.open_archive().records
    end = next(i for i, r in enumerate(records) if r["h"] == trace["archive_head"])
    view = archive.view(SimpleNamespace(records=records[:end+1]))
    incumbent = meta.incumbent(view)["hash"]
    assert incumbent == trace["incumbent"] == actual["incumbent"]
    assert trace["archive_head"] == actual["previous_head"]
    assert trace["seed"] == actual["seed"] and trace["improver"] == actual["improver"]
    for key in ("observed", "without_edit_features"):
        rows = view if key == "observed" else [dict(v, features=None) for v in view]
        result = meta.preview(dict(improver=trace["improver"], incumbent=incumbent, seed=trace["seed"], view=rows))
        assert result["parents"] == trace["parents"] == actual["parents"]
        assert result["edit_events"] == trace[key]["edit_events"]
        assert result["edit_model"] == trace[key]["model"]
        proposals = []
        for child in result["children"]:
            src = surface.set_genome(surface.read("B", child["parent"]), child["genome"])
            proposals.append(dict(parent=child["parent"], ranked=child["ranked"],
                                  edits=child["edits"], hash=surface.digest(src)))
        assert proposals == trace[key]["proposals"]
        if key == "observed":
            assert [p["hash"] for p in proposals] == trace[key]["entered"] == actual["made"]
        print(key, len(proposals), "proposals,", result["edit_events"], "edit events")


if __name__ == "__main__":
    main()
