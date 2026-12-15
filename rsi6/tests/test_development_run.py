"""Guard the entrance to the full development comparison."""
from argparse import Namespace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rsi6.improver import archive, gates, run
from rsi6.improver.screen_audit import B0, PANEL


def rows(proved=169, parent=160):
    def builder(h, origin, score):
        return dict(kind="B", hash=h, origin=origin, screen=dict(proved=score, of=PANEL))
    return [builder(B0, "seed", 160), builder("p", "internal", parent),
            dict(builder("c", "internal", proved), parent="p", gain=proved-parent, beats_parent=True)]


class DevelopmentRun(unittest.TestCase):
    def test_worker_cannot_read_or_overwrite_siblings(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(run.sandbox._STATE), \
                patch.object(run.sys, "addaudithook"), patch.object(run.sys, "dont_write_bytecode"):
            own = Path(folder) / "first"
            other = Path(folder) / "second" / "screen.json"
            run.sandbox.enter(str(own), read_root=folder)
            run.sandbox._hook("open", (own / "screen.json", "w", 0))
            for mode in ("r", "w"):
                with self.assertRaises(run.sandbox.Refused):
                    run.sandbox._hook("open", (other, mode, 0))
            with self.assertRaises(run.sandbox.Refused):
                run.sandbox._hook("os.rename", (own / "file", other, -1, -1))

    def test_sequential_builders_use_separate_children(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(run.C, "World"), \
                patch.object(run.sandbox, "enter"), patch.object(run, "_screen_one") as direct, \
                patch("multiprocessing.get_context") as context:
            process = context.return_value.Process
            process.return_value.is_alive.return_value = False
            process.return_value.exitcode = 0
            args = Namespace(out=folder, builder=["a" * 64, "b" * 64], procs=1)
            run.cmd_screen(args)
            direct.assert_not_called()
            self.assertEqual([c.kwargs["args"][1] for c in process.call_args_list], args.builder)

    def test_worker_write_paths_are_distinct_but_both_outputs_are_private(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(run.sandbox, "enter") as enter, \
                patch.object(run, "_screen_one") as screen:
            args = Namespace(out=folder)
            for name in ("a" * 64, "b" * 64):
                run._screen_child("world", name, args)
                out = screen.call_args.args[2].out
                self.assertEqual(Path(out).parent, Path(folder))
                enter.assert_called_with(out, read_root=folder)
            self.assertNotEqual(*(c.args[2].out for c in screen.call_args_list))

    def setUp(self):
        self.args = Namespace(cmd="development", found="c", base=B0, gens=3)

    def test_both_margins_are_strict(self):
        run._require_screen(self.args, rows())
        for data in (rows(168, 159), rows(169, 161), rows(169, 167), rows(159, 150)):
            with self.assertRaisesRegex(ValueError, "both registered"):
                run._require_screen(self.args, data)

    def test_ineligible_or_inconsistent_history(self):
        for i, changed in ((1, dict(origin="calibration")), (1, dict(screen=None)),
                           (2, dict(screen=dict(proved=169, of=504))), (2, dict(gain=10)),
                           (2, dict(beats_parent=False)), (2, dict(kind="I"))):
            data = rows()
            data[i].update(changed)
            with self.assertRaises(ValueError):
                run._require_screen(self.args, data)
        for field, invalid in (("base", "p"), ("gens", 1), ("found", B0)):
            with self.assertRaises(ValueError):
                run._require_screen(Namespace(**(vars(self.args) | {field: invalid})), rows())

    def test_same_procedure_and_distinct_outputs(self):
        data = rows()
        data[-1]["origin"] = "lm"
        with tempfile.TemporaryDirectory() as folder, patch.object(archive, "open_archive"), \
                patch.object(archive, "view", return_value=data) as view, \
                patch.object(run.C, "World", return_value="world"), patch.object(run.sandbox, "enter"), \
                patch.object(run, "load_builder", side_effect=lambda h: h), patch.object(run, "guard"), \
                patch.object(gates, "r1", side_effect=lambda *a, **k: dict(holds=False, tests={}, holm={})) as r1:
            self.args.out = folder
            for stage in ("development", "null"):
                self.args.cmd = stage
                run.cmd_compare(self.args)
                self.assertEqual(r1.call_args.args, ("world", "c", B0))
                self.assertEqual(r1.call_args.kwargs["generations"], 3)
                report = json.loads((Path(folder) / f"{stage}_c.json").read_bytes())
                self.assertEqual(report.get("stage"), None if stage == "null" else stage)
                self.assertEqual(report["found"], "c")
                self.assertFalse(report["holds"])
            view.assert_called_once()


if __name__ == "__main__":
    unittest.main()
