"""A machine in a process of its own, behind a fence that the kernel holds: it can compute, read the lines it is told and answer them, and nothing else. No file, no network, no other program.

    python -s -S -P fenced.py KIND SEED [PLACES ..]

A line it is told says for whom it is: `b0 ...` begins anew for the body 0, `t0 ...` is what this body has typed. Every answer is one line of JSON: the text, the prompt that follows it, what was gained,
and whether the machine has come to its end. What a machine needs from files it reads before the fence is closed.
"""
import ctypes
import json
import os
import random
import resource
import struct
import sys

ROOM = 1200                             # characters of an answer that are written down


def same_places():
    """The same addresses in every run, so that the same lines get the same answers."""
    libc = ctypes.CDLL(None)
    now = libc.personality(0xffffffff)
    if now != -1 and not now & 0x0040000 and libc.personality(now | 0x0040000) != -1:
        os.execv(sys.executable, [sys.executable, "-s", "-S", "-P", *sys.argv])


def fence(memory: int = 700 << 20, seconds: int = 600):
    """From here on: read from the standard input, write to the standard output, ask for memory, tell the time, and end. Everything else is refused by the kernel, and nothing can take that back."""
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl(1, 9, 0, 0, 0)                                                                  # goes when its parent goes
    for what, much in ((resource.RLIMIT_AS, memory), (resource.RLIMIT_CPU, seconds), (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(what, (much, much))
    os.closerange(3, 4096)
    if os.getuid() == 0:
        os.setgroups([])
        os.setresgid(65534, 65534, 65534)
        os.setresuid(65534, 65534, 65534)
    resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
    allow, deny = 0x7fff0000, 0x00050001
    line = lambda code, yes, no, k: struct.pack("HBBI", code, yes, no, k)                                                                                                                 # noqa: E731
    book = [line(0x20, 0, 0, 4), line(0x15, 1, 0, 0xC000003E), line(0x06, 0, 0, 0x80000000), line(0x20, 0, 0, 0)]
    for call, which, value in ((0, 0, 0), (1, 0, 1), (9, 4, 0xffffffff)):                      # read, write, and memory that belongs to no file
        book += [line(0x15, 0, 4, call), line(0x20, 0, 0, 16 + 8 * which), line(0x15, 0, 1, value), line(0x06, 0, 0, allow), line(0x06, 0, 0, deny)]
    for call in (10, 11, 12, 13, 14, 15, 24, 25, 28, 39, 60, 98, 100, 131, 186, 202, 219, 228, 229, 231, 318):
        book += [line(0x15, 0, 1, call), line(0x06, 0, 0, allow)]
    book.append(line(0x06, 0, 0, deny))
    text = ctypes.create_string_buffer(b"".join(book))
    whole = ctypes.create_string_buffer(struct.pack("HxxxxxxP", len(book), ctypes.addressof(text)))
    if libc.prctl(38, 1, 0, 0, 0) or libc.prctl(22, 2, whole, 0, 0):
        os._exit(3)                                                                            # no machine without a fence


class Paper:
    """What the machine writes, as far as there is room."""

    def __init__(self):
        self.text, self.room = [], ROOM

    def write(self, s):
        if self.room > 0:
            self.text.append(str(s)[:self.room])
        self.room -= len(s)
        return len(s)

    def flush(self):
        pass

    def take(self) -> str:
        out, self.text, self.room = "".join(self.text), [], ROOM
        return out


class Python:
    """The interpreter itself, as it answers at its prompt, with those parts of its library that need nothing from outside."""
    KNOWS = ("abc array ast base64 binascii bisect builtins calendar cmath code codecs collections colorsys contextlib copy dataclasses datetime decimal difflib enum fractions functools graphlib hashlib heapq "
             "html inspect io ipaddress itertools json keyword math numbers operator pprint random re reprlib shlex statistics string struct sys textwrap time traceback types typing unicodedata zlib").split()

    def __init__(self, seed: int, places: list):
        import importlib
        for name in self.KNOWS:
            importlib.import_module(name)
        import code
        import io
        self.paper, self.code, self.io, self.seed = Paper(), code, io, seed
        str(1.5).encode("latin-1"), "x".encode("cp1252"), "x".encode("utf-16")                 # what is looked up only when it is first used

    def begin(self, who: int, what: str) -> tuple:
        sys.stdin, sys.stdout, sys.stderr = self.io.StringIO(""), self.paper, self.paper
        random.seed(self.seed)
        self.console = self.code.InteractiveConsole({"__name__": "__main__", "__builtins__": __builtins__})
        return "", ">>> ", 0, False

    def tell(self, who: int, line: str) -> tuple:
        ended = False
        try:
            more = self.console.push(line)
        except SystemExit:
            more, ended = False, True
        return self.paper.take(), "... " if more else ">>> ", 0, ended


class Proofs:
    """The checking machine of Metamath. A label that is typed puts its statement on the stack, in place of what it needs; when nothing but the theorem is left there, it is proved."""

    def __init__(self, seed: int, places: list):
        sys.path.insert(0, places[1])
        from rsi6.kernel.metamath import Database, Rejected
        with open(places[0], encoding="ascii") as f:
            self.db, self.no = Database.read(f.read()), Rejected
        self.of, self.stack = {}, {}

    def begin(self, who: int, what: str) -> tuple:
        a = self.of[who] = self.db.assertions[what]
        self.stack[who] = []
        return "".join(f"{h} {' '.join((tc, *st)) if tc != st[0] else ' '.join(st)}\n" for h, tc, st in a.essentials) + f"prove {a.label} {' '.join(a.stmt)}\n", "? ", 0, False

    def tell(self, who: int, line: str) -> tuple:
        a, stack = self.of[who], self.stack[who]
        if not line.strip():                                                                   # an empty line clears the table
            stack.clear()
            return "", "? ", 0, False
        for step in line.split():
            was = list(stack)
            try:
                stack.append(self.db._apply(a, step, stack))
            except self.no as e:
                stack[:] = was
                return str(e).partition(": ")[2] + "\n", "? ", 0, False
        if len(stack) == 1 and stack[0] == a.stmt:
            return f"{a.label} is proved\n", "", 1, True
        return f"{len(stack)} {' '.join(stack[-1])}\n", "? ", 0, False


class Chemistry:
    """Reads molecules written as SMILES and says what they are."""

    def __init__(self, seed: int, places: list):
        sys.path.extend(places)
        from rdkit import Chem, RDLogger
        from rdkit.Chem import Crippen, Descriptors, rdMolDescriptors
        RDLogger.logger().setLevel(RDLogger.CRITICAL)
        self.read, self.write, self.about = Chem.MolFromSmiles, Chem.MolToSmiles, (rdMolDescriptors, Descriptors, Crippen)
        self.clean = Chem.DetectChemistryProblems
        self.tell(0, "CC(=O)Oc1ccccc1C(=O)[O-].[Na+]")
        self.tell(0, "C1CC(C")

    def begin(self, who: int, what: str) -> tuple:
        return "", "> ", 0, False

    def tell(self, who: int, line: str) -> tuple:
        many, light, oily = self.about
        if not line.strip():
            return "", "> ", 0, False
        m = self.read(line.strip(), sanitize=False)
        if m is None:
            return "not a molecule\n", "> ", 0, False
        wrong = [p.Message() for p in self.clean(m)]
        if wrong:
            return wrong[0] + "\n", "> ", 0, False
        m = self.read(line.strip())
        if m is None:
            return "not a molecule\n", "> ", 0, False
        return (f"{many.CalcMolFormula(m)} {light.MolWt(m):.2f}\natoms {m.GetNumAtoms()} bonds {m.GetNumBonds()} rings {many.CalcNumRings(m)} aromatic {many.CalcNumAromaticRings(m)}\n"
                f"logp {oily.MolLogP(m):.2f} tpsa {many.CalcTPSA(m):.1f} donors {many.CalcNumHBD(m)} acceptors {many.CalcNumHBA(m)}\n{self.write(m)}\n"), "> ", 0, False


class Circuits:
    """The simulator ngspice. What is typed is a circuit, line by line, until `.end`; then it says what the voltages and currents are, and takes commands."""

    def __init__(self, seed: int, places: list):
        self.paper, self.lines, self.there = Paper(), [], False
        self.lib = lib = ctypes.CDLL(places[0])
        self.hear = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)(self._hear)
        self.leave = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)(lambda *a: os._exit(0))
        lib.ngSpice_Init(self.hear, None, self.leave, None, None, None, None)
        self.command("set nomoremode")
        self.command("set width=64")
        self.paper.take()

    def _hear(self, text, who, more):
        text = text.decode("ascii", "replace").partition(" ")[2]
        if not text.startswith(("Note:", "No. of Data", "Doing analysis", "Using ", "Reducing", "Reference value", "Trying ", "Dynamic gmin", "Source stepping")) and text.strip():
            self.paper.write(text.rstrip() + "\n")
        return 0

    def command(self, text: str):
        self.lib.ngSpice_Command(text.encode("ascii", "replace"))

    def begin(self, who: int, what: str) -> tuple:
        self.lines = ["* circuit"]
        return "", "+ ", 0, False

    def tell(self, who: int, line: str) -> tuple:
        if self.lines and line.strip().lower() != ".end":
            self.lines.append(line)
            return "", "+ ", 0, False
        if self.lines:
            self.lines.append(".end")
            text = [x.encode("ascii", "replace") for x in self.lines]
            self.lines = []
            self.lib.ngSpice_Circ((ctypes.c_char_p * (len(text) + 1))(*text, None))
            self.command("op")
            self.command("print all")
        elif line.strip():
            self.command(line.strip())
        return self.paper.take(), "ngspice > ", 0, False


KINDS = {"python": Python, "proofs": Proofs, "chemistry": Chemistry, "circuits": Circuits}


def main():
    same_places()
    kind, seed, places = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    machine, hear, say, dumps = KINDS[kind](seed, places), sys.stdin.buffer, sys.stdout.buffer, json.dumps
    fence()
    say.write(b"{}\n")
    say.flush()
    while line := hear.readline():
        what, _, text = line.decode("latin-1").rstrip("\n").partition(" ")
        text, prompt, gain, ended = (machine.begin if what[0] == "b" else machine.tell)(int(what[1:]), text)
        say.write(dumps({"text": text, "prompt": prompt, "gain": gain, "ended": ended}).encode() + b"\n")
        say.flush()
        if ended and kind == "python":
            os._exit(0)


if __name__ == "__main__":
    main()
