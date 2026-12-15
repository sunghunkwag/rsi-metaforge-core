"""Track R: the sandbox every version of B and I runs in (fixed machinery).

Instruction 35: no version of B or I may read a panel's files, use the network, or write outside its run directory;
the runner enforces this and an audit checks it.

* **Static audit** (``audit_source``), before a version runs: its imports are the standard library's pure modules and
  NumPy only, and it names none of the means to reach outside its module (files, processes, sockets, the
  interpreter's internals, the harness's modules), whether by attribute, by name or by ``from ... import``:
  NumPy's file functions and the getters that reach attributes by a string are among them.
* **Runtime hooks** (``enter``), installed in the process after the harness has read everything it needs and before
  any version's code is executed; they cannot be removed. They refuse: opening a file for writing outside the run
  directory (by ``open`` or by ``os.open``'s flags); opening for reading the registry (with the sealed panels), the
  ledger, the records (with the development panels), the data (with ``set.mm``), the plans, the repository's git
  store (every committed record and registry file, compressed) or anything in the run directory (which holds the
  outputs of the builders screened before this one in the same job); every socket, subprocess,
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
                   "subprocess", "socket", "ctypes", "importlib", "gc", "inspect", "builtins", "pathlib", "shutil",
                   # NumPy's file functions, and the means to reach an attribute or evaluate code by a string
                   "fromfile", "tofile", "load", "save", "savez", "savez_compressed", "loadtxt", "savetxt",
                   "genfromtxt", "fromregex", "memmap", "open_memmap", "DataSource", "npyio", "ctypeslib", "dump",
                   "attrgetter", "methodcaller", "get_type_hints", "ForwardRef"}
DENY_EVENTS = ("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork",
               "os.forkpty", "ctypes.", "winreg.", "urllib.", "http.", "ftplib.", "smtplib.", "telnetlib.")
PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PACKAGE)


def _git_store(root: str) -> tuple:
    """The repository's git directory (for a worktree, also the directory its ``.git`` file names and the common
    directory): its objects hold every committed record and registry file, compressed."""
    dot = os.path.join(root, ".git")
    out = [dot]
    if os.path.isfile(dot):
        with open(dot) as f:
            line = f.read().strip()
        if line.startswith("gitdir:"):
            g = os.path.join(root, line[len("gitdir:"):].strip())
            out.append(g)
            common = os.path.join(g, "commondir")
            if os.path.isfile(common):
                with open(common) as f:
                    out.append(os.path.join(g, f.read().strip()))
    return tuple(os.path.realpath(p) for p in out)


# the panels and their files, the records, set.mm, the plans and the git store: the harness reads what it needs
# before the hooks
PROTECTED_READ = tuple(os.path.join(PACKAGE, d) for d in ("registry", "ledger", "results", "data", "runs")) + \
    _git_store(ROOT)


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
            for a in node.names:
                if a.name == "*" or a.name in FORBIDDEN_NAMES or a.name.startswith("__"):
                    out.append(f"line {node.lineno}: from {node.module} import {a.name}")
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            out.append(f"line {node.lineno}: name {node.id}")
        elif isinstance(node, ast.Attribute) and (node.attr in FORBIDDEN_NAMES or node.attr.startswith("__")):
            out.append(f"line {node.lineno}: attribute {node.attr}")
    return out


_STATE = {"run_dir": None, "read_root": None, "installed": False}


def _hook(event, args):
    if not _STATE["installed"]:
        return
    if event.startswith(DENY_EVENTS):
        raise Refused(f"sandbox: {event} refused")
    if event == "open":
        path, mode = args[0], args[1] if len(args) > 1 else "r"
        flags = args[2] if len(args) > 2 and isinstance(args[2], int) else 0
        if isinstance(path, int):
            return
        p = os.path.realpath(os.fsdecode(path))
        if isinstance(mode, str):
            writing = any(c in mode for c in "wax+")
            reading = "r" in mode or "+" in mode
        else:                                       # os.open: no mode string, so its flags decide
            # Windows exposes the individual access flags but may omit O_ACCMODE.
            access = flags & getattr(os, "O_ACCMODE", os.O_WRONLY | os.O_RDWR)
            writing = access in (os.O_WRONLY, os.O_RDWR) or bool(flags & (os.O_CREAT | os.O_APPEND | os.O_TRUNC))
            reading = access in (os.O_RDONLY, os.O_RDWR)
        inside = p.startswith(_STATE["run_dir"] + os.sep)
        if writing and not inside:
            raise Refused(f"sandbox: writing {p} refused (outside the run directory)")
        if reading and (p == _STATE["read_root"] or p.startswith(_STATE["read_root"] + os.sep)):
            raise Refused(f"sandbox: reading {p} refused (the run directory holds other builders' outputs)")
        if any(p.startswith(d + os.sep) or p == d for d in PROTECTED_READ):
            raise Refused(f"sandbox: reading {p} refused (panels, records, data, git store)")
    elif event in ("os.remove", "os.rename", "os.rmdir", "os.mkdir", "shutil.rmtree", "os.truncate", "os.chmod"):
        for path in args[:2 if event == "os.rename" else 1]:
            p = os.path.realpath(os.fsdecode(path))
            if not p.startswith(_STATE["run_dir"] + os.sep) and p != _STATE["run_dir"]:
                raise Refused(f"sandbox: {event} on {p} refused")


def enter(run_dir: str, *, read_root=None) -> None:
    """Allow writes under run_dir only. Forbid reads under its enclosing job output root."""
    run_dir = os.path.realpath(run_dir)
    read_root = os.path.realpath(read_root) if read_root is not None else run_dir
    if run_dir != read_root and not run_dir.startswith(read_root + os.sep):
        raise Refused("the run directory must lie under the job output root")
    if _STATE["installed"]:
        if _STATE["run_dir"] != run_dir or _STATE["read_root"] != read_root:
            raise Refused("the sandbox is already installed for another run directory")
        return
    os.makedirs(run_dir, exist_ok=True)
    _STATE["run_dir"] = run_dir
    _STATE["read_root"] = read_root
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
