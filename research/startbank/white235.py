"""White point on the whites-235 export (LR curve output white 235) and the SA preset (output 250):
pinned to 1 (WHITE 30, the shipped fit), free (WHITE 0), and pinned to the white measured on the fit
frames (median target where the neutral development is white in all channels), with the guard
"at least 2 fit frames with >= 20 such pixels, frame medians within 10/255" (else the pin to 1).
usage: white235.py out.json preset(w235|done) set [set ...]"""
import json, sys, time
sys.argv, args = sys.argv[:1], sys.argv[1:]
import sa_starts as S
from common import *
import color as C
out, preset = args[0], args[1]
PAIRS = os.path.join(ROOT, "_local", "research", "startbank", {"w235": "pairs_w235", "done": "pairs"}[preset])
S.SETS.update({"wA": ["DSC_5928", "DSC_6001", "DSC_6154", "DSC_6454", "DSC_6979", "DSC_7346"],   # 3 with white
               "wB": ["DSC_6000", "DSC_6427", "DSC_6501", "DSC_6692"],                            # all with white
               "wC": ["DSC_5973", "DSC_6015", "DSC_6262", "DSC_6972", "DSC_8100", "DSC_9044"]})   # 2 with white
NEAR, MIN_PX, SPREAD = 0.95, 20, 10 / 255


def raw(n):
    d = np.load(os.path.join(PAIRS, n + ".npz"))
    return {"name": n, "x": d["x"].astype(np.float64).reshape(-1, 3), "t": d["y"].astype(np.float64).reshape(-1, 3), "ncc": float(d["ncc"])}


def white_estimate(m, raws):
    meds = []
    for r in raws:
        b = m.dev(r["x"])
        w = b.min(1) >= NEAR
        if w.sum() >= MIN_PX:
            meds.append(float(np.median(r["t"][w].mean(1))))
    ok = len(meds) >= 2 and max(meds) - min(meds) <= SPREAD
    return (float(np.median(meds)) if ok else None), meds


def fit_w(m, pairs, iters, wt, wv):
    """Matcher.fit's objective from the zero start with the white term wt * (k[-1] - wv)."""
    def fn(x):
        p = match.unpack(x)
        r = [match.robust(C.weighted(q.W, C.srgb_to_lab(q.px(p)) - q.tlab), q.sm).ravel() / np.sqrt(len(q.b) * len(pairs)) for q in pairs]
        r += [(100 * np.where(q.cmask, np.minimum(q.cpx(p) - q.ct, 0), q.cpx(p) - q.ct)).ravel() / np.sqrt(len(q.b) * len(pairs))
              for q in pairs if q.cpx is not None]
        k = match.knots(x)
        b = x[:F.NB].reshape(8, 3)
        return np.r_[np.concatenate(r), F.SMOOTH * 100 * np.diff(k, 2) * F.BEND, F.RIDGE * x[:F.NB + F.NG],
                     match.RING * (b - np.roll(b, 1, 0)).ravel(), wt * (k[-1] - wv), match.extra_penalty(x)]
    return F.lm(fn, match.start("zero"), iters)


res = json.load(open(out)) if os.path.exists(out) else {}
for s in args[2:]:
    fit_names = S.SETS[s]
    m = match.Matcher()
    raws = [raw(n) for n in fit_names]
    west, meds = white_estimate(m, raws)
    freq = match.target_frequency([r["t"] for r in raws])
    pts = [m.pair(r, np.ones(3), freq) for r in raws]
    held = [m.pair(raw(n)) for n in S.ALL if n not in fit_names]
    key = f"{preset}/{s}"
    res.setdefault(key, {"fit": fit_names, "white_est": west, "frame_whites": meds})
    print(f"{key}: frame whites {[round(v * 255) for v in meds]} -> guarded estimate {None if west is None else round(west * 255, 1)}", flush=True)
    variants = [("pin1", 30.0, 1.0), ("free", 0.0, 1.0)] + ([("pin_est", 30.0, west)] if west is not None else [])
    for name, wt, wv in variants:
        if name in res[key]:
            continue
        t0 = time.time()
        x, cost = fit_w(m, pts, 30, wt, wv)
        p = match.unpack(x)
        e = np.concatenate([C.de2000(C.srgb_to_lab(m.predict(q, p, True)), q.ttlab) for q in held])
        L = np.concatenate([q.ttlab[:, 0] for q in held])
        k = curve(x)
        res[key][name] = {"held": float(e.mean()), "bright": float(e[L > 85].mean()), "dark": float(e[L < 25].mean()),
                          "white": float(k[-1]), "x": x.tolist()}
        print(f"  {name:8s} held {e.mean():.3f} bright {e[L > 85].mean():.3f} dark {e[L < 25].mean():.3f} white {k[-1]:.1f} "
              f"top {k[-4:].tolist()} zones {zones(x).tolist()} {time.time() - t0:.0f}s", flush=True)
        json.dump(res, open(out, "w"))
