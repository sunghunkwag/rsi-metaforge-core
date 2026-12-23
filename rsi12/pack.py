"""What of a run's outputs goes into the repository:  python -m rsi12.pack OUT RESULTS

Everything but one thing: of the tries of R2 and of the long generations, which quantities were found out is kept (all that the reading needs), and how many units each of them took is left out, 20 of 31 MB.
A chain, a try and an exam follow from their seeds, so ``python -m rsi12.run`` gives them again."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from rsi12.read import load
from rsi12.run import write


def main(source: Path, to: Path) -> None:
    (to / "minds").mkdir(parents=True, exist_ok=True)
    for f in sorted(source.glob("*.json.gz")):
        if not f.name.startswith(("arm_", "once_")):
            shutil.copyfile(f, to / f.name)
            continue
        d = load(f)
        for t in d["tries"] if "tries" in d else [t for l in d["levels"] for t in l["tries"]]:
            for k in ("look", "judged"):
                if k in t:
                    del t[k]["units"]
        write(to / f.name, d)
    for f in sorted((source / "minds").glob("*.npz")):
        shutil.copyfile(f, to / "minds" / f.name)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
