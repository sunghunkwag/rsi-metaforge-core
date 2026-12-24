"""What of a run's outputs goes into the repository:  python -m rsi13.pack OUT RESULTS

All that the reading needs. Left out: of the tries of R2 and of the long generations, how many units each quantity took, and of the tries of the chains, how many it took under the examiner; and the minds, but for the last one of the chain that found out most, with everything that it remembers. A chain, a
try and an exam follow from their seeds, so ``python -m rsi13.run`` gives all of it again."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from rsi13.read import load
from rsi13.run import write


def main(source: Path, to: Path) -> None:
    (to / "minds").mkdir(parents=True, exist_ok=True)
    for f in sorted(source.glob("*.json.gz")):
        if f.name.startswith("exams_"):
            shutil.copyfile(f, to / f.name)
            continue
        d = load(f)
        for t in d["tries"] if "tries" in d else [t for l in d["levels"] for t in l["tries"]]:
            for k in ("judged",) if f.name.startswith("chain_") else ("look", "judged"):
                if k in t:
                    del t[k]["units"]
        write(to / f.name, d)
    r = json.loads((source / "reading.json").read_text())
    G, purse = len(r["plan"]["units"]), f"{r['plan']['purse']:.0e}"
    best = max((k for k in r["growth"]["chains"] if k.startswith("open ")), key=lambda k: r["growth"]["chains"][k]["minds"][str(G)]["found"][purse])
    name = f"{best.replace(' ', '_')}_{G}.npz"
    shutil.copyfile(source / "minds" / name, to / "minds" / name)
    print("kept the mind", name)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
