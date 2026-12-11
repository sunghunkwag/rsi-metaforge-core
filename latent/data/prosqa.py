"""ProsQA, fetched from the pinned commit of the COCONUT repository and checked by SHA-256.

The files are not committed (the train file is about 31 MB); ``MANIFEST.json`` pins the commit,
the sizes and the hashes. ``load(name)`` fetches a file once into ``latent/data/cache/`` and
refuses it if its hash differs.

    python -m latent.data.prosqa            # fetch and verify all three files
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = json.loads((HERE / "MANIFEST.json").read_text())
CACHE = Path(os.environ.get("LATENT_DATA_CACHE", HERE / "cache"))


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def path_of(name: str) -> Path:
    """The verified local copy of one pinned file, fetched on first use."""
    spec = MANIFEST["files"][name]
    CACHE.mkdir(parents=True, exist_ok=True)
    target = CACHE / name
    if not target.exists() or sha256_of(target) != spec["sha256"]:
        url = MANIFEST["url_template"].format(commit=MANIFEST["commit"], name=name)
        tmp = target.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as out:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
        got = sha256_of(tmp)
        if got != spec["sha256"]:
            tmp.unlink()
            raise RuntimeError(f"{name}: SHA-256 {got} differs from the pinned {spec['sha256']}")
        tmp.replace(target)
    return target


def load(name: str) -> list:
    return json.loads(path_of(name).read_text())


if __name__ == "__main__":
    for name in MANIFEST["files"]:
        p = path_of(name)
        print(name, p.stat().st_size, "bytes", sha256_of(p))
