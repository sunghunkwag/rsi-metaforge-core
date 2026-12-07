"""Fit a premise-score controller on checked proofs and run paired switch-offs."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from time import process_time

import torch

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_filter import PACKAGE
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from studies.memory_plasticity.memory_plastic_prover import ProofMemoryController, prove_with_controller
from rsi6.learner.shape_filter import ShapeFilteredProver


BUDGET = 1000
SEED = 17
EPOCHS = 3
ARMS = {"baseline": None, "neither": (False, False), "memory": (True, False),
        "plastic": (False, True), "both": (True, True)}


def experiment():
    world = World()
    source = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text(encoding="utf-8"))
    if source["set.mm sha256"] != world.sha:
        raise ValueError("corpus differs from M3 training")
    base = XModel.from_state(source["generations"]["M3"]["model_state"])
    base_hash = hashlib.sha256(json.dumps(base.state(), sort_keys=True).encode()).hexdigest()
    panel = world.theorems[1][:64]
    if len(set(panel)) != 64:
        raise ValueError("expected 64 distinct auxiliary-scheme targets")
    return world, base, base_hash, panel


def train(world, base, base_hash, labels):
    rows, examples = [], []
    for label in labels:
        meter = Meter(BUDGET)
        search = ShapeFilteredProver(world.db, world.library(label), base, record=True)
        proof = search.prove(label, meter)
        events = []
        if proof is not None:
            if not world.db.verify(label, proof):
                raise ValueError(f"invalid training proof for {label}")
            events = search.events
            if events:
                examples.append((label, events))
        rows.append(dict(label=label, proof=proof, units=meter.used, events=len(events)))
    if not examples:
        raise ValueError("no verified premise choices to fit")

    controller = ProofMemoryController().train()
    optimizer = torch.optim.Adam(controller.parameters(), lr=0.002)
    losses = []
    for epoch in range(EPOCHS):
        total = 0.0
        for label, events in examples:
            optimizer.zero_grad()
            context = controller.encode(world.db, label, memory=True, plastic=True)
            terms = []
            for codes, chosen in events:
                n = len(codes["fit2"])
                residual = controller.residual(context, codes, n)
                fixed = torch.as_tensor(base.scores(codes, n), dtype=residual.dtype)
                logits = fixed + residual
                terms.append(-torch.log_softmax(logits, dim=0)[chosen])
            loss = torch.stack(terms).mean()
            if not torch.isfinite(loss):
                raise ValueError(f"non-finite training loss at {label}")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(controller.parameters(), 1.0, error_if_nonfinite=True)
            optimizer.step()
            total += loss.item()
        losses.append(total / len(examples))
        print(f"epoch {epoch + 1}: mean training loss {losses[-1]:.5f}", flush=True)
    return dict(format_version=1, corpus=world.sha, base_sha256=base_hash, seed=SEED,
                budget=BUDGET, epochs=EPOCHS, learning_rate=0.002, gradient_clip=1.0,
                train=rows, epoch_loss=losses, state_dict=controller.state_dict())


def evaluate(world, base, base_hash, panel, path):
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    if (checkpoint["format_version"] != 1 or checkpoint["corpus"] != world.sha
            or checkpoint["base_sha256"] != base_hash or checkpoint["budget"] != BUDGET
            or [r["label"] for r in checkpoint["train"]] != panel[:32]):
        raise ValueError("checkpoint does not match the frozen model, corpus or training panel")
    controller = ProofMemoryController()
    controller.load_state_dict(checkpoint["state_dict"])
    controller.eval()
    rows = []
    keys = list(ARMS)
    with torch.inference_mode():
        for i, label in enumerate(panel[32:]):
            results = {}
            offset = i % len(keys)
            for name in keys[offset:] + keys[:offset]:
                start = process_time()
                library = world.library(label)
                meter = Meter(BUDGET)
                flags = ARMS[name]
                if flags is None:
                    proof = ShapeFilteredProver(world.db, library, base, record=False).prove(label, meter)
                    if proof is not None and not world.db.verify(label, proof):
                        raise ValueError(f"invalid baseline proof for {label}")
                else:
                    proof = prove_with_controller(world.db, library, label, base, controller, meter,
                                                  memory=flags[0], plastic=flags[1])
                results[name] = dict(proof=proof, units=meter.used, cpu_seconds=process_time() - start)
            rows.append(dict(label=label, arms=results))
    return dict(corpus=world.sha, base_sha256=base_hash,
                checkpoint_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                seed=checkpoint["seed"], budget=BUDGET, arms=keys, train_labels=panel[:32], rows=rows,
                epoch_loss=checkpoint["epoch_loss"], training_events=sum(r["events"] for r in checkpoint["train"]),
                training_proofs=sum(r["proof"] is not None for r in checkpoint["train"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("train").add_argument("--out", type=Path, required=True)
    test = commands.add_parser("evaluate")
    test.add_argument("--checkpoint", type=Path, required=True)
    test.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    sys.setrecursionlimit(20000)
    torch.set_num_threads(1)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    world, base, base_hash, panel = experiment()
    if args.command == "train":
        checkpoint = train(world, base, base_hash, panel[:32])
        with args.out.open("xb") as out:
            torch.save(checkpoint, out)
    else:
        record = evaluate(world, base, base_hash, panel, args.checkpoint)
        with args.out.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(record, out, separators=(",", ":"))
            out.write("\n")
