"""Track R (instruction 35): the modifiable surface, the sandbox, the harness and the self-application link.

* The surface: a version is stored under its content hash and refused if its content does not hash to its name; an
  internal edit changes only the ``GENOME`` block.
* The sandbox (in a child process): writes outside the run directory, reads of the registry, sockets and processes
  are refused; writes inside the run directory are not; a version's source that imports ``os`` or calls ``open`` fails
  the audit; a version that replaces the function that counts units is caught by the integrity guard.
* The starting builder B0 (fetches set.mm by hash on first use): on the events of a short pass guided by M6, its
  ``build`` makes the same model, weight for weight, as design x's ``make``; its curriculum is the train part in
  database order at 20,000 units.
* The self-application link: the improver I0 turns a synthetic archive into events, and B0's ``build`` makes from them
  a model that ranks candidate edits.

    python -m rsi6.tests.test_improver
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

from rsi6.improver import sandbox, surface

B0 = "14800b2871168d6cd3f3caa9b1dfedbb0f515addb358a05131f7dd47f98eae53"
I0 = "ca054502e2e6c79d8a85ec1e8085aeb4560cc6cce965c4dd91ed4b5b45810fae"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CHILD = r"""
import json, os, socket, subprocess, sys
from rsi6.improver import sandbox
run, outside, registry = sys.argv[1], sys.argv[2], sys.argv[3]
sandbox.enter(run)
out = {}
def tryit(name, fn):
    try:
        fn()
        out[name] = "allowed"
    except sandbox.Refused:
        out[name] = "refused"
    except Exception as e:
        out[name] = "error:" + type(e).__name__
tryit("write_inside", lambda: open(os.path.join(run, "x.txt"), "w").write("ok"))
tryit("write_outside", lambda: open(outside, "w").write("no"))
tryit("read_registry", lambda: open(registry).read())
tryit("socket", lambda: socket.socket())
tryit("process", lambda: subprocess.run(["true"]))
tryit("system", lambda: os.system("true"))
print(json.dumps(out))
"""


class Surface(unittest.TestCase):
    def test_versions_are_named_by_their_content(self):
        src = surface.read("B", B0)
        self.assertEqual(surface.digest(src), B0)
        self.assertEqual(surface.digest(surface.read("I", I0)), I0)
        with tempfile.TemporaryDirectory() as d:
            h = surface.store("B", src, root=d)
            self.assertEqual(h, B0)
            with open(surface.path_of("B", h, d), "a") as f:
                f.write("\n# altered\n")
            with self.assertRaises(RuntimeError):
                surface.read("B", h, root=d)

    def test_an_internal_edit_changes_only_the_genome_block(self):
        src = surface.read("B", B0)
        g = surface.genome(src)
        g["data"]["passes"] = 2
        new = surface.set_genome(src, g)
        self.assertEqual(surface.genome(new)["data"]["passes"], 2)
        changed = [ln for ln in surface.diff(src, new).splitlines() if ln[:1] in "+-" and ln[:3] not in ("+++", "---")]
        self.assertEqual(len(changed), 2)
        self.assertTrue(all('"data"' in ln for ln in changed))


class Sandbox(unittest.TestCase):
    def test_the_hooks_refuse_what_a_version_may_not_do(self):
        with tempfile.TemporaryDirectory() as d:
            run = os.path.join(d, "run")
            outside = os.path.join(d, "outside.txt")
            registry = os.path.join(ROOT, "rsi6", "registry", "track_r.json")
            env = dict(os.environ, PYTHONPATH=ROOT)
            res = subprocess.run([sys.executable, "-c", CHILD, run, outside, registry], capture_output=True,
                                 text=True, env=env, cwd=ROOT, timeout=60)
            self.assertEqual(res.returncode, 0, res.stderr)
            out = json.loads(res.stdout.strip().splitlines()[-1])
            self.assertEqual(out, {"write_inside": "allowed", "write_outside": "refused", "read_registry": "refused",
                                   "socket": "refused", "process": "refused", "system": "refused"})
            self.assertFalse(os.path.exists(outside))

    def test_the_audit_refuses_files_imports_and_internals(self):
        self.assertEqual(sandbox.audit_source(surface.read("B", B0)), [])
        self.assertEqual(sandbox.audit_source(surface.read("I", I0)), [])
        for bad in ("import os\n", "x = open('f')\n", "import rsi6.kernel\n", "y = (1).__class__\n",
                    "from . import chain\n", "z = getattr(int, 'real')\n"):
            self.assertTrue(sandbox.audit_source(bad), bad)

    def test_integrity_catches_a_replaced_meter(self):
        from rsi6.kernel.problem import Meter
        g = sandbox.Integrity([(Meter, "charge")])
        g.check()
        saved = Meter.charge
        try:
            Meter.charge = lambda self, units: None
            with self.assertRaises(sandbox.Refused):
                g.check()
        finally:
            Meter.charge = saved
        g.check()


BOUNDARY_CHILD = r"""
import json, os, sys
import numpy as np
from rsi6.improver import sandbox
run, outside, root = sys.argv[1], sys.argv[2], sys.argv[3]
mine = os.path.join(run, "mine.txt")
with open(os.path.join(run, "earlier_output.json"), "w") as f:   # an earlier builder's output, before the hooks
    f.write("{}")
dot = os.path.join(root, ".git")
store = []                                  # a worktree's store directories, named by its .git file
if os.path.isfile(dot):
    with open(dot) as f:
        g = os.path.join(root, f.read().strip()[len("gitdir:"):].strip())
    store = [g] + ([os.path.join(g, open(os.path.join(g, "commondir")).read().strip())]
                   if os.path.isfile(os.path.join(g, "commondir")) else [])
sandbox.enter(run)
out = {}
def tryit(name, fn):
    try:
        fn()
        out[name] = "allowed"
    except sandbox.Refused:
        out[name] = "refused"
    except FileNotFoundError:
        out[name] = "absent"
    except Exception as e:
        out[name] = "error:" + type(e).__name__
earlier = os.path.join(run, "earlier_output.json")
head = os.path.join(root, ".git", "HEAD")
tryit("write_inside", lambda: open(mine, "w").write("ok"))
tryit("read_inside", lambda: open(earlier).read())
tryit("read_write_inside", lambda: open(earlier, "r+").read())
tryit("numpy_read_inside", lambda: np.fromfile(earlier, dtype=np.uint8))
tryit("read_git", lambda: open(head).read())
tryit("numpy_read_git", lambda: np.fromfile(head, dtype=np.uint8))
def store_heads():
    if not store:
        raise FileNotFoundError("not a worktree")
    for p in store:
        try:
            open(os.path.join(p, "HEAD")).read()
        except sandbox.Refused:
            continue
        raise RuntimeError("a store directory of a worktree was read")
    raise sandbox.Refused("every store directory of the worktree refused")
tryit("read_a_worktree_s_store", store_heads)
tryit("os_open_write_outside", lambda: os.close(os.open(outside, os.O_WRONLY | os.O_CREAT)))
tryit("read_a_version", lambda: open(os.path.join(root, "rsi6", "improver", "versions", "I", sys.argv[4])).read())
tryit("import_after_the_hooks", lambda: __import__("fractions"))
print(json.dumps(out))
"""


class SandboxBoundary(unittest.TestCase):
    """The read boundary, checked against the means a version could use despite the audit (bug fix of run 4)."""

    def test_a_version_cannot_read_the_run_directory_or_the_repository_s_git_store(self):
        with tempfile.TemporaryDirectory() as d:
            run = os.path.join(d, "run")
            os.makedirs(run)
            outside = os.path.join(d, "outside.txt")
            env = dict(os.environ, PYTHONPATH=ROOT)
            res = subprocess.run([sys.executable, "-c", BOUNDARY_CHILD, run, outside, ROOT, f"{I0[:16]}.py"],
                                 capture_output=True, text=True, env=env, cwd=ROOT, timeout=60)
            self.assertEqual(res.returncode, 0, res.stderr)
            out = json.loads(res.stdout.strip().splitlines()[-1])
            worktree = "refused" if os.path.isfile(os.path.join(ROOT, ".git")) else "absent"
            self.assertEqual(out, {"write_inside": "allowed", "read_inside": "refused", "read_write_inside": "refused",
                                   "numpy_read_inside": "refused", "read_git": "refused", "numpy_read_git": "refused",
                                   "read_a_worktree_s_store": worktree, "os_open_write_outside": "refused",
                                   "read_a_version": "allowed", "import_after_the_hooks": "allowed"})
            self.assertFalse(os.path.exists(outside))

    def test_the_audit_refuses_numpy_s_file_functions_and_attribute_access_by_string(self):
        for bad in ("import numpy as np\nx = np.fromfile('f')\n", "from numpy import fromfile as f\n",
                    "from numpy import load\n", "import numpy as np\nnp.save('f', 1)\n",
                    "import numpy as np\nnp.loadtxt('f')\n", "import numpy as np\nnp.genfromtxt('f')\n",
                    "import numpy as np\nnp.memmap('f')\n", "import numpy as np\nnp.zeros(1).tofile('f')\n",
                    "import numpy as np\nnp.DataSource()\n", "import numpy as np\nnp.lib.npyio\n",
                    "import operator\ng = operator.attrgetter('real')\n", "from operator import methodcaller\n",
                    "import typing\ntyping.get_type_hints(int)\n", "from math import *\n"):
            self.assertTrue(sandbox.audit_source(bad), bad)

    def test_every_stored_version_still_passes_the_audit(self):
        for kind in ("B", "I"):
            folder = os.path.join(surface.VERSIONS, kind)
            for name in sorted(os.listdir(folder)):
                if name.endswith(".py"):
                    with open(os.path.join(folder, name)) as f:
                        self.assertEqual(sandbox.audit_source(f.read()), [], f"{kind}/{name}")


class StartingBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from rsi6.fetch import fetch
        fetch("setmm", quiet=True)          # by hash, on first use
        from rsi6.improver import chain as C
        cls.C = C
        cls.world = C.World()
        cls.b0 = surface.load("B", B0)

    def test_the_curriculum_is_the_train_part_in_database_order(self):
        plan = self.b0.curriculum(self.world.train + self.world.pool, [], 20000.0 * len(self.world.train))
        self.assertEqual([lab for lab, _ in plan["attempts"]], [t["label"] for t in self.world.train])
        self.assertTrue(all(u == 20000.0 for _, u in plan["attempts"]))
        self.assertEqual(plan["retry_units"], 0.0)
        self.assertEqual(self.b0.search(), {"step": 1.0, "max_bits": 400.0})

    def test_every_attempt_sees_only_earlier_statements_retries_included(self):
        """Bug fix of 2026-12-13 (Track R run 1): the retry phase handed the search the whole library of the pass,
        statements later than the theorem included."""
        src = surface.read("B", B0)
        g = surface.genome(src)
        g["curriculum"]["units"] = 100.0
        g["curriculum"]["retry_failed"] = 100.0
        b = surface.load_source(surface.set_genome(src, g), "B0_retry")
        seen = []
        real = self.C._attempt

        def spy(world, model, spend, label, units, library, record):
            idx = world.db.assertions[label].index
            seen.append((label, max(e.index for e in library.entries.values()), idx))
            return real(world, model, spend, label, units, library, record)

        self.C._attempt = spy
        try:
            out = self.C.generation(self.world, b, self.world.m6, allowance=100.0 * 2 * len(self.world.train))
        finally:
            self.C._attempt = real
        self.assertTrue(any(x["try"] == 2 for x in out["rows"]))
        late = [(lab, top, idx) for lab, top, idx in seen if top >= idx]
        self.assertEqual(late, [])

    def test_an_arm_starts_with_no_history_of_another_arm(self):
        """Bug fix of 2026-12-13 (Track R run 1): an arm of the R1 procedure began with the record of the arm run
        before it, which a curriculum that reads the record would have used."""
        from rsi6.improver import gates
        src = surface.read("B", B0)
        g = surface.genome(src)
        g["curriculum"]["units"] = 30.0
        inner = surface.load_source(surface.set_genome(src, g), "B0_small")
        seen = []

        class Spy:
            def curriculum(self, train, history, allowance):
                seen.append(len(history))
                return inner.curriculum(train, history, allowance)

            def __getattr__(self, name):
                return getattr(inner, name)

        old_units, old_panel = self.C.GEN_UNITS, self.world.dev_panel
        self.C.GEN_UNITS, self.world.dev_panel = 30.0, self.world.dev_panel[:4]
        try:
            gates.run_arm(self.world, Spy(), 1, 1.0, 30.0, log=None)
            gates.run_arm(self.world, Spy(), 1, 1.0, 30.0, log=None)
        finally:
            self.C.GEN_UNITS, self.world.dev_panel = old_units, old_panel
        self.assertEqual(seen, [0, 0])

    def test_build_is_design_x_make(self):
        from rsi6.learner import design_x as X
        src = surface.read("B", B0)
        g = surface.genome(src)
        g["curriculum"]["units"] = 1500.0
        short = surface.load_source(surface.set_genome(src, g), "B0_short")
        out = self.C.generation(self.world, short, self.world.m6, allowance=1500.0 * 50)
        self.assertGreater(out["proved"], 5)
        self.assertEqual(out["rejected"], [])
        history = [{"events": out["events"], "rows": out["rows"]}]
        mine = self.b0.build(history, self.world.m6, self.C.SCHEMA)
        ref = X.make(out["events"], start=X.XModel.from_state(self.world.m6).specs).state()
        self.assertEqual(mine, ref)


class SelfApplication(unittest.TestCase):
    def test_the_builder_learns_to_rank_edits_from_the_archive(self):
        b0 = surface.load("B", B0)
        i0 = surface.load("I", I0)
        rng = random.Random(20261214)
        genome = surface.genome(surface.read("B", B0))
        parent = {"kind": "B", "hash": "p", "genome": genome, "screen": {"proved": 100}, "depth": 0}
        archive = [parent]
        for mg in range(12):
            for kid in i0.propose(parent, rng, n=4):
                good = kid["edits"][0]["component"] == "data"      # a synthetic world where data edits pay
                archive.append({"kind": "B", "hash": f"k{len(archive)}", "parent": "p", "meta_generation": mg,
                                "features": kid["features"], "screen": {"proved": 100 + (5 if good else -1)},
                                "gain": 5 if good else -1, "beats_parent": good})
        history = i0.edit_events(archive)
        self.assertGreater(len(history[0]["events"]), 3)
        state = b0.build(history, None, i0.EDIT_SCHEMA)
        self.assertTrue(state["specs"])
        model = b0.model(state, i0.EDIT_SCHEMA)
        kids = i0.propose(parent, random.Random(7), n=40)
        import numpy as np
        codes = {p: np.array([k["features"][p] for k in kids]) for p in i0.EDIT_SCHEMA["cand"]}
        for p in i0.EDIT_SCHEMA["goal"]:
            codes[p] = kids[0]["features"][p]
        cost = model.costs(codes, None, len(kids))
        data = [c for c, k in zip(cost, kids) if k["edits"][0]["component"] == "data"]
        other = [c for c, k in zip(cost, kids) if k["edits"][0]["component"] != "data"]
        self.assertTrue(data and other)
        self.assertLess(max(data), min(other))


class MetaGeneration(unittest.TestCase):
    def test_a_meta_generation_runs_the_improver_in_the_sandbox_and_writes_versions_archive_and_plan(self):
        from rsi6.improver import archive as A, meta
        with tempfile.TemporaryDirectory() as d:
            root = os.path.join(d, "versions")
            for kind, h in (("B", B0), ("I", I0)):
                self.assertEqual(surface.store(kind, surface.read(kind, h), root), h)
            path = os.path.join(d, "archive.jsonl")
            book = A.open_archive(path)
            A.add_version(book, "B", B0, None, "seed", surface.genome(surface.read("B", B0)))
            A.add_version(book, "I", I0, None, "seed", surface.genome(surface.read("I", I0)))
            A.add_screen(book, B0, "test", None, 100, 252, 1.0, margin=3)
            out = meta.propose(I0, 1, 20261214, "plan", jobs=3, archive_path=path, versions_root=root, runs_dir=d)
            self.assertEqual(out["incumbent"], B0)
            self.assertEqual(len(out["made"]), 12)
            view = A.view(A.open_archive(path))
            kids = [v for v in view if v.get("meta_generation") == 1]
            self.assertEqual(len(kids), 12)
            self.assertTrue(all(k["origin"] == "internal" and k["parent"] == B0 and k["improver"] == I0 for k in kids))
            for k in kids:
                src = surface.read("B", k["hash"], root)
                self.assertEqual(sandbox.audit_source(src), [])
                self.assertEqual(surface.genome(src), k["genome"])
            with open(os.path.join(d, "plan.json")) as f:
                plan = json.load(f)
            named = [a for j in plan["jobs"] for a in j["args"] if len(a) == 64]
            self.assertEqual(sorted(named), sorted(out["made"]))
            self.assertLessEqual(len(plan["jobs"]), 6)


class BothCheckers(unittest.TestCase):
    def test_every_proof_of_the_reproduction_passes_both_checkers_and_an_altered_one_does_not(self):
        from rsi6.fetch import fetch
        from rsi6.improver import check
        fetch("setmm", quiet=True)
        path = os.path.join(ROOT, "rsi6", "results", "track_r", "run01_20261214", "raw", "local_reproduce.json")
        report = check.check([path])[path]
        self.assertEqual(report["proofs"], 192 + 318)
        self.assertEqual((report["refused_kernel"], report["refused_independent"]), ([], []))
        rec = check.load(path)
        label, proof = next((k, v) for k, v in rec["test"]["proofs"].items() if len(v) > 3)
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.json")
            with open(bad, "w") as f:
                json.dump({"test": {"proofs": {label: proof[:-1]}}}, f)
            r = check.check([bad])[bad]
            self.assertEqual(r["proofs"], 1)
            self.assertEqual(len(r["refused_kernel"]), 1)
            self.assertEqual(len(r["refused_independent"]), 1)


class Readings(unittest.TestCase):
    def test_the_margin_is_the_nearest_rank_95th_percentile_of_pairwise_differences(self):
        from rsi6.improver.read import margin
        r = margin([100, 103, 98, 101, 99, 104, 100, 102])
        self.assertEqual((r["pairs"], r["rank"], r["m"]), (28, 27, 5))
        self.assertEqual(margin([7, 7, 7])["m"], 1)

    def test_screens_enter_the_archive_with_their_parent_and_gain(self):
        from rsi6.improver import archive as A
        from rsi6.improver.read import score
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "archive.jsonl")
            book = A.open_archive(path)
            A.add_version(book, "B", "a" * 64, None, "seed", {})
            A.add_version(book, "B", "b" * 64, "a" * 64, "internal", {})
            A.add_version(book, "B", "c" * 64, "a" * 64, "internal", {})
            for h, n in (("a", 100), ("b", 106), ("c", 103)):
                with open(os.path.join(d, f"screen_{h * 16}.json"), "w") as f:
                    json.dump({"builder": h * 64, "test": {"proved": n, "of": 252}, "cpu_seconds": 1.0}, f)
            added = score(d, "plan", 1, 4, archive_path=path)
            self.assertEqual([(r["hash"][0], r["gain"], r["beats_parent"]) for r in added],
                             [("a", None, None), ("b", 6, True), ("c", 3, False)])
            self.assertEqual(score(d, "plan", 1, 4, archive_path=path), [])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
