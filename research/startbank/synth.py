"""usage: synth.py black white (0..255, e.g. 12 235)
Synthetic recoverability: targets = the model's render of a true profile with a lifted black (and a lowered
white), from SA neutrals; fit orig vs active LM (and WHITE relaxed). Does the fit recover the ends?"""
import json, sys, time
sys.argv, args = sys.argv[:1], sys.argv[1:]
import sa_starts as S
from common import *
import lm_active, color as C, profile_model as P
black, white = float(args[0]) / 255, float(args[1]) / 255
fit_names, held_names = S.SETS["r6a"], ["DSC_5928", "DSC_6015", "DSC_6151", "DSC_6397", "DSC_7026", "DSC_9044"]
m = match.Matcher()

x_true = np.array(json.load(open(os.path.join(ROOT, "_local", "research", "startbank", "sa_b.json")))["r6a"]["zero"]["x"])       # a realistic SA solution
c = x_true[NB + NG:NX].copy()
c = np.abs(c); c[0] = black
c[1:] *= (white - black) / c[1:].sum()                                       # rescale to end at white
x_true[NB + NG:NX] = c
p_true = match.unpack(x_true)


def pairs(names):
    out = []
    for n in names:
        r = S.raw(n)
        b = m.dev(r["x"])
        r["t"] = np.clip(P.Pixels(m.model, b)(p_true), 0, 1)                  # synthetic target
        out.append(r)
    return out


raws = pairs(fit_names)
freq = match.target_frequency([r["t"] for r in raws])
pts = [m.pair(r, np.ones(3), freq) for r in raws]
held = [m.pair(r) for r in pairs(held_names)]
print("true curve", curve(x_true)[:4].tolist(), "..", curve(x_true)[-2:].tolist(), flush=True)
for name, eng, w in (("orig", None, 30.0), ("active", lm_active.lm, 30.0), ("active_w0", lm_active.lm, 0.0)):
    F.WHITE = w
    t0 = time.time()
    x, cost, run = fit_from(m, pts, DEFAULT["zero"], 30, eng)
    F.WHITE = 30.0
    p = match.unpack(x)
    e = np.concatenate([C.de2000(C.srgb_to_lab(m.predict(q, p, True)), q.ttlab) for q in held])
    L = np.concatenate([q.ttlab[:, 0] for q in held])
    print(f"{name:10s} ({run:2d} it) held {e.mean():.3f} dark {e[L < 25].mean():.3f} bright {e[L > 85].mean():.3f} "
          f"curve {curve(x)[:4].tolist()}..{curve(x)[-2:].tolist()} zones {zones(x).tolist()} {time.time()-t0:.0f}s", flush=True)
