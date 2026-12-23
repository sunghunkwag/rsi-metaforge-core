"""Fetches the CellML files of the Physiome Model Repository (models.cellml.org): published models of cells and organs, licensed in general under CC BY 3.0. For every exposure on the public list the page is
read and the archive of its workspace fetched once; the CellML files go into a zip, the addresses that they came from into sources.csv. One request at a time, with a pause, and only what robots.txt allows.

  python -m rsi14.data.gather OUT.zip
"""
from __future__ import annotations

import collections
import csv
import html
import io
import re
import sys
import tarfile
import time
import urllib.error
import urllib.request
import urllib.robotparser
import zipfile

ROOT = "https://models.cellml.org"
AGENT = "rsi14-gather (research; github.com/sunghunkwag/rsi-metaforge-core)"
PAUSE, MOST, FILE = 0.3, 30_000_000, 4_000_000                   # seconds; bytes of an archive; of a model


def fetch(url: str, tries: int = 4) -> bytes | None:
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
                b = r.read(MOST + 1)
            time.sleep(PAUSE)
            return b if len(b) <= MOST else None
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                return None
            time.sleep(5 * (k + 1))
        except Exception:
            time.sleep(5 * (k + 1))
    return None


def main(out: str) -> None:
    rules = urllib.robotparser.RobotFileParser()
    text = (fetch(ROOT + "/robots.txt") or b"").decode("utf8", "replace")
    print("robots.txt:\n" + text, flush=True)
    rules.parse(text.splitlines())
    allowed = lambda url: rules.can_fetch(AGENT, url)
    start = ROOT + "/e/listing/full-list"
    if not allowed(start):
        raise SystemExit("robots.txt does not allow the list")
    page = (fetch(start) or b"").decode("utf8", "replace")
    pages = list(dict.fromkeys(re.findall(r'href="(' + re.escape(ROOT) + r'/(?:e|exposure)/[0-9a-f]+/view)"', page)))
    print(len(pages), "exposures on the list", flush=True)
    why, had, rows, t0 = collections.Counter(), {}, [], time.time()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n, url in enumerate(pages):
            if n % 50 == 0:
                print(n, dict(why), f"{time.time() - t0:.0f} s", flush=True)
            if not allowed(url):
                why["not allowed"] += 1
                continue
            p = (fetch(url) or b"").decode("utf8", "replace")
            title = html.unescape(re.sub(r"\s+", " ", (re.findall(r"<title>(.*?)</title>", p, re.S) or [""])[0]).strip())
            a = re.findall(r'href="([^"]+/@@archive/([0-9a-f]+)/tgz)"', p)
            if not a:
                why["no archive"] += 1
                continue
            link, commit = a[0]
            if link in had:
                why["archive seen before"] += 1
                continue
            had[link] = 1
            if not allowed(link):
                why["not allowed"] += 1
                continue
            b = fetch(link)
            if b is None:
                why["archive not to be had"] += 1
                continue
            where, k = re.sub(r"[^A-Za-z0-9]+", "_", link.split("/workspace/")[-1].split("/@@archive")[0]) + "_" + commit[:8], 0
            try:
                with tarfile.open(fileobj=io.BytesIO(b)) as t:
                    for m in t:
                        if m.isfile() and m.name.lower().endswith((".cellml", ".xml")) and m.size <= FILE:
                            body = t.extractfile(m).read()
                            if b"cellml.org/cellml/1" in body:
                                z.writestr(f"{where}/{m.name.replace('..', '_')}", body)
                                k += 1
            except (tarfile.TarError, EOFError, OSError):
                why["archive not to be read"] += 1
                continue
            rows.append([where, url, link, title, k])
            why["archives"] += 1
            why["files"] += k
        s = io.StringIO()
        csv.writer(s).writerows([["folder", "exposure", "archive", "title", "files"], *rows])
        z.writestr("sources.csv", s.getvalue())
    print("done", dict(why), f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1])
