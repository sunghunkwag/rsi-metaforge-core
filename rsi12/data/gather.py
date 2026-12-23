"""Fetches the SBML files of the models of BioModels that are *not* curated: the sealed half of the world. Nobody read them for this experiment; they are taken
as they come, and only counts are printed. Needs the open network (it runs on a hosted runner, see .github/workflows/rsi12-gather.yml).

  python -m rsi12.data.gather OUT.zip
"""
from __future__ import annotations

import collections
import concurrent.futures
import json
import sys
import time
import urllib.parse
import urllib.request
import zipfile

API = "https://www.ebi.ac.uk/biomodels"
MOST = 4_000_000                                                 # bytes of a file
QUERY = 'curationstatus:"Non-curated" AND modelformat:"SBML"'


def get(url: str, tries: int = 5) -> bytes:
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "rsi12 gather", "Accept": "*/*"}), timeout=120) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(2 ** k)


def ids() -> list:
    out, at = [], 0
    while True:
        page = json.loads(get(f"{API}/search?" + urllib.parse.urlencode({"query": QUERY, "numResults": 100, "offset": at, "sort": "id-asc", "format": "json"})))
        new = [m["id"] for m in page.get("models", [])]
        if at == 0:
            print("matches", page.get("matches"), "first page", len(new), flush=True)
        out += new
        at += 100
        if not new or at >= int(page.get("matches", 0)):
            return sorted(set(out))


def fetch(m: str):
    try:
        listing = json.loads(get(f"{API}/model/files/{m}?format=json"))
        main = [f for f in listing.get("main", []) if f["name"].lower().endswith((".xml", ".sbml"))]
        if not main:
            return m, None, "no sbml file"
        f = main[0]
        if int(f.get("fileSize", 0) or 0) > MOST:
            return m, None, "too large"
        b = get(f"{API}/model/download/{m}?" + urllib.parse.urlencode({"filename": f["name"]}))
        if b"<sbml" not in b[:20000]:
            return m, None, "not sbml"
        return m, b, "ok"
    except Exception as e:
        return m, None, type(e).__name__


def main(out: str) -> None:
    names = ids()
    print(len(names), "models", flush=True)
    why, size = collections.Counter(), 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z, concurrent.futures.ThreadPoolExecutor(6) as pool:
        for k, (m, b, w) in enumerate(pool.map(fetch, names)):
            why[w] += 1
            if b is not None:
                z.writestr(zipfile.ZipInfo(f"{m}.xml", (2026, 12, 23, 0, 0, 0)), b, zipfile.ZIP_DEFLATED)
                size += len(b)
            if k % 200 == 199:
                print(k + 1, dict(why), f"{size / 1e6:.0f} MB", flush=True)
    print("done", dict(why), f"{size / 1e6:.0f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
