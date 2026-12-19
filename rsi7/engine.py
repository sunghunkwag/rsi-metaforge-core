"""RSI-7: a search rule that searches for its own successor.

The interface is one for every problem: a black box ``f: R^d -> R`` (lower is better), an initial
guess and a typical scale. A *rule* proposes points (``ask``), is told their values (``tell``) and
keeps a mean it would recommend. A learned rule is a vector ``theta`` of ``P`` numbers; "find a
better theta" is itself a black box over ``R^P``, so a rule can be run on its own parameters. That
is the whole mechanism: ``meta_step(improver, theta, ...)`` runs any rule, hand-written or learned,
on the problem of improving ``theta``.

The numerical core is ``core/srs.c`` (compiled on first use with the system's C compiler).
"""
from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "core" / "srs.c"

LEARNED, SEPCMA, SNES, OPENAI, HILL, LEARNED2 = 0, 1, 2, 3, 4, 5
KIND_NAMES = {LEARNED: "learned", SEPCMA: "sep-CMA-ES", SNES: "SNES", OPENAI: "OpenAI-ES", HILL: "hill",
              LEARNED2: "learned, extended frame"}

FAMILY_NAMES = {
    0: "sphere", 1: "ellipsoid", 2: "rotated_ellipsoid", 3: "rosenbrock", 4: "rastrigin", 5: "ackley",
    6: "griewank", 7: "step_ellipsoid", 8: "noisy_ellipsoid", 9: "different_powers", 10: "sharp_ridge",
    20: "bent_cigar", 21: "discus", 22: "schaffer_f7", 23: "weierstrass", 24: "levy",
    25: "attractive_sector", 26: "gallagher", 27: "zakharov",
}
TRAIN_FAMILIES = (0, 1, 2, 3, 4, 5, 7, 8, 9)        # a rule is improved on these only
DEV_FAMILIES = (6, 10)                              # looked at during development
SEALED_ANALYTIC = (20, 21, 22, 23, 24, 25, 26, 27)  # read by registered tests only

_LIB = None


def _build() -> Path:
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()[:16]
    out_dir = Path(os.environ.get("RSI7_BUILD_DIR", HERE / "core" / "_build"))
    out_dir.mkdir(parents=True, exist_ok=True)
    so = out_dir / f"libsrs_{digest}.so"
    if not so.exists():
        tmp = out_dir / f"libsrs_{digest}.{os.getpid()}.tmp"
        cmd = ["gcc", "-O3", "-ffp-contract=off", "-fno-fast-math", "-fopenmp", "-shared", "-fPIC",
               "-o", str(tmp), str(SOURCE), "-lm"]
        subprocess.run(cmd, check=True)
        os.replace(tmp, so)
    return so


def lib():
    global _LIB
    if _LIB is not None:
        return _LIB
    L = ctypes.CDLL(str(_build()))
    dp = ctypes.POINTER(ctypes.c_double)
    ip = ctypes.POINTER(ctypes.c_int)
    up = ctypes.POINTER(ctypes.c_uint64)
    L.srs_init_noise.restype = None
    L.srs_num_params.restype = ctypes.c_int
    L.srs_num_params_ext.restype = ctypes.c_int
    L.srs_new.restype = ctypes.c_void_p
    L.srs_new.argtypes = [ctypes.c_int, dp, dp, ctypes.c_int, ctypes.c_int, ctypes.c_int, dp,
                          ctypes.c_double, ctypes.c_uint64]
    L.srs_free.argtypes = [ctypes.c_void_p]
    L.srs_ask.argtypes = [ctypes.c_void_p, dp]
    L.srs_tell.argtypes = [ctypes.c_void_p, dp]
    L.srs_mean.argtypes = [ctypes.c_void_p, dp]
    L.srs_get_sigma.argtypes = [ctypes.c_void_p, dp]
    L.srs_set_sigma.argtypes = [ctypes.c_void_p, dp]
    L.srs_reset_best.argtypes = [ctypes.c_void_p]
    L.srs_step.argtypes = [ctypes.c_void_p]
    L.srs_step.restype = ctypes.c_double
    L.srs_task_eval.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, dp, ctypes.c_int, dp,
                                ctypes.c_uint64]
    L.srs_task_optimum.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, dp]
    L.srs_task_f0.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64]
    L.srs_task_f0.restype = ctypes.c_double
    L.srs_run.restype = ctypes.c_double
    L.srs_run.argtypes = [ctypes.c_int, dp, dp, ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                          ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_uint64, dp]
    L.srs_eval_batch.restype = None
    L.srs_eval_batch.argtypes = [ctypes.c_int, dp, ctypes.c_int, ctypes.c_int, ip, ip, up, ip, ip, dp,
                                 up, ctypes.c_int, dp, ctypes.c_int]
    L.srs_init_noise()
    _LIB = L
    return L


def _dp(a):
    return a.ctypes.data_as(ctypes.POINTER(ctypes.c_double))


def num_params() -> int:
    return int(lib().srs_num_params())


def num_params_ext() -> int:
    return int(lib().srs_num_params_ext())


def kind_of(theta) -> int:
    """The frame a learned rule's numbers belong to, by their count."""
    n = int(np.asarray(theta).shape[-1])
    if n == num_params():
        return LEARNED
    if n == num_params_ext():
        return LEARNED2
    raise ValueError(f"a learned rule has {num_params()} or {num_params_ext()} numbers, not {n}")


def extend(theta) -> np.ndarray:
    """A rule of the first frame written in the extended frame: the two new numbers start at 0,
    which gives the path direction a gain of 1 whatever the path's length (rsi7/PLAN_S1.md)."""
    theta = np.asarray(theta, dtype=np.float64)
    assert theta.shape == (num_params(),)
    return np.concatenate([theta, np.zeros(num_params_ext() - num_params())])


NH, NFW, NFL = 8, 3, 13


@dataclass(frozen=True)
class Rule:
    """A search rule: its kind and its numbers (theta for a learned rule, 8 settings otherwise)."""
    kind: int
    params: np.ndarray

    @staticmethod
    def learned(theta) -> "Rule":
        theta = np.ascontiguousarray(theta, dtype=np.float64)
        return Rule(kind_of(theta), theta)

    @staticmethod
    def hand(kind: int, *hp: float) -> "Rule":
        v = np.zeros(8, dtype=np.float64)
        v[:len(hp)] = hp
        return Rule(kind, v)

    def name(self) -> str:
        if self.kind in (LEARNED, LEARNED2):
            return "learned:" + digest(self.params)
        hp = ",".join(f"{x:g}" for x in self.params[:3])
        return f"{KIND_NAMES[self.kind]}({hp})"


def digest(theta) -> str:
    return hashlib.sha256(np.ascontiguousarray(theta, dtype=np.float64).tobytes()).hexdigest()[:16]


def theta_init(seed: int = 0) -> np.ndarray:
    """The hand-designed starting rule, written in the learned rule's own parameters.

    Recombination: weights fall smoothly with the rank, about half of the population counts (the
    form of the "discovered evolution strategy" of Lange et al. 2023). Step sizes: the mean moves
    0.9 of the way to the weighted mean of the samples and every coordinate's sigma 0.1 of the way
    to their weighted spread, the same for every coordinate and at every time. The connections the
    design does not use start at small random values, so that a search can recruit them.
    """
    rng = np.random.default_rng(1000 + seed)
    P = num_params()
    th = np.zeros(P)
    W1 = rng.normal(0.0, 0.1, size=(NH, NFW))
    b1 = np.zeros(NH)
    W2 = np.zeros(NH)
    W1[0] = (0.0, 8.0, 0.0)          # hidden unit 0 looks at the centred rank only
    W2[0] = -12.0
    V1 = rng.normal(0.0, 0.1, size=(NH, NFL))
    c1 = np.zeros(NH)
    V2 = np.zeros((2, NH))
    c2 = np.array([np.log(0.9 / 0.1), np.log(0.1 / 0.9)])
    th[:] = np.concatenate([W1.ravel(), b1, W2, [0.0], V1.ravel(), c1, V2.ravel(), c2])
    return th


def theta_blank(seed: int, scale: float = 0.5) -> np.ndarray:
    """A blank-slate rule: every one of its numbers drawn at random. Nothing in it is designed; it
    is not expected to optimize anything."""
    return np.random.default_rng([20261219, 77, int(seed)]).normal(0.0, scale, size=num_params())


@dataclass
class Tasks:
    """A batch of analytic problems with the population, horizon, scale and seed of each run."""
    fam: np.ndarray
    dim: np.ndarray
    tseed: np.ndarray
    N: np.ndarray
    T: np.ndarray
    s0: np.ndarray
    rseed: np.ndarray

    def __len__(self) -> int:
        return int(self.fam.shape[0])

    def subset(self, mask) -> "Tasks":
        return Tasks(*(np.ascontiguousarray(getattr(self, k)[mask]) for k in
                       ("fam", "dim", "tseed", "N", "T", "s0", "rseed")))


DIMS = (2, 3, 5, 8, 10, 16, 24, 32, 64, 128)
POPS = (8, 16, 32)
HORIZONS = (20, 50)


def draw_tasks(seed: int, families, per_family: int, dims=DIMS, pops=POPS, horizons=HORIZONS,
               s0_range=(0.3, 3.0)) -> Tasks:
    """``per_family`` problems of every family, each with its own dimension, population, horizon
    and starting scale. Everything follows from ``seed``."""
    rng = np.random.default_rng([20261219, int(seed)])
    fam, dim, tseed, N, T, s0, rseed = [], [], [], [], [], [], []
    for f in families:
        for _ in range(per_family):
            fam.append(f)
            d = int(rng.choice(dims))
            if f in (3, 22) and d < 2:
                d = 2
            dim.append(d)
            tseed.append(int(rng.integers(1, 2**62)))
            N.append(int(rng.choice(pops)))
            T.append(int(rng.choice(horizons)))
            s0.append(float(np.exp(rng.uniform(np.log(s0_range[0]), np.log(s0_range[1])))))
            rseed.append(int(rng.integers(1, 2**62)))
    return Tasks(np.array(fam, dtype=np.int32), np.array(dim, dtype=np.int32),
                 np.array(tseed, dtype=np.uint64), np.array(N, dtype=np.int32),
                 np.array(T, dtype=np.int32), np.array(s0, dtype=np.float64),
                 np.array(rseed, dtype=np.uint64))


def eval_batch(kind: int, params, tasks: Tasks, threads: int = 0) -> np.ndarray:
    """Scores of K rules of one kind on the batch: ``out[k, b] = log10(f(mean)/f(x0))``, lower is
    better, in [-12, 2]."""
    params = np.ascontiguousarray(np.atleast_2d(params), dtype=np.float64)
    K, P = params.shape
    B = len(tasks)
    out = np.empty((K, B), dtype=np.float64)
    ip = ctypes.POINTER(ctypes.c_int)
    up = ctypes.POINTER(ctypes.c_uint64)
    lib().srs_eval_batch(kind, _dp(params), K, P, tasks.fam.ctypes.data_as(ip),
                         tasks.dim.ctypes.data_as(ip), tasks.tseed.ctypes.data_as(up),
                         tasks.N.ctypes.data_as(ip), tasks.T.ctypes.data_as(ip), _dp(tasks.s0),
                         tasks.rseed.ctypes.data_as(up), B, _dp(out),
                         threads or int(os.environ.get("RSI7_THREADS", "2")))
    return out


def scores(rule: Rule, tasks: Tasks) -> np.ndarray:
    return eval_batch(rule.kind, rule.params[None, :], tasks)[0]


class Search:
    """A rule run step by step on any black box: ``X = ask()``, then ``tell(values)``."""

    def __init__(self, rule: Rule, d: int, N: int, T: int, x0=None, sigma0: float = 1.0, seed: int = 1):
        self.rule, self.d, self.N, self.T = rule, int(d), int(N), int(T)
        self._params = np.ascontiguousarray(rule.params, dtype=np.float64)   # kept alive for C
        x0a = None if x0 is None else np.ascontiguousarray(x0, dtype=np.float64)
        null = ctypes.POINTER(ctypes.c_double)()
        learned = rule.kind in (LEARNED, LEARNED2)
        theta = _dp(self._params) if learned else null
        hp = null if learned else _dp(self._params)
        self._s = lib().srs_new(rule.kind, theta, hp, self.d, self.N, self.T,
                                null if x0a is None else _dp(x0a), float(sigma0),
                                ctypes.c_uint64(int(seed) & (2**64 - 1)))
        self._X = np.empty((self.N, self.d), dtype=np.float64)

    def ask(self) -> np.ndarray:
        lib().srs_ask(self._s, _dp(self._X))
        return self._X.copy()

    def tell(self, f) -> None:
        f = np.ascontiguousarray(f, dtype=np.float64)
        assert f.shape == (self.N,)
        lib().srs_tell(self._s, _dp(f))

    def mean(self) -> np.ndarray:
        out = np.empty(self.d, dtype=np.float64)
        lib().srs_mean(self._s, _dp(out))
        return out

    def step_size(self) -> float:
        return float(lib().srs_step(self._s))

    def sigma(self) -> np.ndarray:
        out = np.empty(self.d, dtype=np.float64)
        lib().srs_get_sigma(self._s, _dp(out))
        return out

    def set_sigma(self, sig) -> None:
        sig = np.ascontiguousarray(sig, dtype=np.float64)
        assert sig.shape == (self.d,) and np.all(sig > 0)
        lib().srs_set_sigma(self._s, _dp(sig))

    def reset_best(self) -> None:
        lib().srs_reset_best(self._s)

    def replace_rule(self, theta) -> None:
        """Hand the running search to another learned rule: the mean, the step sizes and the
        paths stay, the rule that reads them changes."""
        assert self.rule.kind in (LEARNED, LEARNED2)
        self._params[:] = np.asarray(theta, dtype=np.float64)

    def __del__(self):
        s, self._s = getattr(self, "_s", None), None
        if s:
            lib().srs_free(s)


def task_optimum(fam: int, d: int, tseed: int) -> np.ndarray:
    out = np.empty(int(d), dtype=np.float64)
    lib().srs_task_optimum(int(fam), int(d), ctypes.c_uint64(int(tseed)), _dp(out))
    return out


def task_f0(fam: int, d: int, tseed: int) -> float:
    return float(lib().srs_task_f0(int(fam), int(d), ctypes.c_uint64(int(tseed))))


def run_curve(rule: Rule, fam: int, d: int, tseed: int, N: int, T: int, sigma0: float, rseed: int) -> np.ndarray:
    """The score after every generation of one run on one analytic problem."""
    curve = np.empty(int(T), dtype=np.float64)
    null = ctypes.POINTER(ctypes.c_double)()
    p = np.ascontiguousarray(rule.params, dtype=np.float64)
    learned = rule.kind in (LEARNED, LEARNED2)
    lib().srs_run(rule.kind, _dp(p) if learned else null, null if learned else _dp(p),
                  int(fam), int(d), ctypes.c_uint64(int(tseed)), int(N), int(T), float(sigma0),
                  ctypes.c_uint64(int(rseed)), _dp(curve))
    return curve


def task_values(fam: int, d: int, tseed: int, X, noise_seed: int = 0) -> np.ndarray:
    X = np.ascontiguousarray(np.atleast_2d(X), dtype=np.float64)
    out = np.empty(X.shape[0], dtype=np.float64)
    lib().srs_task_eval(int(fam), int(d), ctypes.c_uint64(int(tseed)), _dp(X), X.shape[0], _dp(out),
                        ctypes.c_uint64(int(noise_seed)))
    return out


# How far apart two standard hand-written rules lie on a family: the median over 400 problems of
# |score of separable CMA-ES - score of SNES| (log10 units; rsi7/results/calibration.json, seed 777).
# It is the scale on which a difference on one problem counts as "one unit" in the objective a
# meta-step optimizes and in every paired reading. Set once, before any learned rule was run on
# anything, and not changed afterwards. The sealed families (20 and up) have no entry: their
# scale is computed by the same formula, from the same two hand-written rules, on the problems
# of the reading itself (``scale_from_hand_rules``).
FAMILY_SCALE = {0: 0.65, 1: 0.47, 2: 0.27, 3: 0.20, 4: 0.12, 5: 0.33, 7: 0.46, 8: 0.28, 9: 0.70,
                6: 0.12, 10: 0.24}


def scale_from_hand_rules(tasks: Tasks) -> dict:
    """The calibration formula on a batch: per family, the median of |sep-CMA-ES - SNES|."""
    a = scores(Rule.hand(SEPCMA), tasks)
    b = scores(Rule.hand(SNES), tasks)
    out = {}
    for f in sorted(set(int(x) for x in tasks.fam)):
        m = tasks.fam == f
        out[f] = max(0.05, float(np.median(np.abs(a[m] - b[m]))))
    return out


def task_scale(tasks: Tasks, scale: dict | None = None) -> np.ndarray:
    table = FAMILY_SCALE if scale is None else scale
    return np.array([table[int(f)] for f in tasks.fam])


def utility(S: np.ndarray, incumbent: np.ndarray, tasks: Tasks, scale: dict | None = None) -> np.ndarray:
    """The objective of a meta-step, lower is better: the mean over the batch of the candidate's
    score minus the incumbent's on the same problem and seed, in units of the family's scale and
    squashed, so that no single problem or family decides."""
    return np.tanh((S - incumbent[None, :]) / task_scale(tasks, scale)[None, :]).mean(axis=1)


def meta_step(improver: Rule, theta_start, tasks, n_meta: int, t_meta: int, sigma0: float,
              seed: int, checkpoints: list | None = None, every: int = 0, elite: int = 0,
              select: Tasks | None = None):
    """One search for a successor of ``theta_start``: ``improver`` (any rule) proposes ``n_meta``
    parameter vectors a generation for ``t_meta`` generations; each is scored against
    ``theta_start`` on the same problems and seeds. ``tasks`` is one batch for the whole search, or
    a function ``generation -> batch`` that draws fresh problems every generation (the search then
    cannot fit one batch). Returns the improver's recommended mean and a trace. The cost is
    ``(n_meta + 1) * t_meta`` evaluations of a rule on a batch, whatever the improver. With
    ``every`` > 0 the mean after every ``every`` generations is appended to ``checkpoints``.

    With ``elite`` > 0 (the second chance of ``rsi7/PLAN_S2.md``) the step does not have to
    recommend the improver's mean: the ``elite`` candidates that scored best during the search and
    the mean are scored once more against ``theta_start`` on the batch ``select``, and the best of
    them is recommended. A search that drifts the wrong way then still hands on the best thing it
    saw. The extra cost is ``elite + 2`` evaluations on ``select``, whatever the improver."""
    theta_start = np.ascontiguousarray(theta_start, dtype=np.float64)
    kind = kind_of(theta_start)
    fixed = None if callable(tasks) else tasks
    inc = None if fixed is None else eval_batch(kind, theta_start[None, :], fixed)[0]
    s = Search(improver, d=theta_start.shape[0], N=n_meta, T=t_meta, x0=theta_start, sigma0=sigma0,
               seed=seed)
    trace, best = [], []                     # best: the elite candidates seen, as (value, point)
    for g in range(t_meta):
        X = s.ask()
        if fixed is None:
            batch = tasks(g)
            S = eval_batch(kind, np.vstack([theta_start[None, :], X]), batch)
            f = utility(S[1:], S[0], batch)
        else:
            f = utility(eval_batch(kind, X, fixed), inc, fixed)
        s.tell(f)
        trace.append([float(f.min()), float(np.median(f)), s.step_size()])
        if elite:
            best.extend((float(f[i]), X[i].copy()) for i in np.argsort(f)[:elite])
            best = sorted(best, key=lambda p: p[0])[:elite]
        if every and checkpoints is not None and (g + 1) % every == 0:
            checkpoints.append((g + 1, s.mean()))
    if not elite:
        return s.mean(), trace
    cands = np.vstack([s.mean()[None, :]] + [x[None, :] for _, x in best])
    S = eval_batch(kind, np.vstack([theta_start[None, :], cands]), select)
    u = utility(S[1:], S[0], select)
    pick = int(np.argmin(u))
    trace.append([float(u[pick]), float(u[0]), float(pick)])     # the chosen one, the mean, which
    return cands[pick], trace
