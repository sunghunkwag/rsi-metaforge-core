"""Rehearse an internal edit of I on one immutable Track R archive snapshot.

Both arms use the ordinary proposal worker. All derived versions stay
in a temporary store. This procedure cannot select or score a winner.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rsi6.improver import archive, meta, sandbox, surface
from rsi6.kernel.ledger import digest


def snapshot(path, head):
    """Use a verified prefix even after the active archive has grown."""
    book = archive.open_archive(path)
    for i, row in enumerate(book.records):
        if row["h"] == head:
            book.records = book.records[:i+1]
            return archive.view(book)
    raise ValueError("unknown archive head")


def edited_source(source, result):
    """Only the declared field of the original literal may change."""
    edit = result["edit"]
    expected = surface.genome(source)
    target = expected
    *path, key = edit["field"].split(".")
    for part in path:
        target = target[part]
    if digest(target[key]) != digest(edit["old"]):
        raise ValueError("wrong previous value")
    target[key] = edit["new"]
    if digest(expected) != digest(result["genome"]):
        raise ValueError("unexpected change outside the declared field")
    if digest(edit["old"]) == digest(edit["new"]):
        return source
    child = surface.set_genome(source, expected)
    if surface.genome(child) != expected or sandbox.audit_source(child):
        raise ValueError("invalid edited improver")
    return child


def compare(parent, child):
    """Compare ordered lists separately from the sets of distinct proposals."""
    a, b = set(parent), set(child)
    return dict(parent_slots=len(parent), child_slots=len(child),
                parent_distinct=len(a), child_distinct=len(b), common=len(a & b),
                parent_only=len(a - b), child_only=len(b - a), identical_order=parent == child)


def arm(job, builders):
    result = meta.preview(job)
    replay = meta.preview(job)
    cpu = [result.pop("cpu_ns"), replay.pop("cpu_ns")]
    if digest(result) != digest(replay):
        raise ValueError("proposal replay changed")
    for kid in result["children"]:
        parent = kid["parent"]
        if parent not in result["parents"] or parent not in builders:
            raise ValueError("ineligible parent")
        source = builders[parent]
        version = surface.set_genome(source, kid["genome"])
        if surface.genome(version) != kid["genome"] or sandbox.audit_source(version):
            raise ValueError("invalid builder proposal")
        kid.update(origin="internal", builder=surface.digest(version),
                   diff_sha256=surface.digest(surface.diff(source, version)),
                   key=digest([parent, kid["genome"]]))
    return dict(improver=job["improver"], cpu_ns=cpu, replay_identical=True, **result)


def rehearse(improver, edit_seed, seeds, head, *, path=archive.PATH, versions=surface.VERSIONS):
    if len(set(seeds)) != len(seeds) or len(seeds) < 2:
        raise ValueError("at least two distinct proposal seeds required")
    view = snapshot(path, head)
    if not any(v["hash"] == improver and v["kind"] == "I" for v in view):
        raise ValueError("improver outside the eligible snapshot")
    incumbent = meta.incumbent(view)["hash"]
    builders = {v["hash"]: surface.read("B", v["hash"], versions) for v in view
                if v["kind"] == "B" and v["screen"] is not None}
    source = surface.read("I", improver, versions)
    with TemporaryDirectory() as root:
        for kind, h, src in (("I", improver, source), ("B", incumbent, builders[incumbent])):
            if surface.store(kind, src, root) != h:
                raise ValueError("version hash mismatch")
        mutation = meta.preview(dict(root=root, improver=improver, seed=edit_seed, self_edit=True))
        child = edited_source(source, mutation)
        successor = surface.store("I", child, root)
        mutation.update(origin="internal", parent=improver, successor=successor, seed=edit_seed,
                        changed=successor != improver, diff=surface.diff(source, child))
        pairs = []
        keys = {"parent": [], "child": []}
        for seed in seeds:
            pair = {"seed": seed}
            for name, h in (("parent", improver), ("child", successor)):
                job = dict(root=root, improver=h, incumbent=incumbent, seed=seed, view=view)
                pair[name] = arm(job, builders)
                keys[name].append([k["key"] for k in pair[name]["children"]])
            pair["comparison"] = compare(keys["parent"][-1], keys["child"][-1])
            pairs.append(pair)
    counts = compare(sum(keys["parent"], []), sum(keys["child"], []))
    for name, rows in keys.items():
        counts[name + "_cross_seed_repeats"] = sum(len(set(row)) for row in rows) - counts[name + "_distinct"]
    return dict(archive_head=head, view_digest=digest(view), incumbent=incumbent, eligible_parents=len(builders),
                mutation=mutation, pairs=pairs, totals=counts, screened=False)


def verify(record):
    """Recreate both programs and every child from the pinned archive, excluding CPU timings."""
    def deterministic(data):
        data = deepcopy(data)
        del data["mutation"]["cpu_ns"]
        for pair in data["pairs"]:
            for name in ("parent", "child"):
                del pair[name]["cpu_ns"]
        return digest(data)

    change = record["mutation"]
    repeat = rehearse(change["parent"], change["seed"], [p["seed"] for p in record["pairs"]],
                      record["archive_head"])
    if deterministic(record) != deterministic(repeat):
        raise ValueError("the recorded proposals differ from the replay")
    return repeat["totals"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--head", required=True)
    parser.add_argument("--improver", required=True)
    parser.add_argument("--edit-seed", type=int, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new output file")
    result = rehearse(args.improver, args.edit_seed, args.seeds, args.head)
    data = json.dumps(result, allow_nan=False, separators=(",", ":"))
    with args.out.open("x", encoding="utf-8", newline="\n") as f:
        f.write(data + "\n")
    print(json.dumps(result["totals"]))


if __name__ == "__main__":
    main()
