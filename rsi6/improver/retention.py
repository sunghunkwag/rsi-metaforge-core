"""Describe case retention along actual builder lineages on already audited screens.

Only counts leave this reader. Neither the improver nor the qualification
procedure consumes the report. Pooled coverage is a retrospective union.
"""
import argparse
import json
from pathlib import Path

from rsi6.improver import archive, check, screen_audit as screens


def summarize(baseline, waves):
    """Each wave maps child hashes to (parent hash, solve set). Siblings share one prior."""
    solved = {screens.B0: baseline}
    history = solved.copy()
    continuous = solved.copy()
    union = set(baseline)
    reports = []
    for number, wave in enumerate(waves, 1):
        if not wave or solved.keys() & wave.keys():
            raise ValueError("empty wave or repeated builder")
        details, current = {}, {}
        for child, (parent, cases) in wave.items():
            if parent not in solved:
                raise ValueError("missing prior parent")
            gained = cases - solved[parent]
            current[child] = cases
            history[child] = history[parent] | cases
            continuous[child] = continuous[parent] & cases
            details[child] = dict(parent=parent, proved=len(cases), retained=len(cases & solved[parent]),
                                  gained=len(gained), lost=len(solved[parent] - cases),
                                  recovered=len(gained & history[parent]),
                                  new_to_lineage=len(cases - history[parent]),
                                  new_to_archive=len(cases - union),
                                  never_lost_since_B0=len(continuous[child]))
        pooled = set().union(*current.values())
        reports.append(dict(generation=number, versions=details, prior_coverage=len(union),
                            new_cases=len(pooled - union), cumulative_coverage=len(union | pooled)))
        union.update(pooled)
        solved.update(current)
    return reports


def audit(through, *, path=archive.PATH):
    """Cross-check raw solve sets with the accepted screen reports, excluding nulls and calibration."""
    if through < 1:
        raise ValueError("expected a positive generation")
    book = archive.open_archive(path)
    view = archive.view(book)
    ref = check.load(str(screens.BASELINE))
    labels = screens._screen(ref)
    base = set(ref["test"]["proofs"])
    if ref["builder"] != screens.B0 or len(base) != 160:
        raise ValueError("wrong reference screen")
    waves = []
    for n in range(1, through + 1):
        folders = list(Path(path).parent.glob(f"mg{n:02d}_*/screens.json"))
        if len(folders) != 1:
            raise ValueError("need one completed screen report per wave")
        report = json.loads(folders[0].read_bytes())
        candidates = {v["hash"]: v for v in view if v["kind"] == "B" and v["meta_generation"] == n
                      and v["origin"] in ("lm", "internal")}
        if not report["recorded"] or set(report["versions"]) != set(candidates):
            raise ValueError("incomplete screen report")
        wave = {}
        for f in (folders[0].parent / "raw").rglob("screen_*.json*"):
            raw = check.load(str(f))
            h = raw["builder"]
            if h in wave or h not in candidates or screens._screen(raw) != labels:
                raise ValueError("duplicate or mismatched screen")
            row, v = report["versions"][h], candidates[h]
            cases = set(raw["test"]["proofs"])
            if (v["parent"] != row["parent"] or not v["screen"] or v["screen"]["of"] != screens.PANEL
                    or len(cases) != v["screen"]["proved"] or row["proved"] != len(cases)
                    or sorted(cases - base) != row["gained"] or sorted(base - cases) != row["lost"]):
                raise ValueError("screen does not match the archived result")
            wave[h] = (v["parent"], cases)
        if set(wave) != set(candidates):
            raise ValueError("missing raw screen")
        waves.append(wave)
    return summarize(base, waves)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", type=int, required=True)
    print(json.dumps(audit(parser.parse_args().through), indent=1, sort_keys=True))
