"""ADL research, step 4: what is left after the local model (sigma 3%): signed dL / dC / |dh| by luma band, camera-Off frames, in-sample."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from curves import lin, luma, LEVELS, OUT
from local import base, fit2d, apply2d
import color
S = 0.03
z = np.load(os.path.join(OUT, "cache.npz"))
man = {m["file"][:-4]: m for m in json.load(open(os.path.join(OUT, "manifest.json")))}
off = sorted({k.split("-ADL")[0] for k in z.files if "-ADL" in k and man[k.split("-ADL")[0] + "-ADL0"]["camera_adl"] == 0})
tables = {}
for v in (3, 7):
    xs, bs, gs = [], [], []
    for f in off:
        o = lin(z[f + "-ADL0"])[::2, ::2]; t = lin(z[f"{f}-ADL{v}"])[::2, ::2]
        x = np.log2(luma(o)); b = base(o, S); lt = luma(t); k = (x > -12) & (lt < .98)
        xs.append(x[k]); bs.append(b[k]); gs.append(np.log2(lt[k]) - x[k])
    tab = fit2d(np.concatenate(xs), np.concatenate(bs), np.concatenate(gs))
    acc = []
    for f in off:
        o = lin(z[f + "-ADL0"]); t = lin(z[f"{f}-ADL{v}"]); p = apply2d(o, tab, S)
        lp = color.srgb_to_lab(color.linear_to_srgb(p)); lt = color.srgb_to_lab(color.linear_to_srgb(t)); lo = color.srgb_to_lab(color.linear_to_srgb(o))
        acc.append((lp, lt, lo))
    lp = np.concatenate([a[0].reshape(-1, 3) for a in acc]); lt = np.concatenate([a[1].reshape(-1, 3) for a in acc]); lo = np.concatenate([a[2].reshape(-1, 3) for a in acc])
    C = lambda l: np.hypot(l[:, 1], l[:, 2])
    print(f"{LEVELS[v]}: NX vs Off  dC mean {np.mean(C(lt) - C(lo)):+.2f}   model vs NX: dL {np.mean(lp[:, 0] - lt[:, 0]):+.2f}  dC {np.mean(C(lp) - C(lt)):+.2f}")
    for lo_, hi_ in ((0, 20), (20, 40), (40, 60), (60, 80), (80, 101)):
        m = (lt[:, 0] >= lo_) & (lt[:, 0] < hi_)
        print(f"   L {lo_:3d}-{hi_:3d} share {m.mean():.2f}: dL {np.mean(lp[m, 0] - lt[m, 0]):+.2f} rms {np.sqrt(np.mean((lp[m, 0] - lt[m, 0]) ** 2)):.2f}  dC {np.mean(C(lp[m]) - C(lt[m])):+.2f}  (NX dC vs Off {np.mean(C(lt[m]) - C(lo[m])):+.2f})")
