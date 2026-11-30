"""ADL research, step 5: the NX Off set by hand on frames shot with ADL on (DSC_6132 Normal, DSC_4918 Low) against
every level and against the chain as shot -> Off (curve_cam inverted)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from curves import lin, luma, de, LEVELS, OUT
z = np.load(os.path.join(OUT, "cache.npz"))
st = json.load(open(os.path.join(OUT, "step2.json")))
curves = {v: (np.array(st["curves"][LEVELS[v]][0]), np.array(st["curves"][LEVELS[v]][1])) for v in LEVELS}
for f, c in (("DSC_6132", 3), ("DSC_4918", 2)):
    ref = lin(z[f + "-SET-OFF"])
    print(f, "camera", LEVELS[c], " SET-OFF vs " + "  ".join(f"ADL{v} {de(ref, lin(z[f'{f}-ADL{v}'])):.2f}" for v in (0, 2, 3, 4, 7)))
    a = lin(z[f + "-ADL0"]); y = luma(a)
    grid, g = curves[c]
    yo = np.interp(np.log2(y), grid + g, grid)
    pred = np.clip(a * (2 ** (yo - np.log2(y)))[..., None], 0, 1)
    print("   chain as shot -> Off vs SET-OFF", f"{de(pred, ref):.2f}", " mean log2 Y: ref", f"{np.log2(luma(ref)).mean():.2f}", "as shot", f"{np.log2(y).mean():.2f}", "pred", f"{np.log2(luma(pred)).mean():.2f}")
