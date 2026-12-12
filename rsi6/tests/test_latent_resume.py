import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rsi6.experiments import resume_latent_stream as resume
from rsi6.kernel.ledger import digest


class GroupedData:
    name = "grouped"

    def instance_ids(self):
        return [f"{group}/{item}" for group in range(6) for item in range(40)]

    def group(self, item):
        return item.split("/")[0]


class TestLatentResume(unittest.TestCase):
    def test_archive_reserves_both_panels_and_checks_selected_memory(self):
        archive = resume.PACKAGE / "results/latent_stream/run.json"
        record = json.loads(archive.read_text(encoding="utf-8"))
        for panel in ("A", "B"):
            memory, seen = resume.restore(record, panel)
            self.assertEqual(memory["latent_stream"]["episodes"], 12)
            for domain in resume.DOMAINS:
                support, fresh = map(set, (seen[domain]["support"], seen[domain]["fresh"]))
                self.assertEqual((len(support), len(fresh)), (72, 36))
                self.assertTrue(support.isdisjoint(fresh))
        with self.assertRaises(ValueError):
            resume.restore(record, None)
        record["panels"]["B"]["checkpoint"]["latent_stream"]["baseline"] += 1.0
        with self.assertRaisesRegex(ValueError, "digest"):
            resume.restore(record, "B")

    def test_corrupted_history_cannot_release_scored_examples(self):
        archive = resume.PACKAGE / "results/latent_stream/run.json"
        record = json.loads(archive.read_bytes())
        env = GroupedData()
        domain = resume.DOMAINS[0]
        pools = [row["task"].copy() for panel in record["panels"].values()
                 for row in panel["episodes"] if row["task"]["domain"] == domain]
        other = record["panels"]["B"]["episodes"]
        task = next(row["task"] for row in other if row["task"]["domain"] == domain)
        task["fresh"] = task["fresh"][1:]
        with (patch.object(resume, "checked_environment", return_value=env),
              patch.object(resume, "tasks", return_value=pools),
              self.assertRaisesRegex(ValueError, "original fresh")):
            resume.advance(record, "A", domain)
        other[2]["arms"]["full"]["memory_in"] = "broken"
        with self.assertRaisesRegex(ValueError, "lineage"):
            resume.restore(record, "A")
        del record["panels"]["B"]
        with self.assertRaisesRegex(ValueError, "both original"):
            resume.restore(record, "A")

    def test_reuse_and_cross_split_checks(self):
        env = GroupedData()
        empty = {"support": [], "fresh": []}
        first = resume.select_ids(env, empty)
        self.assertEqual(resume.select_ids(env, empty), first)
        second = resume.select_ids(env, first)
        self.assertTrue(set(first["fresh"]).isdisjoint(second["fresh"]))
        self.assertTrue(set(map(env.group, first["fresh"])).isdisjoint(map(env.group, second["support"])))
        self.assertEqual(resume.select_ids(env, first, second["support"][:2], second["fresh"][:1]),
                         {"support": second["support"][:2], "fresh": second["fresh"][:1]})
        bad = [(first["support"], second["fresh"]), (second["support"], first["fresh"]),
               (first["fresh"][:2], second["fresh"]), (second["support"], second["support"][:1]),
               (2 * second["support"][:1], second["fresh"]), (second["support"], None)]
        for support, fresh in bad:
            with self.subTest(support=support, fresh=fresh), self.assertRaises(ValueError):
                resume.select_ids(env, first, support, fresh)
        bad_history = {"support": first["support"] + first["fresh"], "fresh": []}
        with self.assertRaisesRegex(ValueError, "history"):
            resume.select_ids(env, bad_history)

    def test_continuation_digest_covers_checkpoint_and_history(self):
        memory = {"latent_stream": {"version": 1, "episodes": 13}}
        fields = dict(format=resume.FORMAT, checkpoint=memory, seen={"forecasting": {}},
                      measurement={"memory_out": digest(memory)})
        record = {**fields, "digest": digest(fields)}
        self.assertEqual(resume.restore(record, None), (memory, fields["seen"]))
        with self.assertRaises(ValueError):
            resume.restore(record, "A")
        record["seen"]["forecasting"]["fresh"] = ["injected"]
        with self.assertRaisesRegex(ValueError, "damaged"):
            resume.restore(record, None)

    def test_output_publish_is_exclusive_and_no_partial_file_remains(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "episode.json"
            with self.assertRaises(ValueError):
                resume.save_new(path, {"score": float("nan")})
            self.assertEqual(list(Path(root).iterdir()), [])
            resume.save_new(path, {"episode": 13})
            with self.assertRaises(FileExistsError):
                resume.save_new(path, {"episode": 14})
            self.assertEqual(json.loads(path.read_bytes()), {"episode": 13})
            self.assertEqual(list(Path(root).iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
