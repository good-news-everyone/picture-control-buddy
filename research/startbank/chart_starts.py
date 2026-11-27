"""Chart sheets (match.py --chart objective): LM from given starts with the original or the active-set engine.
usage: chart_starts.py patches.npz out.json zero,zones,fit4,... [orig|active]"""
import json, sys, time
from common import *
import lm_active, analyze as A, color as C
d = dict(np.load(os.path.expanduser(sys.argv[1])))
fit_mask, _ = match.chart_rows(d, None)
lab = C.srgb_to_lab(np.clip(d["target"], 0, 1))
w = A.rarity(A.frequency([lab[fit_mask]]), lab) * np.where(np.isin(d["group"], list(match.CHART_BOOST)), match.CHART_GROUP_W, 1.0)
m = match.Matcher()
pts = match.chart_points(m, d, fit_mask, w)
ENG = sys.argv[4] if len(sys.argv) > 4 else "active"
runs = [(a, ENG, 30) for a in sys.argv[3].split(",")]
res = {}
for n, eng, it in runs:
    x0 = DEFAULT[n] if n in DEFAULT else profile_x(n)
    t0 = time.time()
    x, cost, run = fit_from(m, pts, x0, it, lm_active.lm if eng == "active" else None)
    p = match.unpack(x)
    de = float(np.mean([m.score(q, p) for q in pts]))
    res[f"{n}/{eng}/{it}"] = {"cost": cost, "run": run, "dE": de, "x": x.tolist()}
    print(f"{n:18s} {eng} {it:3d}: {cost:6.2f} ({run:3d} it) dE {de:.2f} curve {curve(x)[:6].tolist()} zones {zones(x).tolist()} pinned {pinned(x)} {time.time()-t0:.0f}s", flush=True)
json.dump(res, open(sys.argv[2], "w"))
