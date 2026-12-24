"""Mechanisms, not merit: that a life which is taken up again goes on to the last bit, that several workers are one mind, that the fused law and the postponed gradients are what they stand for, and that the worlds are the real ones. All of it runs
in real worlds with a mind that has everything but is narrow. Needs PyTorch, envpool, nle and the libraries named in the workflow; a few minutes on two cores.

    python -m unittest studies.many_worlds.tests.test_life
"""
import dataclasses
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import torch

from studies.many_worlds import catalogue, fused, keep, streams
from studies.many_worlds.config import PRESETS
from studies.many_worlds.life import Life
from studies.many_worlds.link import Link
from studies.many_worlds.mind import Lin, Mind, held
from studies.many_worlds.worlds import Party

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
FEW = ("Pong-v5", "MontezumaRevenge-v5", "MazeHard-v0", "Craftax-Pixels-AutoReset-v1", "Craftax-Classic-Symbolic-v1", "NetHack", "Highway-v0", "Ant-v5", "WalkerWalk-v1", "HandReach-v0", "myoHandReachFixed-v0", "MeltingPot/coins", "JaxMARL/SMAX/3m",
       "JaxMARL/overcooked/cramped_room", "Go9x9-v1", "Chess-v1", "PettingZoo/Classic/TexasHoldem-v4", "PettingZoo/Atari/Pong-v3")


def few(folder):
    """A list of worlds that open quickly, from twelve engines."""
    path = os.path.join(folder, "few.json")
    with open(path, "w") as f:
        json.dump([w for w in json.load(open(catalogue.FILE)) if w["id"] in FEW], f)
    return path


def fingerprint(life):
    """Everything there is, as short names: `one.` is what all workers have in common."""
    out = {}

    def put(k, x):
        if torch.is_tensor(x):
            x = (x.float() if x.is_floating_point() else x).detach().cpu().numpy()
        out[k] = hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()[:12]
    for k, v in life.m.state_dict().items():
        put("one.m." + k, v)
    for k, v in (("field", life.sides[0].field), ("candidates", life.skills.code), ("worth", life.skills.worth), ("spread", life.rule.spread)):
        put("one." + k, v)
    out["one.count"], out["one.been"] = (life.windows, life.moments, life.visits), sorted(life.been.items())
    for i, side in enumerate(life.sides):
        for k, v in side.st.tensors().items():
            if k != "total":
                put(f"{i}.{k}", v)
    for i, p in enumerate(life.parties):
        put(f"party{i}", p.now["x"])
        out[f"party{i}.id"] = p.id
    put("chance", life.gen.get_state())
    return out


def one_life(folder, take_up, windows, save, rank=0, ranks=1, fd=0):
    """One worker of a short life."""
    c = PRESETS["small"]
    torch.set_num_threads(1)
    room = os.path.join(folder, f"room_{rank}")
    os.makedirs(room, exist_ok=True)
    os.chdir(room)
    life = Life(c, "cpu", folder, 5, Link(fd, rank, ranks, c.slots * (c.word + 1), Mind.weight_of(c)) if ranks > 1 else None, lambda x: None, few(room))
    if take_up:
        keep.take_up(life, folder)
    for k in range(windows):
        life.window()
        if k + 1 == save:
            keep.keep(life)
    torch.save(fingerprint(life), os.path.join(folder, f"{'again' if take_up else 'first'}_{rank}.pt"))
    life.close()


def crew(folder, take_up, windows, save, ranks):
    c = PRESETS["small"]
    fd = Link.open(ranks, c.slots * (c.word + 1), Mind.weight_of(c)) if ranks > 1 else 0
    call = f"from studies.many_worlds.tests.test_life import one_life; import sys; one_life({folder!r}, {take_up}, {windows}, {save}, int(sys.argv[1]), {ranks}, {fd})"
    all_ = [subprocess.Popen([sys.executable, "-c", call, str(r)], cwd=ROOT, pass_fds=(fd,) if fd else (), env={**os.environ, "PYTHONPATH": ROOT}) for r in range(ranks)]
    codes = [p.wait() for p in all_]
    if fd:
        os.close(fd)
    if any(codes):
        raise RuntimeError(f"workers ended with {codes}")
    return [torch.load(os.path.join(folder, f"{'again' if take_up else 'first'}_{r}.pt"), weights_only=False) for r in range(ranks)]


class OneLife(unittest.TestCase):
    def test_two_workers_are_one_mind_and_their_life_goes_on_to_the_last_bit(self):
        with tempfile.TemporaryDirectory() as folder:
            first = crew(folder, False, 6, 3, 2)
            again = crew(folder, True, 3, 0, 2)
        shared = [k for k in first[0] if k.startswith("one.")]
        self.assertGreater(len(shared), 100)
        self.assertEqual([k for k in shared if first[0][k] != first[1][k]], [])
        for a, b in zip(first, again):
            self.assertEqual(a.keys(), b.keys())
            self.assertEqual([k for k in a if a[k] != b[k]], [])

    def test_a_checkpoint_in_parts_is_the_same_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b, c = (os.path.join(folder, x) for x in "abc")
            for x in (a, b):
                os.makedirs(x)
            whole = os.urandom(2500)
            with open(os.path.join(a, "mind.bin"), "wb") as f:
                f.write(whole)
            with open(os.path.join(a, "now.json"), "w") as f:
                f.write("{}")
            part, keep.PART = keep.PART, 1000
            try:
                keep.parts(a, b)
            finally:
                keep.PART = part
            self.assertEqual(sorted(os.listdir(b)), ["mind.bin.00", "mind.bin.01", "mind.bin.02", "now.json"])
            keep.joined(b, c)
            with open(os.path.join(c, "mind.bin"), "rb") as f:
                self.assertEqual(f.read(), whole)
        self.assertLess(keep.PART, 100_000_000)


class Pieces(unittest.TestCase):
    def test_the_fused_law_is_the_law(self):
        if not fused.code():
            self.skipTest("no compiler here")
        torch.manual_seed(0)
        c = PRESETS["cpu"]
        m = Mind(c)
        m.ready()
        z, x, y, e, mood = torch.randn(c.trace, 5, c.post, c.pre) * 0.5, torch.randn(5, c.pre), torch.randn(5, c.post), torch.randn(5, c.post), torch.randn(5, 6)
        z.requires_grad_(), x.requires_grad_()
        weigh = torch.randn_like(z)
        out = []
        for there in (True, False):
            code, fused.code = fused.code, fused.code if there else (lambda: None)
            try:
                m.zero_grad()
                z.grad = x.grad = None
                m.ready()
                new = m.law(z, x, y, e, mood)
                (new * weigh).sum().backward()
                m.settle()
                out.append([new.detach().clone(), z.grad.clone(), x.grad.clone()] + [p.grad.clone() for k, p in m.named_parameters() if k.startswith("law_") and p.grad is not None])
            finally:
                fused.code = code
        self.assertGreater(len(out[0]), 8)
        for a, b in zip(*out):
            self.assertLess(float((a - b).abs().max()), 1e-4 * (1 + float(b.abs().max())))

    def test_what_weights_are_owed_is_their_gradient(self):
        """Against differences: the way a loss changes when weights move a little."""
        torch.manual_seed(1)
        lin = Lin([3, 9, 4], 7)
        lin.usual.normal_()
        x, y = torch.randn(11, 16), torch.randn(11, 7)
        x.requires_grad_()

        def loss():
            lin.ready()
            return (torch.tanh(lin(x)) * y).sum()
        loss().backward()
        lin.settle()
        for p in (lin.weight, lin.bias, x):
            way = torch.randn_like(p) * 1e-2
            with torch.no_grad():
                p += way
                a = float(loss())
                p -= 2 * way
                b = float(loss())
                p += way
            told = float((p.grad * way).sum()) * 2
            self.assertAlmostEqual((a - b) / told, 1.0, delta=0.02)
        before = lin.weight.grad
        lin.ready()
        with held():                                             # thought and dreams take the world model as it is
            z = lin(x)
        z.sum().backward()
        lin.settle()
        self.assertIs(lin.weight.grad, before)

    def test_what_is_usual_moves_and_nothing_else_changes(self):
        torch.manual_seed(2)
        lin, x = Lin(6, 5), torch.randn(4, 6)
        lin.ready()
        before = lin(x).detach().clone()
        lin.came = torch.randn(6)
        lin.follow(0.3)
        lin.ready()
        self.assertLess(float((lin(x).detach() - before).abs().max()), 1e-5)


class Worlds(unittest.TestCase):
    def test_the_list_holds_real_worlds_only(self):
        worlds = json.load(open(catalogue.FILE))
        self.assertGreater(len(worlds), 1000)
        self.assertEqual(len({w["id"] for w in worlds}), len(worlds))
        fams = {w["family"] for w in worlds}
        self.assertGreaterEqual(len(fams), 20)
        self.assertFalse(fams & catalogue.SKIP)
        self.assertEqual([w["id"] for w in worlds if catalogue.NOT.search(w["id"])], [])

    def test_a_world_lives_through_the_same_moves_once_more(self):
        rng = np.random.default_rng(3)
        with tempfile.TemporaryDirectory() as room:
            for id in ("NetHack", "Craftax-Pixels-AutoReset-v1", "JaxMARL/SMAX/3m", "Go9x9-v1"):
                p = Party(id, 11, 2, room)
                for _ in range(30):
                    can = rng.random((p.rows, p.n)) if p.now["legal"] is None else rng.random((p.rows, p.n)) * p.now["legal"]
                    p.send(np.where(p.now["awake"], can.argmax(1), -1), np.zeros((p.rows, 0), int))
                    p.recv()
                import pickle
                q = pickle.loads(pickle.dumps(p))
                self.assertTrue(q.again(room), id)
                for x in (p, q):
                    x.send(np.where(p.now["awake"], 0, -1) if p.now["legal"] is None else np.where(p.now["awake"], p.now["legal"].argmax(1), -1), np.zeros((p.rows, 0), int))
                a, b = p.recv(), q.recv()
                for k in ("row", "piece", "x", "u", "cost", "ended", "awake"):
                    self.assertTrue(np.array_equal(a[k], b[k]), f"{id}: {k}")
                p.close(), q.close()

    def test_in_the_recordings_who_knows_what_comes_gains_and_who_says_nothing_gets_nothing(self):
        have = streams.there(os.path.join(ROOT, "studies", "many_worlds", "_build"))
        if not have:
            self.skipTest("the recordings are not here; python -m studies.many_worlds.streams studies/many_worlds/_build/streams fetches them")
        for id in [x[0] for x in streams.names().values() if x[0].split("/")[1] in have]:
            for knows in (True, False):
                e = streams.Stream(id, 2, 5, 1.0, None, os.path.join(ROOT, "studies", "many_worlds", "_build"))
                r = []
                for _ in range(80):
                    at = np.minimum(e.at + e.hop * e.later, np.asarray(e.tape.ends)[-1] - 1)
                    v = np.clip((e.tape.track(at, e.asked) - e.tape.track(e.at, e.asked)) / (2 * e.usual), -1, 1) * knows
                    e.send(np.sign(v) * np.abs(v) ** (1 / 1.4) * 3 + 3, None)
                    r.append(e.recv()["r"].mean())
                self.assertGreater(np.mean(r), 0.1) if knows else self.assertEqual(np.abs(r).max(), 0.0)


class Sizes(unittest.TestCase):
    def test_a_life_can_move_to_another_machine(self):
        """The mind on a graphics card is the same mind: only how many bodies it wears differs."""
        a, b = (dataclasses.asdict(PRESETS[k]) for k in ("cpu", "gpu"))
        self.assertLessEqual({k for k in a if a[k] != b[k]}, {"seats", "elders", "dreams", "load", "memory", "ahead", "half", "eyes"})


if __name__ == "__main__":
    unittest.main()
