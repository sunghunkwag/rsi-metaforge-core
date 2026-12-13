"""Track R: collect a plan's outputs from a run on GitHub-hosted runners (orchestration; uses the ``gh`` command).

``python -m rsi6.improver.collect RUN_ID DEST``: every artifact of the workflow run, unpacked under ``DEST/<artifact>/``;
a file over 1 MB is stored gzip-compressed (no file over 50 MB is kept). Prints what it wrote. The run's status and
conclusion are written to ``DEST/run.json``.
"""
from __future__ import annotations

import gzip
import io
import json
import os
import subprocess
import sys
import zipfile

REPO = "sunghunkwag/rsi-metaforge-core"


def gh(path: str, raw: bool = False):
    out = subprocess.run(["gh", "api", path], capture_output=True, check=True)
    return out.stdout if raw else json.loads(out.stdout)


def collect(run_id: str, dest: str) -> list:
    run = gh(f"repos/{REPO}/actions/runs/{run_id}")
    os.makedirs(dest, exist_ok=True)
    meta = {k: run.get(k) for k in ("id", "name", "head_branch", "head_sha", "status", "conclusion", "created_at",
                                    "updated_at", "html_url")}
    jobs = gh(f"repos/{REPO}/actions/runs/{run_id}/jobs?per_page=100")["jobs"]
    meta["jobs"] = [{k: j.get(k) for k in ("name", "status", "conclusion", "started_at", "completed_at")} for j in jobs]
    with open(os.path.join(dest, "run.json"), "w") as f:
        json.dump(meta, f, indent=1)
    written = []
    arts = gh(f"repos/{REPO}/actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
    for a in arts:
        if a.get("expired"):
            continue
        blob = gh(f"repos/{REPO}/actions/artifacts/{a['id']}/zip", raw=True)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for name in z.namelist():
                if name.endswith("/"):
                    continue
                data = z.read(name)
                path = os.path.join(dest, a["name"], name)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                if len(data) > 1_000_000 and not name.endswith(".gz"):
                    data, path = gzip.compress(data, mtime=0), path + ".gz"
                if len(data) > 50_000_000:
                    print(f"skipped (over 50 MB): {path}")
                    continue
                with open(path, "wb") as f:
                    f.write(data)
                written.append(path)
    return written


if __name__ == "__main__":
    for p in collect(sys.argv[1], sys.argv[2]):
        print(p)
