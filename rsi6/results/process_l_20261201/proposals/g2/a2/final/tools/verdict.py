"""The four tests of the note, read from a run of ``bench.py --base --controls --save FILE``.

    python proposal/tools/verdict.py FILE [--kinds bins,quad,...]

For every kind: the change of the acquired score, of the untrained score and of the learned part (acquired minus
the best of the untrained answer and the controls, each a mean over the seeds), and the CPU ratio. Then, over the
kinds: (a) the mean changes of the acquired score and of the learned part, (a') of the untrained score, (b) the
10 % point of the mean change of the learned part when the seeds of every kind are resampled (paired, 4000
times), (c) the ratio of the total CPU. The numbers are those of made-up instances: they show the direction and
the consistency of a change, not its size on a benchmark.
"""
import argparse
import json
import sys

import numpy as np


def part(runs, seeds):
    ac = np.mean([runs[s]["acquired"] for s in seeds])
    best = np.mean([runs[s]["untrained"] for s in seeds])
    n_c = min(len(runs[s].get("controls", [])) for s in seeds)
    for k in range(n_c):
        best = max(best, np.mean([runs[s]["controls"][k] for s in seeds]))
    return ac - best


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--kinds", default=None)
    args = parser.parse_args(argv)
    with open(args.file) as handle:
        data = json.load(handle)
    kinds = args.kinds.split(",") if args.kinds else list(data)
    rng = np.random.default_rng(0)
    d_ac, d_un, d_part, cpu_old, cpu_new, boot = [], [], [], 0.0, 0.0, []
    for kind in kinds:
        old, new = data[kind]["old"], data[kind]["new"]
        seeds = list(range(min(len(old), len(new))))
        a = np.mean([new[s]["acquired"] - old[s]["acquired"] for s in seeds])
        u = np.mean([new[s]["untrained"] - old[s]["untrained"] for s in seeds])
        p = part(new, seeds) - part(old, seeds)
        co = sum(old[s]["cpu_acquire"] + old[s]["cpu_untrained"] + old[s]["cpu_acquired"] for s in seeds)
        cn = sum(new[s]["cpu_acquire"] + new[s]["cpu_untrained"] + new[s]["cpu_acquired"] for s in seeds)
        d_ac.append(a)
        d_un.append(u)
        d_part.append(p)
        cpu_old, cpu_new = cpu_old + co, cpu_new + cn
        draws = []
        for _ in range(4000):
            pick = list(rng.choice(seeds, size=len(seeds), replace=True))
            draws.append(part(new, pick) - part(old, pick))
        boot.append(np.array(draws))
        print(f"{kind:9s} acquired {a:+.4f} untrained {u:+.4f} learned part {p:+.4f}  cpu {co:7.2f} -> {cn:7.2f} ({cn / max(co, 1e-9):.2f})")
    mean_boot = np.mean(np.stack(boot), axis=0)
    print(f"(a)  acquired {np.mean(d_ac):+.4f}, learned part {np.mean(d_part):+.4f} (each at least +0.005)")
    print(f"(a') untrained {np.mean(d_un):+.4f} (not below -0.005)")
    print(f"(b)  10 % point of the learned part change over resampled seeds {np.quantile(mean_boot, 0.1):+.4f} (above 0)")
    print(f"(c)  CPU {cpu_new / max(cpu_old, 1e-9):.3f} of the incumbent's (at most 1.15)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
