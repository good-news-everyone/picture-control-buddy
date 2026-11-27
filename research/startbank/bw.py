"""Black and white point: original LM vs active-set LM, and the WHITE pin (k[-1] -> 1) relaxed.
usage: bw.py out.json preset(done|fp4) split [split ...]"""
import json, sys, time
from common import *
import lm_active, color as C
out, preset = sys.argv[1], sys.argv[2]
LOCAL = os.path.join(ROOT, "_local", "research", "startbank")
PAIRS = os.path.join(LOCAL, "pairs" if preset == "done" else "pairs_fp4")
FP4 = sorted(f[:-4] for f in os.listdir(os.path.join(LOCAL, "pairs_fp4")) if f.endswith(".npz"))
rng = np.random.default_rng(11)
SPLITS = {f"s{i}": sorted(rng.choice(FP4, 6, replace=False).tolist()) for i in range(3)}
VARIANTS = [("orig", None, 30.0), ("active", lm_active.lm, 30.0), ("active_w3", lm_active.lm, 3.0), ("active_w0", lm_active.lm, 0.0)]


def raw(n):
    d = np.load(os.path.join(PAIRS, n + ".npz"))
    return {"name": n, "x": d["x"].astype(np.float64).reshape(-1, 3), "t": d["y"].astype(np.float64).reshape(-1, 3), "ncc": float(d["ncc"])}


def parts(m, held, p):
    """Held-out dE: all, dark targets (L < 25), bright targets (L > 85)."""
    e, L = [], []
    for q in held:
        e.append(C.de2000(C.srgb_to_lab(m.predict(q, p, True)), q.ttlab)); L.append(q.ttlab[:, 0])
    e, L = np.concatenate(e), np.concatenate(L)
    return float(e.mean()), float(e[L < 25].mean()), float(e[L > 85].mean())


res = json.load(open(out)) if os.path.exists(out) else {}
for s in sys.argv[3:]:
    fit_names = SPLITS[s]
    m = match.Matcher()
    raws = [raw(n) for n in fit_names]
    freq = match.target_frequency([r["t"] for r in raws])
    pts = [m.pair(r, np.ones(3), freq) for r in raws]
    held = [m.pair(raw(n)) for n in FP4 if n not in fit_names]
    key = f"{preset}/{s}"
    res.setdefault(key, {"fit": fit_names})
    for name, eng, w in VARIANTS:
        if name in res[key]:
            continue
        F.WHITE = w
        t0 = time.time()
        x, cost, run = fit_from(m, pts, DEFAULT["zero"], 30, eng)
        F.WHITE = 30.0
        p = match.unpack(x)
        own = float(np.mean([m.score(q, p) for q in pts]))
        ho, hd, hb = parts(m, held, p)
        k = curve(x)
        res[key][name] = {"cost": cost, "run": run, "own": own, "held": ho, "held_dark": hd, "held_bright": hb,
                          "black": float(k[0]), "white": float(k[-1]), "x": x.tolist()}
        print(f"{key:9s} {name:10s} ({run:2d} it) own {own:.3f} held {ho:.3f} dark {hd:.3f} bright {hb:.3f} "
              f"black {k[0]:.1f} white {k[-1]:.1f} curve {k[:4].tolist()}..{k[-3:].tolist()} zones {zones(x).tolist()} {time.time()-t0:.0f}s", flush=True)
        json.dump(res, open(out, "w"))
