"""Fetches the SBML files of the models of BioModels that are *not* curated: what the sealed panels are made of. Nobody read them for this experiment; they are
taken as they come, and only counts are printed. The source is the last bulk release that EMBL-EBI offers on its file server (one file, asked for once).
It needs the open network and so runs on a hosted runner (.github/workflows/rsi12-gather.yml).

  python -m rsi12.data.gather OUT.zip
"""
from __future__ import annotations

import collections
import hashlib
import re
import sys
import tarfile
import time
import urllib.request
import zipfile

ROOT = "https://ftp.ebi.ac.uk/pub/databases/biomodels/releases/"
MOST = 4_000_000                                                 # bytes of a model


def open_url(url: str, tries: int = 8):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "rsi12 gather (research; github.com/sunghunkwag/rsi-metaforge-core)"}), timeout=300)
        except Exception as e:
            print("  again:", url, repr(e)[:120], flush=True)
            if k == tries - 1:
                raise
            time.sleep(10 * (k + 1))


def listing(url: str) -> list:
    return [h for h in re.findall(r'href="([^"?]+)"', open_url(url).read().decode("utf8", "replace")) if not h.startswith("/")]


def main(out: str) -> None:
    dates = sorted(h for h in listing(ROOT) if re.match(r"\d{4}-\d\d-\d\d/", h))
    print(len(dates), "releases, the last ones", dates[-3:], flush=True)
    for d in reversed(dates):
        files = listing(ROOT + d)
        print(d, files, flush=True)
        pick = [f for f in files if "sbml" in f.lower() and f.endswith((".tar.bz2", ".tar.gz", ".tgz", ".tar.xz"))]
        if pick:
            break
    url = ROOT + d + sorted(pick)[0]
    print("fetching", url, flush=True)
    h, n = hashlib.sha256(), 0
    with open_url(url) as r, open("release.tar", "wb") as f:
        while b := r.read(1 << 20):
            f.write(b)
            h.update(b)
            n += len(b)
    print(n, "bytes, sha256", h.hexdigest(), flush=True)
    why, dirs = collections.Counter(), collections.Counter()
    with tarfile.open("release.tar") as t, zipfile.ZipFile(out, "w") as z:
        for m in t:
            if not m.isfile():
                continue
            name = m.name.rsplit("/", 1)[-1]
            dirs[m.name.rsplit("/", 2)[-2] if "/" in m.name else ""] += 1
            if not re.fullmatch(r"MODEL\d+\.xml", name):
                why["another file" if not name.startswith("BIOMD") else "curated"] += 1
            elif m.size > MOST:
                why["too large"] += 1
            else:
                z.writestr(zipfile.ZipInfo(name, (2026, 12, 23, 0, 0, 0)), t.extractfile(m).read(), zipfile.ZIP_DEFLATED)
                why["taken"] += 1
    print(dict(why), "directories", dirs.most_common(8))


if __name__ == "__main__":
    main(sys.argv[1])
