"""The perfect key, handed to a chain at rest:  python -m rsi14.perfect.key KEPT [PURSE,..] [MOST:AFTER:PRICE,..]

An act that opens small questions cannot do better than this: a question of at most MOST variables that the mind does not know is found out at once (or as soon as AFTER units were spent on it in vain), whatever it is, for PRICE units.
The mind expects such questions to take no more than that. What such a key does not lift, no act that is made out of small questions can lift.
"""
import copy
import json
import sys

from rsi14.perfect.common import C, L, N, enter, found, kept, np, oracle, panels

KEYS = "0:0:0,1:0:0,2:0:0,3:0:0,4:0:0,6:0:0,8:0:0,12:0:0,20:0:0,300:0:0,8:0:2000,8:10000:2000,4:0:2000,4:10000:2000"


def mind_of(name: str):
    pack, A, acts = kept(name)
    M = N.Mind.unpack(pack, (A.memory.packed(), None))
    M.relates = acts
    if acts & 8:
        M.items, M.itemw = L.packed_items(A.relations)
    return M, A


def expecting(M, most: int, takes: float):
    """The same mind, which knows that questions of at most ``most`` variables take no more than this."""
    m = copy.copy(M)
    m.toil = M.toil.copy()
    m.toil[1:most + 1] = np.minimum(m.toil[1:most + 1], takes + np.arange(1, most + 1))
    return m


if __name__ == "__main__":
    enter()
    M, _ = mind_of(sys.argv[1])
    purses = [float(p) for p in (sys.argv[2] if len(sys.argv) > 2 else "1e5,1e6").split(",")]
    for key in (sys.argv[3] if len(sys.argv) > 3 else KEYS).split(","):
        most, after, price = (float(x) for x in key.split(":"))
        oracle(int(most), after, price)
        m = expecting(M, int(most), 64 + after + price) if most else M
        e = {(k, p): C.exam(m, "curated", v, p) for p in purses for k, v in panels().items()}
        print(json.dumps({"chain": sys.argv[1], "most": int(most), "after": after, "price": price, **{f"{k} {p:.0e}": round(found(x), 2) for (k, p), x in e.items()}}), flush=True)
