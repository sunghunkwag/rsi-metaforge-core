"""Proposed learners in the kernel's dispatch, at run time (process L).

A proposed learner is one module, ``rsi6/learner/proposed/<name>.py``, that defines a class
``Learner`` with the incumbent's constructor and its two entry points, ``acquire`` and ``apply``.
It may import NumPy, ``math`` and the incumbent's own modules (``modules`` lists them), so that
a proposal can be a subclass of the incumbent.

Its version record is the record of the adopted learner (process d, generation 1) with two more
fields: ``design``, the name of the module, and ``source_sha256``, the hash of its file. A file
that changes is therefore another version, with another digest and another run key, and a
record whose file has changed since it was made is refused when the learner is built. The
learner is constructed with the incumbent's fields only: that is the record a subclass of the
incumbent expects.

``rsi6/learner/designs.py`` is pinned by hash, so it does not name these modules. A driver calls
``install()`` before it measures anything; the dispatch of that process (and of the processes it
forks) then knows every version whose ``design`` names a proposed module. Records of the other
designs go through ``designs.py`` unchanged: the same digests, the same learner classes.

A module that is not in ``rsi6/learner/proposed`` can be measured as well:
``version(name, path=...)`` notes the file under that name for this process and the processes
it forks (tests; a proposal still in the folder its proposer returned).
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import sys
import types

from rsi6.learner import designs
from rsi6.learner import version as base

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))                    # the folder that holds the package
PROPOSED = os.path.join(HERE, "proposed")
PACKAGE = "rsi6.learner.proposed"
INCUMBENTS = {"d0": {}, "d1": {"model.batch": 2}}                # process d: generation 0, and generation 1 as adopted
INTERFACE = "rsi6.kernel.problem"
SCHEMA = base.SCHEMA
NAME = re.compile(r"[a-z][a-z0-9_]+")                            # two characters or more: no design of the package has such a name
_FILES = {}                                                      # name -> file, for modules given by path
_CLASSES = {}                                                    # name -> (hash of the file, its class Learner)


def incumbent(key: str) -> dict:
    """The version record of process d's generation 0 (``d0``) or of its adopted generation 1 (``d1``)."""
    return base.validate(dict(base.default(), **INCUMBENTS[key]))


def file_of(name: str) -> str:
    return _FILES.get(name) or os.path.join(PROPOSED, name + ".py")


def sha256(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def version(name: str, path: str | None = None) -> dict:
    """The version record of the proposed learner ``name``: the fields of ``d1``, the name, and the hash of the
    module's file as it is now."""
    if not NAME.fullmatch(name) or name in INCUMBENTS:
        raise ValueError(f"{name!r} cannot name a proposed learner (lower-case letters, digits and '_'; not d0 or d1)")
    if path is not None:
        _FILES[name] = os.path.abspath(path)
    if not os.path.isfile(file_of(name)):
        raise ValueError(f"no proposed learner {name!r}: {file_of(name)} does not exist")
    return dict(incumbent("d1"), design=name, source_sha256=sha256(file_of(name)))


def is_proposed(version: dict) -> bool:
    name = version.get("design")
    return isinstance(name, str) and bool(NAME.fullmatch(name)) and name not in INCUMBENTS and os.path.isfile(file_of(name))


def validate(version: dict) -> dict:
    if not is_proposed(version) or set(version) != set(SCHEMA) | {"design", "source_sha256"}:
        raise ValueError("not a version of a proposed learner")
    if not re.fullmatch(r"[0-9a-f]{64}", str(version["source_sha256"])):
        raise ValueError("source_sha256 is the SHA-256 of the module's file")
    return dict(base.validate({k: version[k] for k in SCHEMA}), design=version["design"], source_sha256=version["source_sha256"])


def digest(version: dict) -> str:
    return hashlib.sha256(json.dumps(validate(version), separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def differences(a: dict, b: dict) -> dict:
    """Fields in which two versions differ; the module and its file count as the whole learner."""
    out = {k: {"from": a.get(k), "to": b.get(k), "function": "all"} for k in ("design", "source_sha256") if a.get(k) != b.get(k)}
    out.update(base.differences({k: a[k] for k in SCHEMA}, {k: b[k] for k in SCHEMA}))
    return out


def make(version: dict):
    """The learner of a proposed version: the class ``Learner`` of exactly the file the record names, built with
    the incumbent's fields."""
    version = validate(version)
    name, sha, path = version["design"], version["source_sha256"], file_of(version["design"])
    with open(path, "rb") as handle:
        source = handle.read()
    if hashlib.sha256(source).hexdigest() != sha:
        raise ValueError(f"{path} is not the file this version names: its hash differs")
    if _CLASSES.get(name, ("", None))[0] != sha:                 # run what was hashed, once
        module = types.ModuleType(f"{PACKAGE}.{name}")
        module.__file__ = path
        sys.modules[module.__name__] = module                    # a later proposal may be a subclass of this one
        try:
            exec(compile(source, path, "exec", dont_inherit=True), module.__dict__)
            _CLASSES[name] = (sha, module.Learner)
        except BaseException:
            sys.modules.pop(module.__name__, None)
            raise
    return _CLASSES[name][1]({k: version[k] for k in SCHEMA})


def install() -> None:
    if getattr(designs, "_proposed_installed", False):
        return
    make_other, module_other = designs.make, designs._module
    here = sys.modules[__name__]
    designs.make = lambda version: make(version) if is_proposed(version) else make_other(version)
    designs._module = lambda version: here if is_proposed(version) else module_other(version)
    designs._proposed_installed = True


# ---- the modules a proposal may build on ----------------------------------------------------------
def module_file(module: str) -> str:
    if module.startswith(PACKAGE + "."):
        return file_of(module[len(PACKAGE) + 1:])
    return os.path.join(ROOT, *module.split(".")) + ".py"


def _imports(path: str) -> list:
    """The modules of this package that a file imports, by name."""
    out = []
    with open(path) as handle:
        tree = ast.parse(handle.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                inner = f"{node.module}.{alias.name}"
                out.append(inner if os.path.isfile(module_file(inner)) else node.module)
    return [m for m in out if m.split(".")[0] == "rsi6"]


def modules(key: str = "d1") -> list:
    """What a proposal may import beside NumPy and ``math``: the interface, the incumbent's module and every
    module of ``rsi6.learner`` it imports. ``key`` is ``d0``, ``d1`` or the name of a proposed learner, whose own
    module then comes first after the interface."""
    todo = (["rsi6.learner.learner"] if key in INCUMBENTS else [f"{PACKAGE}.{key}", "rsi6.learner.learner"]) + ["rsi6.learner.version"]
    found = [INTERFACE]
    while todo:
        module = todo.pop(0)
        if module in found:
            continue
        if not module.startswith("rsi6.learner.") or not os.path.isfile(module_file(module)):
            raise ValueError(f"{module} is not a module of rsi6.learner: the incumbent cannot be handed on with it")
        found.append(module)
        todo += _imports(module_file(module))
    return found
