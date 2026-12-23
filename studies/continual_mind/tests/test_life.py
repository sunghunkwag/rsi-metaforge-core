"""Mechanisms, not merit: that time, memory, evidence, consolidation and keeping work the way README.md says. Needs PyTorch, gymnasium and minigrid; a few minutes on one core; no data.

    python -m unittest studies.continual_mind.tests.test_life
"""
import os
import tempfile
import unittest

import numpy as np
import torch

from studies.continual_mind.config import load
from studies.continual_mind.fields import BODIES, FIELDS, Streams
from studies.continual_mind.life import Life
from studies.continual_mind.look import with_delay
from studies.continual_mind.memory import FOLLOWS, relations, when_effects_show
from studies.continual_mind.mind import Codec, Mind, Slow, collate
from studies.continual_mind.teach import lesson, weigh_changes
from studies.continual_mind.worker import HEARD, Worker

torch.set_num_threads(1)


def worker(field="room", moments=0, **changes):
    cfg = load("tiny", **changes)
    torch.manual_seed(0)
    mind = Mind(cfg)
    w, streams = Worker(cfg, "a", mind, Slow(mind), Codec(cfg), 1), Streams(field, cfg.streams, 1)
    event = streams.step([0] * cfg.streams)
    for _ in range(moments):
        event = streams.step(w.step(streams.body, event))
        if w.ready_to_learn():
            w.learn()
    return w, streams, event


class Time(unittest.TestCase):
    def test_a_state_stays_where_no_time_passes_and_goes_further_in_a_longer_time(self):
        cfg = load("tiny")
        mind = Mind(cfg)
        x = torch.randn(3, cfg.slot)
        with torch.no_grad():
            state = mind.core.born(3)
            still, short, long_ = (mind.core.ponder(state, x, t) for t in (0.0, 0.1, 3.0))
        for a, b, c, d in list(zip(state, still, short, long_))[:3]:
            self.assertLess(float((a - b).abs().max()), 1e-6)
            self.assertGreater(float((d - a).norm()), float((c - a).norm()))
        self.assertGreater(float((short.fast - state.fast).norm()), float((short.slow - state.slow).norm()))


class Memory(unittest.TestCase):
    def test_a_response_pattern_does_not_depend_on_what_things_look_like(self):
        """Other codes for the same sights (any rotation) and other names for the same moves: the numbers a key is made of stay the same."""
        torch.manual_seed(0)
        code, act = torch.randn(2, 20, 16), torch.randn(5, 6)[torch.randint(5, (2, 20))]
        first = torch.zeros(2, 20)
        first[:, 0] = first[1, 9] = 1
        rest = torch.rand(2, 20), torch.zeros(2, 20), first, torch.ones(2, 20)
        turn, other = torch.linalg.qr(torch.randn(16, 16))[0], torch.linalg.qr(torch.randn(6, 6))[0]
        a, known, _ = relations(code, act, *rest)
        b, _, _ = relations(code @ turn, act @ other, *rest)
        self.assertLess(float((a - b).abs().max()), 1e-4)
        self.assertEqual(known.shape[-1], FOLLOWS)
        self.assertGreater(float((a - relations(torch.randn(2, 20, 16), act, *rest)[0]).abs().max()), 0.1)

    def test_the_same_delay_gives_the_same_answer_in_two_bodies(self):
        """When the effects of moves show is read off the comparisons alone, for a pole on a cart and for a walk on a board, out of raw sights and without any learning."""
        for name in ("pole", "board"):
            for delay in (1, 2, 3):
                streams, dice = with_delay(name, delay, 32, 3), np.random.default_rng(0)
                moves = [np.zeros(32, int)] + [dice.integers(0, streams.body.moves, 32) for _ in range(36)]
                events = [streams.step(m) for m in moves]
                code = torch.tensor(np.stack([e.sight for e in events], 1))
                code = (code - code.mean((0, 1))) / code.std((0, 1))
                first, elapsed = (torch.tensor(np.stack([getattr(e, k) for e in events], 1)) for k in ("first", "elapsed"))
                act = torch.nn.functional.one_hot(torch.tensor(np.stack(moves, 1)), streams.body.moves).float() * (1 - first)[..., None]
                told, _, _ = relations(code, act, 0 * first, 0 * first, first, elapsed)
                shows, _ = when_effects_show(told[:, 12:])
                self.assertEqual(int(shows.mean(0).argmax()), delay, (name, delay))

    def test_only_what_happened_is_remembered(self):
        """Every fragment is, moment for moment, what the field handed out. What was imagined on the way is in none of them."""
        cfg = load("tiny")
        torch.manual_seed(0)
        mind = Mind(cfg)
        w, streams, seen = Worker(cfg, "a", mind, Slow(mind), Codec(cfg), 1), Streams("pole", cfg.streams, 1), []
        event = streams.step([0] * cfg.streams)
        for _ in range(3 * cfg.window + 1):
            seen.append(event)
            event = streams.step(w.step(streams.body, event))
        self.assertGreater(w.did["simulated again"] + w.did["acted"], 0)
        fragments = [f for f in w.episodes.kept if f.uid // 2 <= cfg.streams]
        self.assertEqual(len(fragments), cfg.streams)
        for s, f in enumerate(fragments):
            np.testing.assert_array_equal(f.sight.numpy(), np.stack([e.sight[s] for e in seen[: 2 * cfg.window]]))
            np.testing.assert_allclose(f.numbers[:, 0].numpy(), [e.utility[s] for e in seen[: 2 * cfg.window]])

    def test_memory_is_bounded(self):
        w, _, _ = worker("pole", 150)
        self.assertLessEqual(len(w.episodes.kept), w.cfg.fragments)
        self.assertGreater(w.episodes.made, w.cfg.fragments)
        self.assertLessEqual(len(w.patterns), w.cfg.patterns)
        self.assertGreater(len(w.patterns), 0)


class Living(unittest.TestCase):
    def test_every_field_that_is_installed_can_be_lived_in(self):
        for name in FIELDS:
            if name == "open":                                   # needs the package crafter
                continue
            w, streams, _ = worker(name, 3)
            moves = w.move.tolist()
            self.assertTrue(all(0 <= m < streams.body.moves for m in moves), name)

    def test_a_new_body_leaves_the_mind_as_it_was(self):
        w, _, _ = worker("room", 40)
        core = {k: v.clone() for k, v in w.mind.state_dict().items() if not k.startswith("bodies")}
        slow, updates, patterns = w.mood.state.slow.clone(), w.updates, len(w.patterns)
        self.assertGreater(updates, 0)
        w.arrive(BODIES["wheel2-5"])
        for k, v in core.items():
            self.assertTrue(torch.equal(v, w.mind.state_dict()[k]), k)
        self.assertTrue(torch.equal(slow, w.mood.state.slow))
        self.assertEqual((updates, patterns), (w.updates, len(w.patterns)))
        self.assertGreater(len(w.optimizer.state), 0)            # and the same optimizer goes on

    def test_what_is_heard_has_to_win_by_evidence(self):
        w, streams, event = worker("pole", 20)
        w.hear(w.say())
        heard = (w.source == HEARD).sum()
        self.assertGreater(int(heard), 0)
        self.assertTrue(bool((w.weight[:, -1] < w.weight.max(1).values).all()))
        before = w.weight.clone()
        w.step(streams.body, event)
        self.assertFalse(torch.equal(before, w.weight))


class Together(unittest.TestCase):
    def test_changes_are_weighed_and_not_averaged_blindly(self):
        old = {"p": torch.zeros(3), "mean": torch.zeros(2)}
        a, b = {"p": torch.tensor([1.0, 1.0, 0.0]), "mean": torch.ones(2)}, {"p": torch.tensor([-1.0, 0.0, 2.0]), "mean": torch.zeros(2)}
        out = weigh_changes(old, [a, b], [{"p": torch.tensor([9.0, 1.0, 1e-9])}, {"p": torch.tensor([1.0, 1.0, 10.0])}])
        self.assertGreater(float(out["p"][0]), 0.7)              # it mattered far more to the first one
        self.assertAlmostEqual(float(out["p"][2]), 2.0, places=2)
        self.assertTrue(torch.allclose(out["mean"], torch.ones(2), atol=1e-4))      # a running mean: from the one who has seen something

    def test_a_lesson_is_about_what_can_be_observed(self):
        w, _, _ = worker("room", 60)
        batch, _ = collate(w.episodes.kept[:4], "cpu")
        told = lesson(w.mind, w.slow, batch, torch.zeros(4, w.cfg.routine))
        self.assertEqual(told["error"].shape, (4,))
        self.assertEqual(told["seen"][0].shape[:2], (4, w.cfg.window - 1))
        self.assertTrue(all(torch.isfinite(v).all() for v in told.values() if torch.is_tensor(v)))

    def test_a_life_that_is_taken_up_again_goes_on_exactly_as_it_would_have(self):
        """Over a change of field, naps and a sleep, to the last bit: weights, memories, optimizers, worlds in mid-episode, dice."""
        def digest(life):
            return [float(sum(v.double().abs().sum() for v in w["mind"].values() if v.is_floating_point())) for w in life.both("weights").values()]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "checkpoint.pkl")
            life = Life(load("tiny"), {"a": ["room", "pole-late"], "b": ["wheel", "gap"]}, 56, apart=False)
            life.live(32), life.sleep(), life.live(16), life.keep(path)
            life.live(16), life.sleep(), life.live(8)
            again = Life.take_up(path, apart=False)
            self.assertEqual((again.now, again.sleeps), (48, 1))
            again.live(16), again.sleep(), again.live(8)
            self.assertEqual(digest(life), digest(again))


if __name__ == "__main__":
    unittest.main()
