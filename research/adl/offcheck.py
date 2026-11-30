"""ADL research, step 6: hypothesis "sidecar 0 = as shot, 1 = Off". On the two frames shot with ADL on, the NX Off set by
hand (SET-OFF, written as value 1) is the base: the camera-Off local tables (sigma 3%) predict each level from it."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from curves import lin, luma, de, LEVELS, OUT
from local import base, fit2d, apply2d
S = 0.03
z = np.load(os.path.join(OUT, "cache.npz"))
man = {m["file"][:-4]: m for m in json.load(open(os.path.join(OUT, "manifest.json")))}
off = sorted({k.split("-ADL")[0] for k in z.files if "-ADL" in k and man[k.split("-ADL")[0] + "-ADL0"]["camera_adl"] == 0})
for v in LEVELS:
    xs, bs, gs = [], [], []
    for f in off:
        o = lin(z[f + "-ADL0"])[::2, ::2]; t = lin(z[f"{f}-ADL{v}"])[::2, ::2]
        x = np.log2(luma(o)); b = base(o, S); lt = luma(t); k = (x > -12) & (lt < .98)
        xs.append(x[k]); bs.append(b[k]); gs.append(np.log2(lt[k]) - x[k])
    tab = fit2d(np.concatenate(xs), np.concatenate(bs), np.concatenate(gs))
    row = []
    for f in ("DSC_6132", "DSC_4918"):
        o = lin(z[f + "-SET-OFF"]); t = lin(z[f"{f}-ADL{v}"])
        row.append(f"{f} {de(apply2d(o, tab, S), t):.2f} (effect {de(o, t):.2f})")
    print(f"{LEVELS[v]:6s} from NX Off: " + "   ".join(row))
for f in ("DSC_6132", "DSC_4918"):
    print(f, "value 0 render vs camera level:", f"{de(lin(z[f + '-ADL0']), lin(z[f + '-ADL' + ('3' if f == 'DSC_6132' else '2')])):.2f}")
