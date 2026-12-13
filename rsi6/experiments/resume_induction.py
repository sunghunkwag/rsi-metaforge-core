"""Resume the G12 builder on local, user-supplied supervised tasks."""
import argparse
import json
from pathlib import Path

from rsi6.experiments import audit_induction, continue_induction as late, dev_recursive_induction as early
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.learner import induction_session as session


def restore():
    first = early.read_fit(early.FOLDER / "fit.json")
    second = late.read_fit(early.FOLDER / "continuation.json")
    audit_induction.chain(first, second)
    examples, info, split = early.source()
    if info != first["source"] or split != first["split"]:
        raise ValueError("changed guard source")
    guards = {"proof-retention": dict(support=early.stack(examples, split["support"]),
                                      query=early.stack(examples, split["guard"]))}
    return session.start(guards, learner=second["states"]["full"][-1]), guards


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--tasks", type=Path, help="JSON with train and validation task dictionaries")
    parser.add_argument("--out", required=True, type=Path)
    options = parser.parse_args()
    if options.out.exists():
        parser.error("choose an unused path")
    initial, guards = restore()
    record = initial
    if options.resume:
        record = json.loads(options.resume.read_bytes())
        session.verify(record)
        if record["guards"] != initial["guards"]:
            parser.error("wrong retention block")
    if options.tasks:
        batch = json.loads(options.tasks.read_bytes())
        record = session.advance(record, batch["train"], batch["validation"], guards)
    save_new(options.out, record)
    print(json.dumps(dict(generation=record["learner"]["generation"], digest=record["digest"],
                          accepted=(record["decision"] or {}).get("accepted"))))


if __name__ == "__main__":
    main()
