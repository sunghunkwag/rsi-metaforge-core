"""Frozen Wine and Iris splits for transfer from proof traces.

Only the packaged CSV files are used. The learner receives raw features
and support labels. The experiment runner owns the query labels.
"""
import csv
import hashlib
import io

import numpy as np

from rsi6.experiments.cold_classes import dataset_root
from rsi6.kernel.ledger import digest


FILES = {
    "wine": ("data/wine_data.csv", "a5f9961298dc86deafae12b9ee88a283508cefa03cd1f719e9dfe581ec898777"),
    "iris": ("data/iris.csv", "f9e3809b56cc0f2f2f69554b7a0ea04e94d0e2c21343c86593eaf5581551dab6"),
}
PANELS = ("A", "B")
SLOTS = (("A", "support"), ("B", "query"), ("A", "query"), ("B", "support"))


def _read(root, domain):
    name, expected = FILES[domain]
    payload = (root / name).read_bytes()
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError(f"{domain} differs from the pinned scikit-learn 1.9.1 file")
    return payload.decode("utf-8")


def _split(domain, text):
    lines = csv.reader(io.StringIO(text))
    header = next(lines, [])
    if len(header) != 5 or len(set(header[2:])) != 3:
        raise ValueError("expected a three-class dataset")
    n, width = map(int, header[:2])
    if n <= 0 or width <= 0:
        raise ValueError("invalid dataset dimensions")
    unique = {}
    count = 0
    for row in lines:
        if len(row) != width + 1:
            raise ValueError("invalid row width")
        features = tuple(float(v) or 0.0 for v in row[:-1])  # Canonicalize signed zeros.
        label = int(row[-1])
        if label not in range(3) or not np.isfinite(features).all():
            raise ValueError("invalid label or features")
        if unique.setdefault(features, label) != label:
            raise ValueError("conflicting labels for identical features")
        count += 1
    if count != n:
        raise ValueError("row count differs from header")

    # One row per numeric feature vector, independent of the CSV order.
    rows = {digest([domain, list(x)]): (x, y) for x, y in unique.items()}
    ids = {p: {"support": [], "query": []} for p in PANELS}
    offset = 0
    for label in range(3):
        keys = sorted(k for k, (_, y) in rows.items() if y == label)
        if len(keys) < len(SLOTS):
            raise ValueError("class too small for disjoint support and query sets")
        for key in keys:
            panel, side = SLOTS[offset % len(SLOTS)]
            ids[panel][side].append(key)
            offset += 1

    # Re-sort to avoid exposing label order within a block.
    panels = {}
    for p, parts in ids.items():
        arrays = []
        for keys in parts.values():
            keys.sort()
            features, labels = zip(*(rows[k] for k in keys))
            arrays.extend((np.asarray(features, dtype=float), np.asarray(labels, dtype=int)))
        panels[p] = tuple(arrays)
    return panels, ids, dict(rows=n, unique_rows=len(rows), features=width, classes=header[2:])


def load():
    """Return each panel's (X_support, y_support, X_query, y_query) by domain and split metadata."""
    root = dataset_root()
    panels, ids, counts = ({p: {} for p in PANELS} for _ in range(3))
    sources = {}
    for domain, (path, checksum) in FILES.items():
        data, keys, meta = _split(domain, _read(root, domain))
        sources[domain] = dict(file=path, sha256=checksum, **meta)
        for p in PANELS:
            panels[p][domain] = data[p]
            ids[p][domain] = keys[p]
            counts[p][domain] = {side: len(block) for side, block in keys[p].items()}
    return panels, dict(sources=sources, ids=ids, ids_sha256=digest(ids), counts=counts)
