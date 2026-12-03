"""Process L: the folder a proposer is handed.

    python -m rsi6.experiments.llm_bundle --record <eval json> --brief <brief.md> --out <folder> \
        [--tools <folder>] [--incumbent d1 | <proposed name> | <name>=<file>]

``--record`` may be given more than once, for a record that was measured in several jobs. The
folder, which must not exist yet or be empty:

    brief.md                  the brief, as given
    interface/problem.py      rsi6/kernel/problem.py: everything a learner sees of an instance
    incumbent/                the incumbent's source (learner.py, version.py and whatever modules of
                              rsi6.learner they import; a proposed incumbent's own module too), the
                              version fields in force (version.json) and INCUMBENT.md, which says so
    record/train.json         the incumbent's runs on the five train kinds, from the files
                              dev_llm_eval wrote, every field of every run, in their layout
    record/summary.md         the same per category: every run, and every fresh instance
    harness/audit.py          rsi6/experiments/llm_audit.py (with audit_allow.json beside it when
                              the incumbent is a proposed learner)
    harness/smoke.py          rsi6/experiments/llm_smoke.py
    rsi6/...                  the same modules under their package paths, so that a proposal that
                              imports the incumbent runs here as it will where it is measured
    proposal/                 empty: what the proposer returns
    tools/                    the tools folder, if one is given
    bundle_manifest.json      every file with its SHA-256, and every line that was changed

The folder is a Python tree of its own: ``python harness/smoke.py proposal/learner.py`` and
``python harness/audit.py proposal/learner.py`` run in it with no access to this repository.

A proposer is shown the five train kinds and no other category, so no file of the folder may
hold the name of another category as a word, in any case (the names, and what a word is, are
those of ``llm_audit``). Where a file mentions one in prose it is replaced in the copy by
"(another category)", and the file and line are listed in the manifest: in a comment of a Python
file, in a string that stands alone as a statement (a docstring), in a string given directly to
``print``, to the exception of a ``raise`` or as the message of an ``assert``, and anywhere in a
Markdown or text file. Anywhere else (an identifier, any other string, a file of another type,
the name of a file) the command stops, names the place and writes nothing: a string elsewhere
may be a key, and changing it would change what the code does.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import os
import shutil
import sys
import tokenize

import numpy as np

from rsi6.experiments import llm_audit, read_llm_gate
from rsi6.experiments.dev_llm_eval import TRAIN
from rsi6.learner import designs, plug

HERE = os.path.dirname(os.path.abspath(__file__))
REPLACEMENT = "(another category)"
PROSE = (".md", ".txt", ".rst", "")


class Leak(Exception):
    """The name of a hidden category where it cannot be replaced."""


def hidden(text: str) -> list:
    """``(start, end)`` of every name of a category a proposer is not shown, merged where they overlap."""
    out = []
    for a, b in sorted(llm_audit.named(text)):
        if text[a:b].lower() in TRAIN:
            continue
        if out and a < out[-1][1]:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


def _prose(text: str) -> list:
    """``(start, end)`` of the parts of a Python source in which a word can be replaced without changing what the
    code does: comments, strings that stand alone as statements, and strings given directly to ``print``, to the
    exception of a ``raise`` or as the message of an ``assert``."""
    lines = text.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    at = lambda row, col: starts[row - 1] + col
    of_bytes = lambda row, col: starts[row - 1] + len(lines[row - 1].encode()[:col].decode())      # the tree counts bytes
    out = [(at(*tok.start), at(*tok.end)) for tok in tokenize.generate_tokens(io.StringIO(text).readline) if tok.type == tokenize.COMMENT]
    plain = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Expr):
            plain.append(node.value)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
            plain += node.args
        elif isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
            plain += node.exc.args
        elif isinstance(node, ast.Assert) and node.msg is not None:
            plain.append(node.msg)
    for node in plain:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            out.append((of_bytes(node.lineno, node.col_offset), of_bytes(node.end_lineno, node.end_col_offset)))
    return out


def clean(text: str, kind: str, label: str) -> tuple:
    """The text without the name of any hidden category, and the lines that were changed. ``kind`` is ``python``,
    ``prose`` or ``data``; a name where it cannot be replaced raises ``Leak``."""
    spots = hidden(text)
    if not spots:
        return text, []
    line = lambda a: text.count("\n", 0, a) + 1
    try:
        free = [(0, len(text))] if kind == "prose" else _prose(text) if kind == "python" else []
    except (SyntaxError, ValueError, tokenize.TokenError):
        free = []                                                # a source that does not parse is all code
    for a, b in spots:
        if not any(s <= a and b <= e for s, e in free):
            raise Leak(f"{label}, line {line(a)}: {text[a:b]!r} names a category a proposer is not shown, and it is not in prose")
    changed = sorted({line(a) for a, _ in spots})
    for a, b in reversed(spots):
        text = text[:a] + REPLACEMENT + text[b:]
    return text, changed


def kind_of(path: str) -> str:
    extension = os.path.splitext(path)[1].lower()
    return "python" if extension == ".py" else "prose" if extension in PROSE else "data"


class Folder:
    """The folder being written: every file goes through ``clean``."""

    def __init__(self, root: str):
        self.root, self.files, self.replaced = root, {}, []

    def text(self, relative: str, text: str) -> None:
        if hidden(relative):
            raise Leak(f"{relative}: the name of the file names a category a proposer is not shown")
        text, lines = clean(text, kind_of(relative), relative)
        self.replaced += [{"file": relative, "line": n} for n in lines]
        self.raw(relative, text.encode())

    def raw(self, relative: str, data: bytes) -> None:
        path = os.path.join(self.root, *relative.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)
        self.files[relative] = hashlib.sha256(data).hexdigest()

    def copy(self, relative: str, source: str) -> None:
        with open(source, "rb") as handle:
            data = handle.read()
        try:
            self.text(relative, data.decode("utf-8"))
        except UnicodeDecodeError:                               # not text: copied as it is, if no name can be read in it
            if hidden(relative) or hidden(data.decode("latin-1")):
                raise Leak(f"{relative}: a file that is not text holds the name of a category a proposer is not shown")
            self.raw(relative, data)


def record_of(evaluations: list, incumbent: str) -> dict:
    """The incumbent's runs on the train kinds, in the layout of the files they come from. The files must agree on
    the budget and on what the incumbent is, and hold no run twice."""
    found = read_llm_gate.runs_of(evaluations, incumbent, TRAIN)
    runs = [found[key] for c in TRAIN for key in sorted(found) if key[0] == c]
    missing = [c for c in TRAIN if not any(r["category"] == c for r in runs)]
    if missing:
        raise SystemExit(f"llm_bundle: the record holds no run of {incumbent!r} on " + ", ".join(missing))
    said = [e["learners"][incumbent] for e in evaluations if incumbent in e["learners"]]
    if not said:
        raise SystemExit(f"llm_bundle: the record does not say which version {incumbent!r} is")
    return {"budget": evaluations[0]["budget"], "categories": list(TRAIN), "seeds": sorted({r["seed"] for r in runs}),
            "learners": {incumbent: said[0]}, "runs": runs}


def _rows(head, rows) -> list:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]


def summary(record: dict) -> str:
    (name, info), = record["learners"].items()
    out = [f"# The record of the incumbent ({name}) on the train kinds", "",
           f"Version {info['version_digest'][:12]}, budget `{json.dumps(record['budget'])}`. Scores are in [0, 1]; the gain is acquired minus "
           "untrained. Units are counted calls on a view: those used while acquiring against the limit of the run, and those used "
           "on all fresh instances together, untrained and with the capability, against the sum of their limits (a meter counts the "
           "call that crosses its limit before it refuses it, so a sum can stand a little above). CPU is in seconds.",
           "`train.json` holds every number below and the scores of every instance in every run."]
    for category in record["categories"]:
        runs = [r for r in record["runs"] if r["category"] == category]
        done = [r for r in runs if r["error"] is None]
        mean = lambda field: float(np.mean([r[field] for r in runs]))
        errors = f" Runs that ended in an error (they count as 0): {len(runs) - len(done)}." if len(done) < len(runs) else ""
        out += ["", f"## {category}", "", f"Mean over {len(runs)} runs: untrained {mean('untrained'):.4f}, acquired {mean('acquired'):.4f}, "
                f"gain {mean('gain'):+.4f}.{errors}", ""]
        rows = []
        for r in runs:
            u, pairs = r["units"] or {}, (("train_used", "train_limit"), ("test_untrained", "test_limit"), ("test_acquired", "test_limit"))
            units = [f"{u[a]:.0f} of {u[b]:.0f}" if u else "" for a, b in pairs]
            rows.append([r["seed"], f"{r['untrained']:.4f}", f"{r['acquired']:.4f}", f"{r['gain']:+.4f}"] + units
                        + [f"{r['cpu']['acquire']:.2f}", f"{r['cpu']['apply']:.2f}", r["error"] or ""])
        out += _rows(["seed", "untrained", "acquired", "gain", "units acquiring", "units untrained", "units acquired", "cpu acquire",
                      "cpu apply", "error"], rows)
        same = [r for r in done if r["fresh_ids"] == done[0]["fresh_ids"]]
        if same:
            u, a = np.array([r["fresh_untrained"] for r in same]), np.array([r["fresh_acquired"] for r in same])
            out += ["", f"Each fresh instance, over the runs that ended ({len(same)}):", ""]
            out += _rows(["instance", "untrained (mean)", "acquired (mean)", "gain (mean)", "acquired (lowest)", "acquired (highest)"],
                         [[i, f"{u[:, k].mean():.4f}", f"{a[:, k].mean():.4f}", f"{(a[:, k] - u[:, k]).mean():+.4f}", f"{a[:, k].min():.4f}",
                           f"{a[:, k].max():.4f}"] for k, i in enumerate(same[0]["fresh_ids"])])
    return "\n".join(out) + "\n"


def about(key: str, version: dict, modules: list) -> str:
    """INCUMBENT.md: which file is the learner in use, and the version fields in force."""
    fields = {k: version[k] for k in plug.SCHEMA}
    default = plug.incumbent("d0")
    differs = [f"`{k}` = {json.dumps(v)} (default {json.dumps(default[k])})" for k, v in fields.items() if v != default[k]]
    own = plug.PACKAGE + "." + key
    first = (f"`{key}.py` holds the learner now in use, its class `Learner`. `learner.py` and `version.py` are the modules it builds on."
             if own in modules else "`learner.py` holds the learner now in use, the class `Learner`.")
    out = ["# The incumbent", "", first + " `version.py` describes the record a learner is built with: a flat mapping from field "
           "names to values.", "",
           "The incumbent is built as `Learner(version)` with the fields below, and so is a proposal: its `Learner` is called with "
           "exactly this record (`version.json` holds it as JSON). The fields that differ from the defaults of `version.py`: "
           + ("; ".join(differs) if differs else "none") + ".", ""]
    out += _rows(["field", "value", "default"], [[f"`{k}`", json.dumps(v), json.dumps(default[k])] for k, v in fields.items()])
    out += ["", "The same files stand under their package names in this folder, and a proposal may import them, here and where it is "
            "measured: " + ", ".join(f"`{m}`" for m in modules) + f" (`{plug.INTERFACE}` is `interface/problem.py`). The audit accepts "
            "these imports beside NumPy and `math`, so a proposal can be a subclass of the incumbent."]
    return "\n".join(out) + "\n"


def build(record, brief: str, out: str, tools: str | None = None, incumbent: str = "d1") -> dict:
    """Write the folder and return its manifest. ``record`` is a file of ``dev_llm_eval`` or a list of them. Nothing
    is left behind if a hidden name cannot be replaced."""
    key, _, path = incumbent.partition("=")
    if os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)):
        raise SystemExit(f"llm_bundle: {out} exists and is not empty")
    if tools and not os.path.isdir(tools):
        raise SystemExit(f"llm_bundle: {tools} is not a folder")
    manifests = os.path.join(os.path.dirname(HERE), "environments", "manifests")
    if any(llm_audit.mark(f[:-5]) not in llm_audit.NAMES for f in os.listdir(manifests) if f.endswith(".json")):
        raise SystemExit("llm_bundle: llm_audit does not know every category that has a manifest")
    version = plug.incumbent(key) if key in plug.INCUMBENTS and not path else plug.version(key, path or None)
    plug.install()
    modules = plug.modules(key)
    kept = record_of(read_llm_gate.load([record] if isinstance(record, str) else record), key)
    part = out.rstrip("/\\") + ".partial"
    shutil.rmtree(part, ignore_errors=True)
    folder = Folder(part)
    try:
        folder.copy("brief.md", brief)
        folder.copy("interface/problem.py", plug.module_file(plug.INTERFACE))
        packages = set()
        for module in modules:
            folder.copy("/".join(module.split(".")) + ".py", plug.module_file(module))
            if module != plug.INTERFACE:
                folder.copy("incumbent/" + module.split(".")[-1] + ".py", plug.module_file(module))
            packages |= {module.rsplit(".", k)[0] for k in range(1, module.count(".") + 1)}
        for package in sorted(packages):
            folder.copy("/".join(package.split(".")) + "/__init__.py", os.path.join(plug.ROOT, *package.split("."), "__init__.py"))
        folder.text("incumbent/version.json", json.dumps({k: version[k] for k in plug.SCHEMA}, indent=1) + "\n")
        folder.text("incumbent/INCUMBENT.md", about(key, version, modules))
        folder.text("record/train.json", json.dumps(kept, indent=1) + "\n")
        folder.text("record/summary.md", summary(kept))
        folder.copy("harness/audit.py", os.path.join(HERE, "llm_audit.py"))
        folder.copy("harness/smoke.py", os.path.join(HERE, "llm_smoke.py"))
        if key not in plug.INCUMBENTS:
            folder.text("harness/audit_allow.json", json.dumps([f"{plug.PACKAGE}.{key}"]) + "\n")
        if tools:
            for where, folders, names in os.walk(tools):
                folders[:] = sorted(d for d in folders if d != "__pycache__")
                for name in sorted(names) + folders:
                    source = os.path.join(where, name)
                    if os.path.islink(source):
                        raise Leak(f"{source}: a link, which is not copied")
                    if name not in folders:
                        folder.copy("tools/" + os.path.relpath(source, tools).replace(os.sep, "/"), source)
        os.makedirs(os.path.join(part, "proposal"), exist_ok=True)
        manifest = {"what": "the folder handed to a proposer of process L (rsi6/experiments/llm_bundle.py)", "incumbent": key,
                    "version_digest": designs.digest(version), "replacement": REPLACEMENT,
                    "replaced": sorted(folder.replaced, key=lambda r: (r["file"], r["line"])), "files": dict(sorted(folder.files.items()))}
        folder.text("bundle_manifest.json", json.dumps(manifest, indent=1) + "\n")
        left = leaks(part)
        if left:
            raise Leak("; ".join(left))
    except Leak as error:
        shutil.rmtree(part, ignore_errors=True)
        raise SystemExit(f"llm_bundle: {error}. Nothing was written.")
    except BaseException:
        shutil.rmtree(part, ignore_errors=True)
        raise
    if os.path.isdir(out):
        os.rmdir(out)
    os.replace(part, out)
    return manifest


def leaks(root: str) -> list:
    """Every place in a folder where the name of a hidden category can be read: ``file, line N`` or the file's path."""
    out = []
    for where, _, names in os.walk(root):
        for name in sorted(names):
            path = os.path.join(where, name)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            with open(path, "rb") as handle:
                text = handle.read().decode("latin-1")
            out += [relative] if hidden(relative) else []
            out += [f"{relative}, line {text.count(chr(10), 0, a) + 1}" for a, _ in hidden(text)]
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--record", action="append", required=True, metavar="FILE",
                        help="a file written by dev_llm_eval that holds runs of the incumbent on the train kinds (repeatable)")
    parser.add_argument("--brief", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--tools", default=None)
    parser.add_argument("--incumbent", default="d1", help="d0, d1, the name of a proposed learner, or name=file")
    args = parser.parse_args(argv)
    try:
        manifest = build(args.record, args.brief, args.out, args.tools, args.incumbent)
    except ValueError as error:
        raise SystemExit(f"llm_bundle: {error}")
    print(f"{args.out}: {len(manifest['files']) + 1} files, {len(manifest['replaced'])} lines changed")
    for place in manifest["replaced"]:
        print(f"  {place['file']}, line {place['line']}: a name replaced by {REPLACEMENT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
