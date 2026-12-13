"""Track R: the archive (fixed machinery; versions of I read it only as data the harness hands them).

An append-only, hash-chained JSONL file (the ledger's format, ``rsi6/kernel/ledger.py``) at
``rsi6/results/track_r/archive.jsonl``. Two kinds of record:

* ``version``: a version of B or I entered the archive: its hash, kind, parent, origin (``seed`` for B0 and I0,
  ``internal`` for an edit made by an improver's operators, ``lm`` for a language-model proposer's,
  ``calibration`` for the null calibration's versions, which are never parents), the improver version that proposed
  it, its meta-generation, its edits, the digest of its diff, its genome and the edit model's features;
* ``screen``: a screening result of a version: the plan, the run, the screened count, its parent's, the gain, and
  whether it beats its parent by more than the registered margin.

``view`` merges them into one dict per version, the form an improver's ``choose_parents``, ``propose`` and
``edit_events`` take.
"""
from __future__ import annotations

import os

from rsi6.kernel.ledger import Ledger

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(os.path.dirname(HERE), "results", "track_r", "archive.jsonl")
ORIGINS = ("seed", "internal", "lm", "calibration")


def open_archive(path: str = PATH) -> Ledger:
    return Ledger(path)


def add_version(book: Ledger, kind: str, h: str, parent, origin: str, genome: dict, improver=None,
                meta_generation=None, edits=None, diff_sha256=None, features=None, note=None) -> dict:
    if origin not in ORIGINS:
        raise ValueError(origin)
    if any(r["type"] == "version" and r["hash"] == h for r in book.records):
        raise ValueError(f"{h[:16]} is already in the archive")
    return book.append({"type": "version", "kind": kind, "hash": h, "parent": parent, "origin": origin,
                        "improver": improver, "meta_generation": meta_generation, "edits": edits or [],
                        "diff_sha256": diff_sha256, "genome": genome, "features": features, "note": note})


def add_screen(book: Ledger, h: str, plan: str, run_id, proved: int, of: int, cpu_seconds: float, margin: int,
               parent_proved=None, raw=None) -> dict:
    gain = None if parent_proved is None else proved - parent_proved
    return book.append({"type": "screen", "hash": h, "plan": plan, "run": run_id, "proved": proved, "of": of,
                        "cpu_seconds": cpu_seconds, "parent_proved": parent_proved, "gain": gain, "margin": margin,
                        "beats_parent": None if gain is None else gain > margin, "raw": raw})


def view(book: Ledger) -> list:
    """One dict per version (screen results merged in), with its depth, the fields its lineage edited, and the rank
    of its screened score among the screened versions."""
    out, by = [], {}
    for r in book.records:
        if r["type"] == "version":
            d = {k: v for k, v in r.items() if k not in ("idx", "prev", "h", "type")}
            d["screen"] = None
            by[r["hash"]] = d
            out.append(d)
        elif r["type"] == "screen" and r["hash"] in by:
            d = by[r["hash"]]
            d["screen"] = {"proved": r["proved"], "of": r["of"], "plan": r["plan"]}
            d["gain"], d["beats_parent"] = r["gain"], r["beats_parent"]
    for d in out:
        depth, fields, p = 0, [], d
        while p.get("parent") in by:
            fields += [f"{e.get('component')}.{e.get('field')}" for e in p.get("edits", [])]
            p = by[p["parent"]]
            depth += 1
        d["depth"], d["lineage_fields"] = depth, fields
    scored = sorted((d for d in out if d["screen"] is not None and d["origin"] != "calibration"),
                    key=lambda d: d["screen"]["proved"])
    for i, d in enumerate(scored):
        d["score_rank"] = (i + 1) / len(scored)
    return [d for d in out if d["origin"] != "calibration"]
