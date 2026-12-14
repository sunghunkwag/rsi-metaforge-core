"""Feed a complete, checked development generation to Track R's existing improver.

The worker sees only the archive view. Proof labels, raw search traces and
the ranking of individual theorems stay outside the modifiable surface.
No remote plan is submitted and no confirmation is run here.
"""
import argparse
import json
from pathlib import Path
import sys

from rsi6.improver import archive, check, meta, screen_audit as screens, surface
from rsi6.kernel.ledger import digest


def generation_summary(view):
    """Count completed generations, including every losing edit, in chronological order."""
    waves = {}
    for v in view:
        if v["kind"] == "B" and v["origin"] in ("internal", "lm"):
            waves.setdefault(v["meta_generation"], []).append(v)
    rows, stalled = [], 0
    for number, candidates in sorted(waves.items()):
        if any(v["screen"] is None or v["beats_parent"] is None for v in candidates):
            raise ValueError("incomplete generation")
        winners = [v for v in candidates if v["beats_parent"]]
        stalled = 0 if winners else stalled + 1
        rows.append(dict(generation=number, proposals=len(candidates), wins=len(winners),
                         internal=sum(v["origin"] == "internal" for v in candidates),
                         internal_wins=sum(v["origin"] == "internal" for v in winners),
                         stalled=stalled))
    return rows


def batches(plan, number, view):
    """Require exactly the version hashes frozen for this wave."""
    requested = []
    for job in plan["jobs"]:
        args = job["args"]
        if args[0] == "screen":
            if job["module"] != "rsi6.improver.run":
                raise ValueError("unexpected screening runner")
            requested.extend(args[i+1] for i, key in enumerate(args) if key == "--builder")
    eligible = {v["hash"] for v in view if v["kind"] == "B" and v["meta_generation"] == number
                and v["origin"] in ("internal", "lm")}
    if not eligible or set(requested) != eligible or len(requested) != len(eligible):
        raise ValueError("plan differs from the archived generation")
    return requested


def internal_lineage(records):
    """Return internal edits whose entire builder ancestry consists of internal edits back to B0."""
    kinds, internal = {}, set()
    for v in records:
        if v["type"] != "version":
            continue
        h, parent, kind = v["hash"], v["parent"], v["kind"]
        # Check order before archive.view walks the parent links. Every edge must point backwards.
        if h in kinds or (parent is not None and kinds.get(parent) != kind):
            raise ValueError("invalid archive ancestry")
        kinds[h] = kind
        if kind == "B" and v["origin"] == "internal" and parent in internal:
            internal.add(h)
        if h == screens.B0 and kind == "B" and v["origin"] == "seed" and parent is None:
            internal.add(h)
    internal.discard(screens.B0)
    return internal


def accept(folder, plan_file, number, run_id, *, record=False, path=archive.PATH):
    """Validate the entire batch before an append. Replaying an identical run adds nothing."""
    folder, plan_file = Path(folder), Path(plan_file)
    book = archive.open_archive(path)
    initial = book.head()
    lineage = internal_lineage(book.records)
    view = archive.view(book)
    by_hash = {v["hash"]: v for v in view}
    plan = json.loads(plan_file.read_bytes())
    ordered = batches(plan, number, view)
    files = sorted(folder.rglob("screen_*.json*"))
    raw = {check.load(str(f))["builder"]: f.relative_to(folder).as_posix() for f in files}
    if set(ordered) != set(raw) or len(files) != len(ordered):
        raise ValueError("need exactly one output per planned builder")
    report = screens.audit(files, archive_path=path)
    prior = {r["hash"]: r for r in book.records if r["type"] == "screen"}
    pending = []
    for h in ordered:
        v, row = by_hash[h], report["versions"][h]
        parent = by_hash.get(v["parent"])
        if (not parent or not parent["screen"] or parent["screen"]["of"] != screens.PANEL
                or row["parent_proved"] != parent["screen"]["proved"] or v["parent"] in raw):
            raise ValueError("missing or ineligible parent screen")
        data = dict(plan=plan_file.stem, run_id=run_id, proved=row["proved"], of=screens.PANEL,
                    cpu_seconds=row["cpu_seconds"], margin=screens.MARGIN,
                    parent_proved=row["parent_proved"], raw=raw[h])
        if h in prior:
            expected = {("run" if k == "run_id" else k): val for k, val in data.items()}
            if any(prior[h][k] != val for k, val in expected.items()):
                raise ValueError("a different result is already recorded")
        else:
            pending.append((h, data))

    def summarize(rows):
        return dict(proposals=len(rows), wins=sum(r["beats_parent"] for r in rows),
                    best=max((r["proved"] for r in rows), default=None),
                    cpu_seconds=round(sum(r["cpu_seconds"] for r in rows), 2))

    versions = report["versions"]
    report.update(all_candidates=summarize(versions.values()),
                  internal_only=summarize([r for r in versions.values() if r["origin"] == "internal"]),
                  internal_lineage=summarize([r for h, r in versions.items() if h in lineage]))
    if record:
        if archive.open_archive(path).head() != initial:
            raise ValueError("archive advanced during verification")
        for h, data in pending:
            archive.add_screen(book, h, **data)
    report.update(recorded=record, run_id=run_id, plan_digest=digest(plan), archive_head=book.head(),
                  needs_development_check=[h for h, r in report["versions"].items()
                                           if r["beats_parent"] and r["beats_baseline"]])
    if record:
        report["progress"] = generation_summary(archive.view(book))
    return report


def propose_next(improver, *, path=archive.PATH, root=surface.VERSIONS, runs_dir=None):
    """Resume from screened versions. Keep a stalled run for diagnosis after six misses."""
    book = archive.open_archive(path)
    view = archive.view(book)
    progress = generation_summary(view)
    if not progress or progress[-1]["stalled"] >= 6:
        raise ValueError("no complete wave or six consecutive misses, review the archive")
    if not any(v["kind"] == "I" and v["hash"] == improver for v in view):
        raise ValueError("unknown improver")
    number = progress[-1]["generation"] + 1
    name = f"track-r-mg{number}"
    directory = Path(runs_dir) if runs_dir else Path(meta.PACKAGE) / "runs"
    if (directory / (name + ".json")).exists():
        raise ValueError("the next plan already exists")
    result = meta.propose(improver, number, number, name, archive_path=path, versions_root=root,
                          runs_dir=directory)
    return dict(**result, previous_head=book.head(), generation=number, seed=number, plan=name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    read = sub.add_parser("check")
    read.add_argument("--folder", type=Path, required=True)
    read.add_argument("--plan", type=Path, required=True)
    read.add_argument("--generation", type=int, required=True)
    read.add_argument("--run-id", type=int, required=True)
    read.add_argument("--record", action="store_true")
    propose = sub.add_parser("propose")
    propose.add_argument("--improver", required=True)
    args = parser.parse_args()
    if args.action == "check":
        sys.setrecursionlimit(20000)
        report = accept(args.folder, args.plan, args.generation, args.run_id, record=args.record)
    else:
        report = propose_next(args.improver)
    print(json.dumps(report, indent=1, allow_nan=False))


if __name__ == "__main__":
    main()
