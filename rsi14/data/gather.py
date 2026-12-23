"""Fetches the CellML files of the Physiome Model Repository (models.cellml.org): published models of cells and organs, licensed in general under CC BY 3.0. For every exposure on the public list the page is
read, and every CellML file that it shows is fetched from its workspace once. They go into a zip, the addresses that they came from into sources.csv. One request at a time, with a pause, and only what
robots.txt allows: it closes the generated archives to programs, not the files.

  python -m rsi14.data.gather OUT.zip
"""
from __future__ import annotations

import collections
import csv
import html
import io
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
import zipfile

ROOT = "https://models.cellml.org"
AGENT = "rsi14-gather (research; github.com/sunghunkwag/rsi-metaforge-core)"
PAUSE, MOST, FILE = 0.3, 30_000_000, 4_000_000                   # seconds; bytes of a page; of a model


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
                why["page not allowed"] += 1
                continue
            p = (fetch(url) or b"").decode("utf8", "replace")
            title = html.unescape(re.sub(r"\s+", " ", (re.findall(r"<title>(.*?)</title>", p, re.S) or [""])[0]).strip())
            base = re.findall(r'href="([^"]+/@@file/([0-9a-f]+)/)', p)
            files = list(dict.fromkeys(re.findall(re.escape(url[:-4]) + r"([^\"?#]+\.cellml)/view", p)))
            if not base or not files:
                why["page without a CellML file"] += 1
                continue
            where = re.sub(r"[^A-Za-z0-9]+", "_", base[0][0].split("models.cellml.org/")[-1].split("/@@file")[0]) + "_" + base[0][1][:8]
            for f in files:
                link = base[0][0].replace("/@@file/", "/@@rawfile/") + f
                if link in had:
                    why["file seen before"] += 1
                    continue
                had[link] = 1
                if not allowed(link):
                    why["file not allowed"] += 1
                    continue
                b = fetch(link)
                if b is None or len(b) > FILE or b"cellml.org/cellml/1" not in b:
                    why["file not to be had or no CellML"] += 1
                    continue
                z.writestr(f"{where}/{f.replace('..', '_')}", b)
                rows.append([where, url, link, title])
                why["files"] += 1
        s = io.StringIO()
        csv.writer(s).writerows([["folder", "exposure", "file", "title"], *rows])
        z.writestr("sources.csv", s.getvalue())
    print("done", dict(why), f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1])
