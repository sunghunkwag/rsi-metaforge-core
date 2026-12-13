"""Track R: the modifiable surface (fixed machinery that stores, hashes and loads versions of B and I).

A version is the complete source of one module: a builder (``versions/B/<hash>.py``) or an improver
(``versions/I/<hash>.py``). Its identity is the SHA-256 of its bytes; the file name carries the first 16 hex digits,
and ``load`` refuses a file whose content does not hash to its name. The improver's internal edits change only the
``GENOME`` block of a builder (``set_genome``); a language-model edit may change any line, and is audited
(``rsi6/improver/sandbox.py``) before it runs.
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
import types

HERE = os.path.dirname(os.path.abspath(__file__))
VERSIONS = os.path.join(HERE, "versions")
KINDS = ("B", "I")
BEGIN, END = "# ==== GENOME (", "# ==== END GENOME ===="


def digest(source: str) -> str:
    return hashlib.sha256(source.encode()).hexdigest()


def path_of(kind: str, h: str, root: str = VERSIONS) -> str:
    if kind not in KINDS:
        raise ValueError(kind)
    return os.path.join(root, kind, f"{h[:16]}.py")


def store(kind: str, source: str, root: str = VERSIONS) -> str:
    """Write a version (once; a version is never rewritten) and return its full hash."""
    h = digest(source)
    p = path_of(kind, h, root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p):
        with open(p) as f:
            same = f.read() == source
        if not same:
            raise RuntimeError(f"{p}: a different source under the same name")
    else:
        with open(p, "w") as f:
            f.write(source)
    return h


def read(kind: str, h: str, root: str = VERSIONS) -> str:
    with open(path_of(kind, h, root)) as f:
        src = f.read()
    if not digest(src).startswith(h[:16]) or (len(h) == 64 and digest(src) != h):
        raise RuntimeError(f"{kind}/{h[:16]}: the content does not hash to its name")
    return src


def load_source(source: str, name: str = "version") -> types.ModuleType:
    """Execute a version's source in a fresh module (callers in a sandbox install its hooks first)."""
    mod = types.ModuleType(name)
    mod.__dict__["__builtins__"] = __builtins__
    exec(compile(source, f"<{name}>", "exec"), mod.__dict__)
    return mod


def load(kind: str, h: str, root: str = VERSIONS) -> types.ModuleType:
    return load_source(read(kind, h, root), f"{kind}_{h[:16]}")


def genome(source: str) -> dict:
    """The ``GENOME`` literal of a version's source."""
    a, b = source.index(BEGIN), source.index(END)
    block = source[a:b]
    expr = block[block.index("GENOME = ") + len("GENOME = "):]
    return ast.literal_eval(expr.strip())


def set_genome(source: str, g: dict) -> str:
    """The same source with its ``GENOME`` block replaced by ``g`` (canonical layout, one component per line)."""
    a, b = source.index(BEGIN), source.index(END)
    head = source[a:source.index("\n", a) + 1]
    lines = ["GENOME = {"] + [f"    {json.dumps(k)}: {_py(v)}," for k, v in g.items()] + ["}"]
    return source[:a] + head + "\n".join(lines) + "\n" + source[b:]


def _py(v) -> str:
    """A Python literal of ``v`` (JSON, with Python's names for true, false and null)."""
    return json.dumps(v).replace("true", "True").replace("false", "False").replace("null", "None")


def diff(old: str, new: str) -> str:
    return "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), "parent", "child", n=1))
