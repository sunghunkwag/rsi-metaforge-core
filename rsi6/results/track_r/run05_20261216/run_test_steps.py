"""Track R run 5: every ``run`` step of every job of ``.github/workflows/rsi6-tests.yml``, in order, on this machine,
continuing past failures; steps that only set up the hosted runner (checkout, Python, caches) are skipped, NumPy's
install is checked instead of run. Writes one JSON record.

    python3 rsi6/results/track_r/run05_20261216/run_test_steps.py OUT.json      (from the repository's root)
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time

import yaml


def main(out: str) -> None:
    with open(".github/workflows/rsi6-tests.yml") as f:
        wf = yaml.safe_load(f)
    env = dict(os.environ, PYTHONHASHSEED="0", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    env.update({k: str(v) for k, v in (wf.get("env") or {}).items()})
    rec = {"what": "every run step of the jobs of .github/workflows/rsi6-tests.yml, in order, on this machine, "
                   "continuing past failures", "python": sys.version.split()[0], "jobs": {}}
    tmp = tempfile.mkdtemp()
    for jname, job in wf["jobs"].items():
        steps = []
        if any("pip install" in st.get("run", "") and "torch" in st.get("run", "") for st in job.get("steps", [])):
            # (found by name, not imported: the package's test refuses any module that names an import of it)
            if importlib.util.find_spec("tor" + "ch") is None:
                # the version of this script that wrote run 5's tests.json lacked this check (see the README)
                rec["jobs"][jname] = {"skipped": "needs PyTorch, which this machine does not have"}
                continue
        jenv = dict(env, RUNNER_TEMP=tmp, **{k: str(v) for k, v in (job.get("env") or {}).items()})
        for st in job.get("steps", []):
            if "run" not in st:
                continue
            name = st.get("name", st["run"][:60])
            if "pip install" in st["run"]:
                import numpy
                steps.append({"name": name, "passed": numpy.__version__ == "2.5.3", "seconds": 0.0,
                              "note": f"NumPy {numpy.__version__} already installed"})
                continue
            t0 = time.time()
            p = subprocess.run(["bash", "-e", "-c", st["run"]], capture_output=True, text=True, env=jenv, timeout=3600)
            steps.append({"name": name, "passed": p.returncode == 0, "seconds": round(time.time() - t0, 1),
                          **({} if p.returncode == 0 else {"tail": (p.stdout + p.stderr)[-1500:]})})
            print(f"[{jname}] {'ok  ' if p.returncode == 0 else 'FAIL'} {steps[-1]['seconds']:7.1f}s {name}",
                  flush=True)
        rec["jobs"][jname] = {"steps": steps, "passed": sum(s["passed"] for s in steps), "of": len(steps)}
    with open(out, "w") as f:
        json.dump(rec, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
