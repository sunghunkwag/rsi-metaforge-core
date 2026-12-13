# Continuing both optimizers on annual histories

**2026-12-14.** After the G23 and G24 stalls, both G24 optimizers
admitted new updates at G25 and G26. Across both streams the guard
admitted **6 of 16** proposals. The final four generations stalled in
both. This is a source-only continuation. The last cross-domain
measurements remain the [G24 results](../momentum_transfer/).

| Stream | Admitted | Rejected | Initial retention loss | Final retention loss | Update CPU seconds |
|---|---|---|---:|---:|---:|
| A | 25, 26, 27 | 28–32 | .075416 | .075278 | .391 |
| B | 25, 26, 28 | 27, 29–32 | .071298 | .070729 | .328 |

Every proposal reduced the loss on its own fresh annual validation
block. Ten of them increased loss on the original quarterly retention
block. Rejecting all ten kept the earlier coefficients and outer
velocity. At G32, for instance, the A proposal reduced annual loss from
.057447 to .056923 but raised quarterly loss from .075278 to .075536.
The current obstacle is the conflict between these two objectives.
The repeated retention block is used to make decisions and cannot
serve as an independent test.

The [plan](PLAN.md) and [runner](../../experiments/annual_momentum.py)
were fixed at 77dc3da. Shorter rows use the original 12-lag objective,
without padding or reading future labels. Each proposal used 64 new
annual histories for training and another 64 for validation. The
gate and optimizer were unchanged. The timings cover session updates
including verification and exclude input preparation and disk I/O.
They do not compare the speed of different methods.

## Restart check

The [G28 file](g28.json) was written by the first process. The second
resumed from it and saved [G32](g32.json). The
[replay](../../experiments/audit_annual_momentum.py) ran G25 through
G32 without that disk boundary. All 16 proposals, admission decisions
and state digests agreed exactly. Each G32 checkpoint tracks 4,160
used IDs, including rejected cases. There are 8,320 distinct IDs in all.
No classification or allocation data were scored during this check.

Run from the repository root with single-threaded BLAS and OpenMP.

```sh
python -m rsi6.experiments.audit_annual_momentum
python -m unittest rsi6.tests.test_annual_momentum
```

To use a G32 session with a new objective, choose the stream in advance.
The [G24 API](../momentum_transfer/#continue-on-another-task) accepts
the same format. For further meta-updates load the matching guard with
`annual_momentum.load()[2][panel]` and supply new disjoint blocks. Keep
stable IDs and count rejected cases when saving the next generation.

```python
import json
from pathlib import Path
import numpy as np
from rsi6.learner import momentum_session

panel = "A"
path = Path("rsi6/results/annual_momentum/g32.json")
record = json.loads(path.read_bytes())["sessions"][panel]
x = momentum_session.solve(record, np.zeros(2),
    lambda w: np.array([2*w[0] - 1, 5*w[1] + 3]), scale=5., steps=12)
```

The eight-block runner stops at G32. It refuses to recycle exhausted
data. The archived sessions can still be used independently of that runner.
