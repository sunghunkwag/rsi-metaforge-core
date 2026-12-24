"""One command for the whole life: `python -m studies.liquid_mind`. It begins the life, or goes on exactly where the newest checkpoint stopped."""
from __future__ import annotations

import argparse
import os
import signal
import time

os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")                                            # threads that wait must not take the machine from the worlds and the pushers
import torch                                                                                   # noqa: E402

from .life import Life                                                                         # noqa: E402


def line(life: Life, signs: list, spent: dict) -> str:
    """The vital signs of one window, to find what is dead; nothing here says how good the mind is."""
    if not signs:
        return f"ch{life.count['chapter']} {life.count['moments']} moments, nothing to learn from yet"
    mean = {k: (sum(s[k] for s in signs) / len(signs) if not isinstance(signs[0][k], list) else [sum(s[k][i] for s in signs) / len(signs) for i in range(len(signs[0][k]))]) for k in signs[0]}
    show = lambda v: "/".join(f"{x:.2f}" for x in v) if isinstance(v, list) else f"{v:.3g}"                                                                                                 # noqa: E731
    c = life.count
    return (f"ch{c['chapter']} up{life.pushers.steps} {c['moments'] / 1e6:.3f}M moments {c['visits']} visits {len(life.packs)} packs {int((life.seat['visit'] >= 0).sum())} bodies {c['seconds'] / 60:.1f} min | "
            + " ".join(f"{k} {v:.2f}s" for k, v in spent.items()) + " | " + " ".join(f"{k} {a / n:.3g}" for k, (a, n) in life.signs_of.items())
            + f" skills {int((life.skills.seen >= 3).sum())} entries {len(life.library.entries)} beside {len(life.beside)} elders {len(life.elders)}/{int((life.seat['who'][life.seat['visit'] >= 0] > 0).sum())} | " + " ".join(f"{k} {show(v)}" for k, v in mean.items()))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--path", default="runs/liquid_mind/mind.pkl")
    a.add_argument("--minutes", type=float, default=1e9)
    a.add_argument("--save", type=float, default=10, help="minutes between checkpoints")
    a.add_argument("--seats", type=int, default=224)
    a.add_argument("--batch", type=int, default=64)
    a.add_argument("--again", type=int, default=3, help="how often a stretch is learned from once more")
    a.add_argument("--room", type=float, default=.8, help="gigabytes of memory for what was lived")
    a.add_argument("--threads", type=int, default=2, help="for living; the worlds and the pushers have processes of their own")
    a.add_argument("--workers", type=int, default=os.cpu_count())
    a = a.parse_args()
    torch.set_num_threads(a.threads)
    os.makedirs(os.path.dirname(a.path) or ".", exist_ok=True)
    if os.path.exists(a.path):
        life = Life.take_up(a.path, a.workers)
        print(f"goes on at chapter {life.count['chapter']}", flush=True)
    else:
        life = Life(a.seats, batch=a.batch, again=a.again, room=a.room * 1e9, workers=a.workers)
        print("begins with", sum(p.numel() for p in life.mind.parameters()), "slow weights", flush=True)
    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    signal.signal(signal.SIGINT, lambda *_: stop.append(1))
    signal.signal(signal.SIGUSR1, lambda *_: print("\n".join(f"  {p['name']:50s} {p['n']:3d} bodies, {p['cost'] * 1e3:6.1f} ms, every {p['stride']}, {p['ram']:4.0f} MB, helper {p['hand']}, window {p['windows']}"
                                                             for p in sorted(life.packs, key=lambda p: -p["ram"])), flush=True))
    began = saved = time.time()
    try:
        while not stop and time.time() - began < a.minutes * 60:
            signs, spent = life.go_on()
            print(line(life, signs, spent), flush=True)
            if time.time() - saved > a.save * 60:
                life.keep(a.path)
                saved = time.time()
        life.keep(a.path)
        print("kept", a.path, flush=True)
    finally:
        life.finish()


if __name__ == "__main__":
    main()
