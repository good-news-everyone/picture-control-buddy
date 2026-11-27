"""LM with the curve (black level and increments) as non-negative variables, active set at the bound:
the curve entries are kept >= 0 (|c| folded once at the start), the jacobian column of an entry at
(or within one step of) zero is a forward difference, and an entry at zero whose gradient pushes it
below zero is frozen for that iteration (left out of the solve) instead of being clipped after it."""
import numpy as np
import fit as F
NB, NG, NC = F.NB, F.NG, F.NC


def lm(fn, x, iters=60, info=None):
    lam, run = 1e-2, 0
    x = x.copy()
    cs = np.arange(NB + NG, NB + NG + NC)
    x[cs] = np.abs(x[cs])
    r = fn(x)
    cost = r @ r
    steps = np.r_[np.full(NB + NG, 1.0), np.full(NC, 2e-3), np.full(len(x) - NB - NG - NC, 1.0)]
    for _ in range(iters):
        J = np.empty((len(r), len(x)))
        for i in range(len(x)):
            e = np.zeros(len(x))
            e[i] = steps[i]
            if NB + NG <= i < NB + NG + NC and x[i] < steps[i]:
                J[:, i] = (fn(x + e) - r) / steps[i]
            else:
                J[:, i] = (fn(x + e) - fn(x - e)) / (2 * steps[i])
        A, g = J.T @ J, J.T @ r
        free = np.ones(len(x), bool)
        free[cs] = ~((x[cs] <= 0) & (g[cs] > 0))       # at the bound and the descent direction points below it
        Af, gf = A[np.ix_(free, free)], g[free]
        for _ in range(12):
            d = np.zeros(len(x))
            d[free] = np.linalg.solve(Af + lam * np.diag(np.maximum(np.diag(Af), 1e-4 * np.diag(Af).max())), -gf)
            y = x + d
            y[:NB] = np.clip(y[:NB], -F.LIMIT, F.LIMIT)
            n = np.hypot(y[NB:NB + NG:2], y[NB + 1:NB + NG:2])
            s = np.minimum(1, F.LIMIT / np.maximum(n, 1e-9))
            y[NB:NB + NG:2] *= s
            y[NB + 1:NB + NG:2] *= s
            y[cs] = np.maximum(y[cs], 0)
            r2 = fn(y)
            if r2 @ r2 < cost:
                x, r, cost = y, r2, r2 @ r2
                lam = max(lam / 3, 1e-6)
                run += 1
                break
            lam *= 3
        else:
            break
    if info is not None:
        info["run"] = run
    return x, cost
