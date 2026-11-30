"""SA photo pairs: does a fit from finished profiles beat the default starts? Cost and held-out dE (model prediction).
usage: sa_bank.py out.json set_name [set_name ...]"""
import json, sys, time
from common import *
import lm_active
PAIRS = os.environ.get("SA_PAIRS", os.path.join(ROOT, "_local", "research", "startbank", "pairs"))   # prep.py output
ALL = sorted(f[:-4] for f in os.listdir(PAIRS) if f.endswith(".npz"))
SPLIT_T = ["DSC_5928", "DSC_5958", "DSC_5988", "DSC_6001", "DSC_6044", "DSC_6154", "DSC_6397", "DSC_6427", "DSC_6454",
           "DSC_6485", "DSC_6587", "DSC_6943", "DSC_6973", "DSC_6976", "DSC_7026", "DSC_7979", "DSC_8152"]
rng = np.random.default_rng(7)
SETS = {"user6": ["DSC_6015", "DSC_6151", "DSC_6397", "DSC_6423", "DSC_6973", "DSC_7026"],
        "user4": ["DSC_6015", "DSC_6423", "DSC_6973", "DSC_7026"],
        "T17": SPLIT_T}
for k, n in (("r4a", 4), ("r4b", 4), ("r6a", 6), ("r6b", 6), ("r10", 10)):
    SETS[k] = sorted(rng.choice(ALL, n, replace=False).tolist())
BANK = ["x100v_cc_chart_r2", "fit4", "portra400_r2", "fuji160_r2", "lr_test_p0.5_all", "nekit"]
if os.environ.get("BANK"):
    BANK = os.environ["BANK"].split(",")


def raw(n):
    d = np.load(os.path.join(PAIRS, n + ".npz"))
    return {"name": n, "x": d["x"].astype(np.float64).reshape(-1, 3), "t": d["y"].astype(np.float64).reshape(-1, 3), "ncc": float(d["ncc"])}


if __name__ == "__main__":
    out = sys.argv[1]
    res = json.load(open(out)) if os.path.exists(out) else {}
    for s in sys.argv[2:]:
        fit_names = SETS[s]
        held_names = [n for n in ALL if n not in fit_names]
        m = match.Matcher()
        raws = [raw(n) for n in fit_names]
        freq = match.target_frequency([r["t"] for r in raws])
        pts = [m.pair(r, np.ones(3), freq) for r in raws]
        held = [m.pair(raw(n)) for n in held_names]
        res.setdefault(s, {"fit": fit_names})
        starts = [("zero", DEFAULT["zero"], 30, None), ("zones", DEFAULT["zones"], 30, None),
                  ("zero/active", DEFAULT["zero"], 30, lm_active.lm)] + ([] if os.environ.get("NO100") else [("zero_100", DEFAULT["zero"], 100, None)]) + \
                 [(b, profile_x(b), 30, None) for b in BANK]
        for name, x0, it, eng in starts:
            if name in res[s]:
                continue
            t0 = time.time()
            x, cost, run = fit_from(m, pts, x0, it, eng)
            p = match.unpack(x)
            own = float(np.mean([m.score(q, p) for q in pts]))
            ho = float(np.mean([m.score(q, p) for q in held]))
            res[s][name] = {"cost": cost, "run": run, "own": own, "held": ho, "x": x.tolist()}
            print(f"{s:6s} {name:18s} cost {cost:.5f} ({run:3d} it) own {own:.3f} held {ho:.3f} curve {curve(x)[:5].tolist()} "
                  f"zones {zones(x).tolist()} {time.time() - t0:.0f}s", flush=True)
            json.dump(res, open(out, "w"))
