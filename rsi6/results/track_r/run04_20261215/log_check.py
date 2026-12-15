"""Track R, run 4: does each collected output carry the count the job printed when it wrote that output?

In a screening job every builder runs in turn in one process and one run directory, and until run 4's fix of the
sandbox a version could open files there. ``rsi6/improver/run.py`` prints ``screen <hash>: <proved> of <of> (<cpu> CPU
s)`` as it writes each output, so the job's log is a record, kept by GitHub outside the run directory, of what each
output held when it was written. This compares the two for every output of a plan.

    python3 -I rsi6/results/track_r/run04_20261215/log_check.py LOGS_DIR RAW_DIR OUT
"""
from __future__ import annotations

import glob
import gzip
import json
import os
import re
import sys

LINE = re.compile(r"screen ([0-9a-f]{16}): (\d+) of (\d+) \(([0-9.]+) CPU s\)")


def read(path: str) -> str:
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as f:
        return f.read()


def main(logs_dir: str, raw_dir: str, out: str) -> dict:
    logged = {}
    for p in sorted(glob.glob(os.path.join(logs_dir, "*.txt*"))):
        for m in LINE.finditer(read(p)):
            logged.setdefault(m.group(1), []).append({"proved": int(m.group(2)), "of": int(m.group(3)),
                                                      "cpu_seconds": float(m.group(4)), "log": os.path.basename(p)})
    rows, same = [], True
    for p in sorted(glob.glob(os.path.join(raw_dir, "**", "screen_*.json*"), recursive=True)):
        r = json.loads(read(p))
        h = r["builder"][:16]
        entry = {"builder": h, "proved": r["test"]["proved"], "of": r["test"]["of"], "cpu_seconds": r["cpu_seconds"],
                 "logged": logged.get(h, [])}
        entry["agrees"] = (len(entry["logged"]) == 1 and entry["logged"][0]["proved"] == entry["proved"]
                           and entry["logged"][0]["of"] == entry["of"]
                           and abs(entry["logged"][0]["cpu_seconds"] - entry["cpu_seconds"]) < 0.01)
        same &= entry["agrees"]
        rows.append(entry)
    report = {"outputs": len(rows), "logged_builders": len(logged), "all_agree": same and len(rows) == len(logged),
              "rows": rows}
    with open(out, "w") as f:
        json.dump(report, f, indent=1, sort_keys=True)
    return report


if __name__ == "__main__":
    r = main(*sys.argv[1:4])
    print(f"{r['outputs']} outputs, {r['logged_builders']} builders in the logs; every output agrees with its log line: "
          f"{r['all_agree']}")
