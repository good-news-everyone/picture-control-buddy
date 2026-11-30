"""ADL research, step 7: the production model for the web editor -> web/model/adl.json.

    python3 research/adl/export.py [--loo]
Per level (Low 2, Normal 3, High 4, Extra high 7) a table of the log2 luma gain over (log2 Y, log2 B): Y — the luminance of
the linearized NX Off render (sRGB primaries), B — Y's log blurred with a Gaussian of sigma SIGMA x the long side. N x N
bins over [LO, 0] on both axes; the editor reads it bilinearly between bin centres, clamped at the edges, and multiplies
linear RGB by 2^gain (clipped to 1). Fitted on every frame with an NX Off render: the 11 shot with ADL Off (value 0 = as
shot = Off) and DSC_6132 / DSC_4918 (NX Off set by hand). --loo: leave-one-frame-out check of this exact lookup.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from curves import lin, luma, de, LEVELS, OUT
from local import base
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIGMA, LO, N, MINN = 0.03, -12.0, 24, 30
EDGES = np.linspace(LO, 0, N + 1)


def bins(v):
    return np.clip(np.floor((v - LO) / (-LO) * N).astype(int), 0, N - 1)


def fit(samples):
    """samples: [(x, b, g)] -> N x N table of mean gains; holes filled from the nearest filled bin of the row, then the
    nearest filled row; a 3 x 3 box over the filled table to calm single bins."""
    x = np.concatenate([s[0] for s in samples]); b = np.concatenate([s[1] for s in samples]); g = np.concatenate([s[2] for s in samples])
    k = bins(x) * N + bins(b)
    s = np.bincount(k, g, N * N); n = np.bincount(k, None, N * N)
    t = np.where(n > MINN, s / np.maximum(n, 1), np.nan).reshape(N, N)
    for i in range(N):
        ok = np.where(~np.isnan(t[i]))[0]
        if len(ok): t[i] = np.interp(np.arange(N), ok, t[i, ok])
    ok = np.where(~np.isnan(t[:, 0]))[0]
    for j in range(N): t[:, j] = np.interp(np.arange(N), ok, t[ok, j])
    p = np.pad(t, 1, mode="edge")
    return sum(p[1 + di:N + 1 + di, 1 + dj:N + 1 + dj] for di in (-1, 0, 1) for dj in (-1, 0, 1)) / 9


def lookup(t, x, b):
    """Bilinear between bin centres, clamped (what the shader does)."""
    u = np.clip((x - LO) / (-LO) * N - 0.5, 0, N - 1); v = np.clip((b - LO) / (-LO) * N - 0.5, 0, N - 1)
    i = np.minimum(u.astype(int), N - 2); j = np.minimum(v.astype(int), N - 2); fu = u - i; fv = v - j
    return (t[i, j] * (1 - fu) * (1 - fv) + t[i + 1, j] * fu * (1 - fv) + t[i, j + 1] * (1 - fu) * fv + t[i + 1, j + 1] * fu * fv)


def apply(l_off, t):
    x = np.log2(luma(l_off)); b = base(l_off, SIGMA)
    return np.clip(l_off * (2 ** lookup(t, x, b))[..., None], 0, 1)


def frames(z, man):
    out = []
    for k in z.files:
        if k.endswith("-ADL0") and man[k]["camera_adl"] == 0: out.append((k[:-5], k))
        if k.endswith("-SET-OFF"): out.append((k[:-8], k))
    return sorted(out)


def samples(z, frs, v, sub=2):
    res = {}
    for f, offk in frs:
        o = lin(z[offk])[::sub, ::sub]; t = lin(z[f"{f}-ADL{v}"])[::sub, ::sub]
        x = np.log2(luma(o)); b = base(o, SIGMA); lt = luma(t); k = (x > LO) & (lt < .98)
        res[f] = (x[k], b[k], np.log2(lt[k]) - x[k])
    return res


if __name__ == "__main__":
    z = np.load(os.path.join(OUT, "cache.npz"))
    man = {m["file"][:-4]: m for m in json.load(open(os.path.join(OUT, "manifest.json")))}
    frs = frames(z, man)
    print("frames:", " ".join(f for f, _ in frs))
    model = {"note": "research/adl/export.py; NX ADL over the Off render, see spec/ui-pages.md \"ADL preview\"",
             "sigma": SIGMA, "lo": LO, "n": N, "levels": {}}
    for v in LEVELS:
        smp = samples(z, frs, v)
        if "--loo" in sys.argv:
            r = []
            for f, offk in frs:
                t = fit([s for g, s in smp.items() if g != f])
                r.append(de(apply(lin(z[offk]), t), lin(z[f"{f}-ADL{v}"])))
            print(f"{LEVELS[v]:6s} LOO dE mean {np.mean(r):.2f}  max {np.max(r):.2f}")
        t = fit(list(smp.values()))
        model["levels"][str(v)] = [round(float(g), 4) for g in t.ravel()]
    path = os.path.join(HERE, "web", "model", "adl.json")
    json.dump(model, open(path, "w"), separators=(",", ":"))
    print("->", path, os.path.getsize(path), "bytes")
