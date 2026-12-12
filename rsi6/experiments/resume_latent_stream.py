"""Continue a development stream from a study panel or a prior continuation file."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from rsi6 import environments, fetch
from rsi6.experiments.dev_latent_stream import (
    DOMAINS, EPISODES, FIELDS, FRESH, PACKAGE, SEED, SUPPORT, make_learner, measure, tasks,
)
from rsi6.kernel import roles
from rsi6.kernel.environment import split
from rsi6.kernel.ledger import Ledger, digest
from rsi6.learner import plug


FORMAT = "latent-stream-continuation-v1"


def restore(record, panel):
    if "panels" in record:
        if panel not in ("A", "B"):
            raise ValueError("choose --panel A or B for a study run")
        if set(record["panels"]) != {"A", "B"}:
            raise ValueError("both original study panels are required")
        selected = record["panels"][panel]
        memory = selected["checkpoint"]
        if memory["latent_stream"]["episodes"] != len(selected["episodes"]):
            raise ValueError("checkpoint episode count differs from the selected panel")
        seen = {d: {"support": [], "fresh": []} for d in DOMAINS}
        # Reserve the original evaluation split of both panels even when resuming only one.
        for name in ("A", "B"):
            old = record["panels"][name]
            if len(old["episodes"]) != 2 * EPISODES:
                raise ValueError("incomplete study panel")
            previous = digest(None)
            for row in old["episodes"]:
                full = row["arms"]["full"]
                if full["memory_in"] != previous:
                    raise ValueError("broken checkpoint lineage")
                previous = full["memory_out"]
                task = row["task"]
                for side in ("support", "fresh"):
                    seen[task["domain"]][side].extend(task[side])
        expected = selected["episodes"][-1]["arms"]["full"]["memory_out"]
    else:
        if panel or record.get("format") != FORMAT:
            raise ValueError("use a continuation without --panel, or select a panel from run.json")
        if record.get("digest") != digest({k: v for k, v in record.items() if k != "digest"}):
            raise ValueError("damaged continuation record")
        memory, seen = record["checkpoint"], record["seen"]
        expected = record["measurement"]["memory_out"]
    if memory["latent_stream"]["version"] != 1 or digest(memory) != expected:
        raise ValueError("checkpoint version or memory digest differs")
    return memory, seen


def select_ids(env, history, support=None, fresh=None):
    if (support is None) != (fresh is None):
        raise ValueError("--support and --fresh must be supplied together")
    ids = set(env.instance_ids())
    train, _ = split(env, len(ids), 2 * EPISODES * FRESH)
    pools = {"support": set(train), "fresh": ids.difference(train)}
    supplied = {"support": support, "fresh": fresh}
    counts = {"support": SUPPORT, "fresh": FRESH}
    result = {}
    for side, pool in pools.items():
        used = set(history[side])
        if len(used) != len(history[side]) or not used.issubset(pool):
            raise ValueError(f"checkpoint {side} history disagrees with environment split")
        available = pool - used
        selected = supplied[side]
        if selected is None:
            selected = sorted(available)[:counts[side]]
            if len(selected) < counts[side]:
                raise ValueError(f"only {len(available)} unused {side} IDs; specify both pools explicitly")
        if (len(selected) < (2 if side == "support" else 1)
                or len(set(selected)) != len(selected) or not set(selected).issubset(available)):
            raise ValueError(f"invalid, reused, or out-of-split {side} IDs")
        result[side] = selected
    return result


def checked_proposal(record):
    proposal = plug.version("latent_stream") | FIELDS
    source = Path(plug.file_of("latent_stream")).read_text(encoding="utf-8").encode("utf-8")
    source_sha = hashlib.sha256(source).hexdigest()
    # The plug-in loader hashes raw bytes. Use LF for comparisons between checkouts.
    recorded = record["proposal"] | {"source_sha256": proposal["source_sha256"]}
    if recorded != proposal or source_sha != record["source_lf_sha256"]:
        raise ValueError("checkpoint was fitted with different learner code or settings")
    return proposal


def checked_environment(record, domain):
    if domain not in DOMAINS or roles.check(domain, Ledger(PACKAGE / "ledger/main.jsonl")) != "source":
        raise ValueError("continuation requires a released prediction domain")
    manifest = json.loads(Path(fetch.manifest_path(domain)).read_text(encoding="utf-8"))
    if digest(manifest) != record["manifests"][domain]:
        raise ValueError("environment manifest changed")
    return environments.load(domain)


def advance(record, panel, domain, support=None, fresh=None, seed=None):
    memory, seen = restore(record, panel)
    proposal = checked_proposal(record)
    env = checked_environment(record, domain)
    # An incomplete history could release a previously scored case back into circulation.
    original = tasks(env)
    for side in ("support", "fresh"):
        reserved = [item for task in original for item in task[side]]
        if seen[domain][side][:len(reserved)] != reserved:
            raise ValueError(f"checkpoint omits or changes original {side} IDs")
    task = select_ids(env, seen[domain], support, fresh)
    task.update(domain=domain, seed=seed if seed is not None else SEED + 1000 + memory["latent_stream"]["episodes"])
    measured, child = measure(env, task, make_learner("full", proposal), memory)
    seen = {**seen, domain: {side: [*seen[domain][side], *task[side]] for side in ("support", "fresh")}}
    result = dict(format=FORMAT, proposal=proposal, source_lf_sha256=record["source_lf_sha256"], manifests=record["manifests"],
                  parent_digest=digest(record), origin_panel=panel or record["origin_panel"],
                  task=task, measurement=measured, checkpoint=child, seen=seen)
    return {**result, "digest": digest(result)}


def save_new(path, result):
    """Publish a complete file atomically, refusing a preexisting destination."""
    payload = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
        if os.name == "nt":
            os.rename(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--panel", choices=("A", "B"), help="initial study checkpoint only")
    parser.add_argument("--domain", required=True, choices=DOMAINS)
    parser.add_argument("--support", nargs="+")
    parser.add_argument("--fresh", nargs="+")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    try:
        parent = json.loads(args.checkpoint.read_text(encoding="utf-8"))
        result = advance(parent, args.panel, args.domain, args.support, args.fresh, args.seed)
        save_new(args.out, result)
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(2, f"{exc}\n")
    print(f"Saved episode {result['checkpoint']['latent_stream']['episodes']} to {args.out}")
