"""Track R: the archive (fixed machinery; versions of I read it only as data the harness hands them).

An append-only, hash-chained JSONL file (the ledger's format, ``rsi6/kernel/ledger.py``). Two kinds of record:

* ``version``: a version of B or I entered the archive: its hash, kind, parent, origin (``seed`` for B0 and I0,
  ``internal`` for an edit made by an improver's operators, ``lm`` for a language-model proposer's,
  ``calibration`` for the null calibration's versions, which are never parents), the improver version that proposed
  it, its meta-generation, its edits, the digest of its diff, its genome and the edit model's features;
* ``screen``: a screening result of a version: the plan, the run, the screened count, its parent's, the gain, and
  whether it beats its parent by more than the registered margin.

``view`` merges them into one dict per version, the form an improver's ``choose_parents``, ``propose`` and
``edit_events`` take.

**Main's line (instruction 36, 2026-12-15).** The scheduled runs continue Track R on ``main`` alone and never append to
the two hash-chained files that the second Track R line (draft pull requests #81 and #82) extends,
``rsi6/results/track_r/archive.jsonl`` (``SHARED``) and ``rsi6/ledger/main.jsonl``. Main's line keeps its archive in
``archive_main.jsonl`` (``PATH``), which begins with the 19 records both lines share, byte for byte, and its ledger
records in ``rsi6/ledger/track_r_main.jsonl`` (``LEDGER``), whose first record names the hash of shared ledger record
9923 (``ANCHOR``). ``start_main_line`` writes both, once.
"""
from __future__ import annotations

import hashlib
import os

from rsi6.kernel.ledger import Ledger

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
SHARED = os.path.join(PACKAGE, "results", "track_r", "archive.jsonl")      # never appended to by main's line
SHARED_RECORDS = 19
PATH = os.path.join(PACKAGE, "results", "track_r", "archive_main.jsonl")   # main's line
SHARED_LEDGER = os.path.join(PACKAGE, "ledger", "main.jsonl")              # never appended to by main's line
LEDGER = os.path.join(PACKAGE, "ledger", "track_r_main.jsonl")             # main's line
ANCHOR = {"file": "rsi6/ledger/main.jsonl", "idx": 9923,
          "h": "bd21a5e3b1b7aad9b4f8a01c4250f5b452fb42037bdd558d81c148eaede1b675"}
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


def open_ledger(path: str = LEDGER) -> Ledger:
    """Main's line's ledger chain (``LEDGER``)."""
    return Ledger(path)


def start_main_line(utc: str, shared: str = SHARED, path: str = PATH, shared_ledger: str = SHARED_LEDGER,
                    ledger_path: str = LEDGER) -> dict:
    """Instruction 36: the archive of main's line begins with the ``SHARED_RECORDS`` records both lines share, copied
    byte for byte (so that its hash chain is theirs), and its ledger chain begins with a record naming the hash of
    shared ledger record ``ANCHOR["idx"]``. Refuses to run if either file exists or the shared files differ from what
    the anchor names."""
    if os.path.exists(path) or os.path.exists(ledger_path):
        raise FileExistsError("main's line has already started")
    with open(shared, "rb") as f:
        lines = f.read().splitlines(keepends=True)
    if len(lines) < SHARED_RECORDS:
        raise ValueError("the shared archive is shorter than the records both lines share")
    head = b"".join(lines[:SHARED_RECORDS])
    shared_book = Ledger(shared_ledger)
    anchor = shared_book.records[ANCHOR["idx"]]
    if anchor["h"] != ANCHOR["h"]:
        raise ValueError("shared ledger record 9923 is not the one instruction 36 names")
    with open(path, "wb") as f:
        f.write(head)
    book = open_archive(path)                     # verifies the copied chain
    ledger = Ledger(ledger_path)
    rec = ledger.append({
        "type": "track_r_main_line", "instruction": 36, "utc": utc,
        "what": "the first record of main's line of Track R: the scheduled runs continue Track R on main alone; this "
                "chain and the archive below hold main's line's records, so that the files the second Track R line "
                "extends (rsi6/ledger/main.jsonl and rsi6/results/track_r/archive.jsonl) are never appended to here",
        "anchor": dict(ANCHOR),
        "archive": {"file": "rsi6/results/track_r/archive_main.jsonl", "shared_records": SHARED_RECORDS,
                    "shared_head": book.records[-1]["h"],
                    "shared_sha256": hashlib.sha256(head).hexdigest()}})
    return rec
