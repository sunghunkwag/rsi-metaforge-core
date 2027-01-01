"""One command for the whole life: `python -m studies.liquid_mind`. It begins the life, or goes on exactly where the newest checkpoint stopped. Where there are GPUs, the mind lives on the first and
learns on all of them, in more bodies and with more stretches at once; a life may go from one kind of machine to the other and back.
"""
from __future__ import annotations

import argparse
import os
import signal
import time

os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")                                            # threads that wait must not take the machine from the worlds and the pushers
for cache in ("LRU_CACHE_CAPACITY", "ONEDNN_PRIMITIVE_CACHE_CAPACITY"):                        # nor may a program be kept for every shape an array has ever had: each update brings new ones, and every pusher had
    os.environ.setdefault(cache, "1")                                                          # grown by some 700 megabytes within fifty updates
import numpy as np                                                                             # noqa: E402
import torch                                                                                   # noqa: E402

from .life import Life                                                                         # noqa: E402


def line(life: Life, signs: list, spent: dict) -> str:
    """The vital signs of one window, to find what is dead; nothing here says how good the mind is."""
    mean = {k: np.mean([s[k] for s in signs if k in s], 0).tolist() for k in {k: 0 for s in signs for k in s}}
    show = lambda v: "/".join(f"{x:.2f}" for x in v) if isinstance(v, list) else f"{v:.3g}"                                                                                                 # noqa: E731
    c = life.count
    return (f"ch{c['chapter']} up{life.pushers.steps} {c['moments'] / 1e6:.3f}M moments {c['visits']} visits {len(life.packs)} packs {int((life.seat['visit'] >= 0).sum())} bodies {c['seconds'] / 60:.1f} min | "
            + " ".join(f"{k} {v:.2f}s" for k, v in spent.items()) + " | " + " ".join(f"{k} {a / n:.3g}" for k, (a, n) in life.signs_of.items())
            + f" skills {int((life.skills.seen >= 3).sum())} entries {len(life.library.entries)} ways {len(life.ways.ways)} passes {c.get('passes', 0):.2f} beside {len(life.beside)} elders {len(life.elders)}/{int((life.seat['who'][life.seat['visit'] >= 0] > 0).sum())} | " + " ".join(f"{k} {show(v)}" for k, v in mean.items()))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--path", default="runs/liquid_mind/mind.pkl")
    a.add_argument("--minutes", type=float, default=1e9)
    a.add_argument("--save", type=float, default=10, help="minutes between checkpoints")
    gpus = torch.cuda.device_count()
    a.add_argument("--device", default="cuda:0" if gpus else "cpu", help="where the mind lives")
    a.add_argument("--devices", default=",".join(f"cuda:{i}" for i in range(gpus)) or "cpu,cpu,cpu,cpu", help="where it learns, one process for each")
    a.add_argument("--seats", type=int, default=384 if gpus else 224)
    a.add_argument("--batch", type=int, default=64 * max(gpus, 1), help="stretches in one update; each of them takes some 45 to 60 megabytes where it is learned from")
    a.add_argument("--again", type=float, default=0, help="how often a stretch is learned from once more, however long it takes; 0: as often as the machine allows while the mind lives")
    a.add_argument("--room", type=float, default=4 if gpus else .8, help="gigabytes of memory for what was lived")
    a.add_argument("--leave", type=float, default=2.2, help="gigabytes of memory that new worlds leave to others")
    a.add_argument("--threads", type=int, default=2, help="for living; the worlds and the pushers have processes of their own")
    a.add_argument("--workers", type=int, default=os.cpu_count())
    a.add_argument("--scouts", type=int, default=2, help="processes that go ahead of the mind in the real worlds, each of which keeps about one processor busy whenever nobody else needs it")
    a.add_argument("--data", default=None, help="where the records of the real world lie (see fetch.py); beside the checkpoint, if nothing is said")
    a = a.parse_args()
    os.environ["LIQUID_MIND_DATA"] = os.path.abspath(a.data or os.path.join(os.path.dirname(a.path) or ".", "data"))
    torch.set_num_threads(a.threads)
    os.makedirs(os.path.dirname(a.path) or ".", exist_ok=True)
    size = {"seats": a.seats, "batch": a.batch, "again": a.again, "room": a.room * 1e9, "leave": a.leave * 1e3, "scouts": a.scouts, "workers": a.workers, "device": a.device, "devices": a.devices.split(",")}
    if os.path.exists(a.path):
        life = Life.take_up(a.path, **size)
        print(f"goes on at chapter {life.count['chapter']}", flush=True)
    else:
        life = Life(**size)
        print("begins with", sum(p.numel() for p in life.mind.parameters()), "slow weights", flush=True)
    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    signal.signal(signal.SIGINT, lambda *_: stop.append(1))
    signal.signal(signal.SIGUSR1, lambda *_: print("\n".join(f"  {p['name']:50s} {p['n']:3d} bodies, {p['cost'] * 1e3:6.1f} ms, every {p['stride']}, {p['ram']:4.0f} MB, helper {p['hand']}, window {p['windows']}"
                                                             for p in sorted(life.packs, key=lambda p: -p["ram"])), flush=True))
    began = saved = time.time()
    took = 0.
    try:
        while not stop and time.time() - began < a.minutes * 60:
            began_ = time.time()
            if life.take_hand(os.path.join(os.path.dirname(a.path) or ".", "hand.pkl")):
                print("a hand has come in that was practised beside the life; it leads in", sum(x > 2 * e for x, e in life.practised.values()), "worlds it knows, and where it was never tried", flush=True)
            signs, spent = life.go_on(last=began_ - saved > a.save * 60 - took)                # kept after this chapter, most likely
            took = time.time() - began_
            print(line(life, signs, spent), flush=True)
            if life.hush:
                life.keep(a.path)
                saved = time.time()
        life.keep(a.path)
        print("kept", a.path, flush=True)
    finally:
        life.finish()


if __name__ == "__main__":
    main()
