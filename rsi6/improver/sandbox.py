"""Track R: the sandbox every version of B and I runs in (fixed machinery).

Instruction 35: no version of B or I may read a panel's files, use the network, or write outside its run directory;
the runner enforces this and an audit checks it.

* **Static audit** (``audit_source``), before a version runs: its imports are the standard library's pure modules and
  NumPy only, and it names none of the means to reach outside its module (files, processes, sockets, the
  interpreter's internals, the harness's modules).
* **Runtime hooks** (``enter``), installed in the process after the harness has read everything it needs and before
  any version's code is executed; they cannot be removed. They refuse: opening a file for writing outside the run
  directory; opening for reading the registry (with the sealed panels), the ledger, the records (with the development
  panels), the data (with ``set.mm``) or the plans; every socket, subprocess,
  ``exec*``/``spawn``/``fork``/``system`` call; loading a native library.
* **Integrity** (``Integrity``): the code objects of the functions that count units and decide proofs are fingerprinted
  before a version is loaded and checked after every call into it; a version that changed one is refused.
"""
from __future__ import annotations

import ast
import hashlib
import os
import sys

ALLOWED_IMPORTS = {"math", "hashlib", "numpy", "itertools", "functools", "collections", "heapq", "bisect", "random",
                   "statistics", "json", "copy", "re", "operator", "dataclasses", "typing", "fractions", "__future__"}
FORBIDDEN_NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "vars", "locals", "getattr", "setattr",
                   "delattr", "breakpoint", "input", "memoryview", "__builtins__", "__subclasses__", "__globals__",
                   "__code__", "__closure__", "__dict__", "__class__", "__bases__", "__mro__", "sys", "os", "io",
                   "subprocess", "socket", "ctypes", "importlib", "gc", "inspect", "builtins", "pathlib", "shutil"}
DENY_EVENTS = ("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork",
               "os.forkpty", "ctypes.", "winreg.", "urllib.", "http.", "ftplib.", "smtplib.", "telnetlib.")
PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the panels and their files, the records, set.mm and the plans: the harness reads what it needs before the hooks
PROTECTED_READ = tuple(os.path.join(PACKAGE, d) for d in ("registry", "ledger", "results", "data", "runs"))


class Refused(PermissionError):
    """An action the sandbox refuses (a ``PermissionError``, so that the import system's optional writes, such as
    bytecode caches, fail quietly)."""


def audit_source(source: str) -> list:
    """Reasons a version's source may not run (empty: it may)."""
    out = []
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return [f"syntax: {e}"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] not in ALLOWED_IMPORTS:
                    out.append(f"line {node.lineno}: import {a.name}")
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS or node.level:
                out.append(f"line {node.lineno}: from {node.module} import")
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            out.append(f"line {node.lineno}: name {node.id}")
        elif isinstance(node, ast.Attribute) and (node.attr in FORBIDDEN_NAMES or node.attr.startswith("__")):
            out.append(f"line {node.lineno}: attribute {node.attr}")
    return out


_STATE = {"run_dir": None, "installed": False}


def _hook(event, args):
    if not _STATE["installed"]:
        return
    if event.startswith(DENY_EVENTS):
        raise Refused(f"sandbox: {event} refused")
    if event == "open":
        path, mode = args[0], args[1] if len(args) > 1 else "r"
        if isinstance(path, int):
            return
        p = os.path.realpath(os.fsdecode(path))
        writing = isinstance(mode, str) and any(c in mode for c in "wax+")
        if isinstance(mode, int):
            writing = bool(mode & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC))
        if writing and not p.startswith(_STATE["run_dir"] + os.sep):
            raise Refused(f"sandbox: writing {p} refused (outside the run directory)")
        if any(p.startswith(d + os.sep) or p == d for d in PROTECTED_READ):
            raise Refused(f"sandbox: reading {p} refused (panels, records, data)")
    elif event in ("os.remove", "os.rename", "os.rmdir", "os.mkdir", "shutil.rmtree", "os.truncate", "os.chmod"):
        p = os.path.realpath(os.fsdecode(args[0]))
        if not p.startswith(_STATE["run_dir"] + os.sep) and p != _STATE["run_dir"]:
            raise Refused(f"sandbox: {event} on {p} refused")


def enter(run_dir: str) -> None:
    """Install the hooks for the rest of the process; ``run_dir`` is the only place writes may go."""
    run_dir = os.path.realpath(run_dir)
    os.makedirs(run_dir, exist_ok=True)
    if _STATE["installed"]:
        if _STATE["run_dir"] != run_dir:
            raise Refused("the sandbox is already installed for another run directory")
        return
    _STATE["run_dir"] = run_dir
    sys.dont_write_bytecode = True
    sys.addaudithook(_hook)
    _STATE["installed"] = True


def _fingerprint(fn) -> str:
    code = getattr(fn, "__code__", None)
    if code is None:
        return "builtin"
    parts = [code.co_code, repr(code.co_consts).encode(), repr(code.co_names).encode()]
    return hashlib.sha256(b"|".join(parts)).hexdigest()


class Integrity:
    """Fingerprints of the functions a version must not change; ``check`` raises if one changed."""

    def __init__(self, targets):
        self.targets = list(targets)          # (owner, attribute name)
        self.prints = [(o, a, getattr(o, a), _fingerprint(getattr(o, a))) for o, a in self.targets]

    def check(self) -> None:
        for owner, name, fn, fp in self.prints:
            now = getattr(owner, name)
            if now is not fn or _fingerprint(now) != fp:
                raise Refused(f"integrity: {getattr(owner, '__name__', owner)}.{name} was changed by a version")
