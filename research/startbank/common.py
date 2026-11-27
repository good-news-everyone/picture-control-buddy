"""Shared helpers: run match.Matcher.fit (the real objective and LM) from arbitrary start vectors."""
import os, sys
ROOT = os.environ.get("NP3_FIT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, ROOT)
import numpy as np
import match, fit as F, np3
NB, NG, NC, NX = F.NB, F.NG, F.NC, match.NX
DEFAULT = {n: match.start(n) for n in match.STARTS}
_orig_start, _orig_lm = match.start, F.lm


def profile_x(name):
    """x.npy of a finished profile: out/<name> or the fixture copy in data/profiles/<name>."""
    p = os.path.join(ROOT, "out", name, "x.npy")
    if not os.path.exists(p):
        p = os.path.join(ROOT, "data", "profiles", name, "x.npy")
    return match.full(np.load(p).astype(np.float64))


def fit_from(m, pts, x0, iters=30, engine=None):
    """One LM run of Matcher.fit from x0: (x, cost, accepted iterations)."""
    info = {}
    match.STARTS = {"s": {}}
    match.start = lambda n: x0.copy()
    def lm(fn, x, it, inf=None):
        r = (engine or _orig_lm)(fn, x, it, info)
        if inf is not None:
            inf.update(info)
        return r
    F.lm = lm
    try:
        x = m.fit(pts, iters, all_starts=True)
    finally:
        match.start, F.lm = _orig_start, _orig_lm
    return x, m.starts["s"], info.get("run", 0)


def objective(m, pts, x):
    return fit_from(m, pts, x, 0)[1]


def curve(x):
    return np.round(F.knots(x[NB + NG:NX]) * 255, 1)


def zones(x):
    return np.round(match.full(x)[NX + 1:NX + 4], 1)   # shadows, midtone, highlights


def pinned(x, h=2e-3):
    c = x[NB + NG + 1:NX]
    return [int(i) + 1 for i in np.flatnonzero(np.abs(c) < h)]
