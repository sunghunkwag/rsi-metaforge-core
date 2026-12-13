"""Two optional offline classification domains for cold acquisition.

The pinned scikit-learn 1.9.1 wheel supplies the UCI optical digits test
file and its OpenML chess endgame fixture. Only the files are read. These
splits separate complete examples. No writer IDs accompany the digit rows.
"""
import csv
import gzip
import hashlib
from importlib.util import find_spec
import io
from pathlib import Path
import re

import numpy as np

from rsi6.kernel.ledger import digest


FILES = {
    "digits": ("data/digits.csv.gz",
               "09f66e6debdee2cd2b5ae59e0d6abbb73fc2b0e0185d2e1957e9ebb51e23aa22"),
    "chess": ("tests/data/openml/id_3/data-v1-dl-3.arff.gz",
              "c63fdf8861761f1ca70509f7d2d169a7cc053988c7b7c09c09a6db6124e208be"),
}
PANELS = ("A", "B")


def dataset_root():
    spec = find_spec("sklearn")
    if spec is None or not spec.origin:
        raise FileNotFoundError("cold classification requires data files from scikit-learn 1.9.1")
    return Path(spec.origin).parent / "datasets"


def _read(root, domain):
    name, expected = FILES[domain]
    payload = (root / name).read_bytes()
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError(f"{domain} file differs from the pinned scikit-learn 1.9.1 data")
    return gzip.decompress(payload).decode("utf-8")


def _digits(text):
    rows = np.loadtxt(io.StringIO(text), delimiter=",", ndmin=2)
    if (rows.shape[1] != 65 or not np.isfinite(rows).all() or np.any(rows != np.floor(rows))
            or np.any(rows < 0) or np.any(rows[:, :-1] > 16) or np.any(rows[:, -1] > 9)):
        raise ValueError("invalid digit pixels or labels")
    return (rows[:, :-1].copy(), rows[:, -1].astype(int),
            [f"pixel_{i}_{j}" for i in range(8) for j in range(8)], list(map(str, range(10))))


def _chess(text):
    """Parse just the nominal ARFF dialect in the pinned chess file."""
    lines = (line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("%"))
    fields = []
    for line in lines:
        if line.lower() == "@data":
            break
        if line.lower().startswith("@relation "):
            continue
        match = re.fullmatch(r"@attribute\s+'([^']+)'\s+\{(.+)\}", line, re.IGNORECASE)
        if match is None:
            raise ValueError("invalid chess attribute")
        name, choices = match.groups()
        values = next(csv.reader([choices], quotechar="'", skipinitialspace=True))
        if len(set(values)) != len(values) or "?" in values:
            raise ValueError("invalid chess vocabulary")
        fields.append((name, values))
    else:
        raise ValueError("missing ARFF data")
    if len(fields) < 2 or fields[-1][0] != "class":
        raise ValueError("missing final class field")
    rows = list(csv.reader(lines, quotechar="'", skipinitialspace=True))
    if not rows or any(len(row) != len(fields) for row in rows):
        raise ValueError("invalid chess row width")
    examples = np.asarray(rows)
    for i, (_, choices) in enumerate(fields):
        if not set(examples[:, i]).issubset(choices):
            raise ValueError("undeclared chess value")
    # Include all declared values, even when absent in a given partition.
    names = [f"{name}={v}" for name, choices in fields[:-1] for v in choices]
    x = np.column_stack([examples[:, i] == v for i, (_, choices) in enumerate(fields[:-1])
                         for v in choices]).astype(float)
    classes = fields[-1][1]
    y = np.array([classes.index(value) for value in examples[:, -1]], dtype=int)
    return x, y, names, classes


def _split(domain, x, y, n_classes):
    # IDs depend only on the domain and the unscaled, integer feature bytes.
    ids = [hashlib.sha256(domain.encode() + b"\0" + row.tobytes()).hexdigest()
           for row in x.astype(np.uint8)]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate feature row")
    parts = {name: {"train": [], "test": []} for name in PANELS}
    for label in range(n_classes):
        indices = sorted(np.flatnonzero(y == label), key=ids.__getitem__)
        for offset, name in enumerate(PANELS):
            block = indices[offset::2]
            count = (len(block) + 1) // 3
            if not count:
                raise ValueError("class too small for two disjoint support/query pairs")
            parts[name]["train"].extend(block[:-count])
            parts[name]["test"].extend(block[-count:])
    for panel in parts.values():
        for block in panel.values():
            block.sort(key=ids.__getitem__)
    return parts, ids


def load():
    """Return raw arrays and an outcome-free record of file identities and splits."""
    root = dataset_root()
    panels, identifiers, counts = ({p: {} for p in PANELS} for _ in range(3))
    sources = {}
    for domain, parse in (("digits", _digits), ("chess", _chess)):
        x, y, features, classes = parse(_read(root, domain))
        parts, ids = _split(domain, x, y, len(classes))
        path, checksum = FILES[domain]
        sources[domain] = dict(file=path, sha256=checksum, rows=len(x), features=features, classes=classes)
        for name, part in parts.items():
            train, test = part["train"], part["test"]
            keys = {side: [ids[i] for i in indices] for side, indices in part.items()}
            identifiers[name][domain] = keys
            counts[name][domain] = {side: len(block) for side, block in part.items()}
            panels[name][domain] = (x[train], y[train], x[test], y[test], keys["test"].copy())
    return panels, dict(sources=sources, ids=identifiers, ids_sha256=digest(identifiers), counts=counts)
