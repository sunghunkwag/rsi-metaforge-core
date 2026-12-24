"""What people once wrote for machines, put into books from which somebody at the keyboard types: sessions, each with what it is about and its lines. Whatever a machine cannot do behind its fence is
left out by trying it there. The program does this, never the mind.

python     the examples in the documentation of CPython 3.13 (PSF licence)
proofs     the propositional calculus of set.mm, the proof library of Metamath (public domain), with every proof written out
chemistry  molecules whose solubility was measured (ESOL, Delaney 2004), and those that open the NCI collection as it comes with rdkit
circuits   the example circuits that come with ngspice 43 (BSD licence)
"""
from __future__ import annotations

import csv
import doctest
import io
import json
import os
import re
import sys
import tarfile

from .machines import HERE, Fenced, needs

CPYTHON = "https://codeload.github.com/python/cpython/tar.gz/refs/tags/v3.13.1"
SET_MM = "https://raw.githubusercontent.com/metamath/set.mm/develop/set.mm"
ESOL = "https://deepchemdata.s3-us-west-1.amazonaws.com/datasets/delaney-processed.csv"
NCI = "https://raw.githubusercontent.com/rdkit/rdkit/master/Data/NCI/first_5K.smi"
NGSPICE = "https://sourceforge.net/projects/ngspice/files/ng-spice-rework/old-releases/43/ngspice-43.tar.gz/download"
WIDE = 60                               # characters of a line that is still typed
LINES = 40                              # lines after which a session ends


def texts(tar: bytes, fits) -> list:
    """The files of an archive whose names fit, read in memory and never unpacked."""
    with tarfile.open(fileobj=io.BytesIO(tar), mode="r:gz") as t:
        return [(m.name.partition("/")[2], t.extractfile(m).read().decode("utf-8", "replace")) for m in sorted(t.getmembers(), key=lambda m: m.name) if m.isfile() and m.size < 10 ** 6 and fits(m.name)]


def python(folder: str, get) -> list:
    parser, out = doctest.DocTestParser(), []
    for name, text in texts(get(CPYTHON), lambda n: "/Doc/" in n and n.endswith(".rst")):
        examples = []
        for part in re.split(r"\n(?=\S)", text):
            try:
                examples += [e.source.rstrip("\n").split("\n") for e in parser.get_examples(part)]
            except ValueError:                                                                 # not meant as an example
                pass
        machine, lines = None, []
        for source in [*examples, None]:
            if source is None or len(lines) >= LINES:
                if len(lines) >= 4:
                    out.append((name, lines))
                if machine:
                    machine.close()
                machine, lines = None, []
            if source is None or max(map(len, source)) > WIDE or len(source) > 16 or not all(x.isascii() for x in source):
                continue
            if machine is None:
                machine = Fenced("python", 1)
                machine.tell("b0 ")
            typed, got = [], {"prompt": ">>> ", "text": ""}
            for line in source + [""] * 2:
                if line == "" and got["prompt"] == ">>> ":
                    break
                typed.append(line)
                got = machine.tell("t0 " + line)
                if got is None or got["ended"]:
                    machine = None
                    break
            if machine and got["prompt"] == ">>> " and not re.search(r"ModuleNotFound|ImportError|NameError|PermissionError|OSError", got["text"]):
                lines += typed
    return out


def proofs(folder: str, get) -> list:
    sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
    from rsi6.kernel.metamath import Database
    text = re.sub(r"\$\(.*?\$\)", " ", get(SET_MM).decode("ascii"), flags=re.S)
    text = text[:text.index("ax-gen $a")]                                                      # where the propositional calculus ends
    text = re.sub(r"\s+", " ", text[:text.rindex("${")]) + "\n"
    db, out = Database.read(text), []
    with open(f"{folder}/proofs/set.mm.new", "w", encoding="ascii") as f:
        f.write(text)
    for label in db.order:
        a = db.assertions[label]
        if a.proof is None or not db.verify(label):
            continue
        steps, labels = db._decode(a, a.proof)
        stack, saved = [], []                                                                  # beside every statement on the stack, the labels that lead to it

        def do(name):
            need = 0 if name in db.hyp else len(db.assertions[name].hyps)
            parts = stack[len(stack) - need:] if need else []
            del stack[len(stack) - need:]
            stack.append([x for p in parts for x in p] + [name])
        for s in steps:
            if labels is None:
                do(s)
            elif s == "Z":
                saved.append(stack[-1])
            elif s <= len(labels):
                do(labels[s - 1])
            else:
                stack.append(saved[s - len(labels) - 1])
            if sum(map(len, stack)) > 60:
                break
        else:
            if db.verify(label, stack[0]):
                out.append((label, stack[0]))
    os.replace(f"{folder}/proofs/set.mm.new", f"{folder}/proofs/set.mm")
    return out


def chemistry(folder: str, get) -> list:
    known = [(r["Compound ID"], r["smiles"].strip()) for r in csv.DictReader(io.StringIO(get(ESOL).decode("utf-8")))]
    known += [("nci", x.split()[0]) for x in get(NCI).decode("ascii").splitlines() if x.strip()]
    known = [s for _, s in known if len(s) <= WIDE and s.isascii()]
    machine = Fenced("chemistry", 1)
    machine.tell("b0 ")
    known = [s for s in known if (machine.tell("t0 " + s) or {"text": "not"})["text"].count("\n") > 2]
    machine.close()
    return [("", known[i:i + 10]) for i in range(0, len(known), 10)]


def circuits(folder: str, get) -> list:
    out = []
    for name, text in texts(get(NGSPICE), lambda n: re.search(r"/(examples|tests)/.*\.(cir|sp|net|ckt)$", n)):
        net, orders, inside = [], [], False
        for line in text.expandtabs(1).splitlines()[1:]:                                       # the first line is only its name
            line = re.sub(r"\s+", " ", re.split(r"\s[$;]", line)[0]).strip()
            low = line.lower()
            if low.startswith((".control", ".endc")):
                inside = low.startswith(".control")
            elif inside:
                if re.match(r"(op|dc|tran|ac|tf|sens|alter|let|print|meas|run|show|alterparam|altermod)\b", low):
                    orders.append(line)
            elif line and not line.startswith("*") and low != ".end":
                net.append(line)
        if not 3 <= len(net) <= LINES or max(map(len, net + orders)) > 120:
            continue
        if any(x.lower().startswith((".tran", ".dc", ".ac", ".op")) for x in net):
            orders = ["run", *(o for o in orders if o.lower() != "run")]
        machine = Fenced("circuits", 1)
        machine.tell("b0 ")
        got = [machine.tell("t0 " + x) for x in (*net, ".end")][-1]
        if got and "=" in got["text"] and not re.search(r"(?i)error|unknown|can't|cannot|fatal", got["text"]):
            good = []
            for order in orders[:12]:
                got = machine.tell("t0 " + order)
                if got is None:
                    break
                if not re.search(r"(?i)error|unknown|can't|cannot|no such", got["text"]):
                    good.append(order)
            out.append((name, [*net, ".end", *good]))
        machine.close()
    return out


BOOKS = {"python": python, "proofs": proofs, "chemistry": chemistry, "circuits": circuits}


def write(folder: str, kind: str, get) -> int:
    """Makes the book for a machine, if the machine is there. Gives back how many sessions it holds."""
    os.makedirs(f"{folder}/{kind}", exist_ok=True)
    if kind != "proofs" and needs(kind) is None:
        return 0
    pages = BOOKS[kind](folder, get)
    with open(f"{folder}/{kind}/book.json.new", "w", encoding="utf-8") as f:
        json.dump(pages, f)
    os.replace(f"{folder}/{kind}/book.json.new", f"{folder}/{kind}/book.json")
    return len(pages)
