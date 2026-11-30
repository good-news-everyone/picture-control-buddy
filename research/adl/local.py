"""ADL research, step 3: (a) frames shot with ADL on: from "as shot" to another level through the camera-Off curves;
(b) a local model: the log2 gain as a 2D table of (log2 luma, log2 of the blurred luma at sigma s).

    python3 research/adl/local.py [sigmas as fractions of the long side, default 0.01,0.03,0.08]
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from curves import lin, luma, curve_fit, de, LEVELS, OUT, BINS

XB = np.linspace(-12, 0, 25); BB = np.linspace(-12, 0, 25)


def gaussian(y, sigma):
    """Gaussian blur through the FFT with edge padding (no scipy on the device VM)."""
    p = int(3 * sigma) + 1
    yp = np.pad(y, p, mode="edge")
    h, w = yp.shape
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    k = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(yp) * k))[p:-p, p:-p]


def base(l, s):
    y = np.log2(luma(l)); return gaussian(y, s * max(y.shape))


def fit2d(xs, bs, gs):
    ix = np.clip(np.digitize(xs, XB) - 1, 0, len(XB) - 2); ib = np.clip(np.digitize(bs, BB) - 1, 0, len(BB) - 2)
    k = ix * (len(BB) - 1) + ib
    s = np.bincount(k, gs, (len(XB) - 1) * (len(BB) - 1)); n = np.bincount(k, None, len(s))
    t = np.where(n > 30, s / np.maximum(n, 1), np.nan).reshape(len(XB) - 1, len(BB) - 1)
    # fill holes from the row (same pixel luma) mean
    with np.errstate(all="ignore"): rowm = np.nanmean(t, axis=1)
    rowm = np.where(np.isnan(rowm), np.nanmean(t), rowm)
    return np.where(np.isnan(t), rowm[:, None], t)


def apply2d(l, t, s):
    x = np.log2(luma(l)); b = base(l, s)
    ix = np.clip(np.digitize(x, XB) - 1, 0, len(XB) - 2); ib = np.clip(np.digitize(b, BB) - 1, 0, len(BB) - 2)
    return np.clip(l * (2 ** t[ix, ib])[..., None], 0, 1)


if __name__ == "__main__":
    sig = [float(v) for v in (sys.argv[1] if len(sys.argv) > 1 else "0.01,0.03,0.08").split(",")]
    z = np.load(os.path.join(OUT, "cache.npz"))
    man = {m["file"][:-4]: m for m in json.load(open(os.path.join(OUT, "manifest.json")))}
    frames = sorted({k.split("-ADL")[0] for k in z.files if "-ADL" in k})
    off = [f for f in frames if man[f + "-ADL0"]["camera_adl"] == 0]
    on = [f for f in frames if man[f + "-ADL0"]["camera_adl"] != 0]
    st = json.load(open(os.path.join(OUT, "step2.json")))
    curves = {v: (np.array(st["curves"][LEVELS[v]][0]), np.array(st["curves"][LEVELS[v]][1])) for v in LEVELS}
    curves[0] = (curves[2][0], np.zeros_like(curves[2][1]))
    CAM = {1: 2, 3: 3}                                  # camera tag -> sidecar level

    # (a) as shot -> X on ADL-on frames: invert the camera level's curve (Y_off from Y_c), apply X's
    def chain(l_c, c, x):
        y = luma(l_c); grid = curves[c][0]
        yc = grid + curves[c][1]                        # log2 Y_c as a function of log2 Y_off (monotone assumed)
        yo = np.interp(np.log2(y), yc, grid)
        g = np.interp(yo, *curves[x]) - np.interp(yo, *curves[c])
        return np.clip(l_c * (2 ** g)[..., None], 0, 1)
    if os.environ.get("ADL_SKIP_A"): on = []
    print("(a) ADL-on frames, as shot (ADL0 render) -> level X via curve_X / curve_cam; dE to NX (dE as-shot vs X)")
    for f in on:
        c = CAM[man[f + "-ADL0"]["camera_adl"]]
        a = lin(z[f + "-ADL0"])
        row = []
        for x in (0,) + tuple(LEVELS):
            if x == 0 or x == c: continue
            t = lin(z[f"{f}-ADL{x}"]); row.append(f"{LEVELS[x]} {de(chain(a, c, x), t):.2f} ({de(a, t):.2f})")
        print(f"  {f} cam {LEVELS[c]:6s} " + "  ".join(row))

    # (b) local 2D model, leave-one-frame-out over the camera-Off frames
    sub = 2
    for s in sig:
        res = {v: [] for v in LEVELS}
        data = {}
        for f in off:
            o = lin(z[f + "-ADL0"])[::sub, ::sub]
            b = base(o, s); x = np.log2(luma(o))
            data[f] = (o, b, x)
        for v in LEVELS:
            pool = {}
            for f in off:
                o, b, x = data[f]; t = lin(z[f"{f}-ADL{v}"])[::sub, ::sub]
                lt = luma(t); keep = (x > -12) & (lt < 0.98)
                pool[f] = (x[keep], b[keep], np.log2(lt[keep]) - x[keep])
            for f in off:
                xs = np.concatenate([pool[g][0] for g in off if g != f]); bs = np.concatenate([pool[g][1] for g in off if g != f])
                gs = np.concatenate([pool[g][2] for g in off if g != f])
                tab = fit2d(xs, bs, gs)
                o = lin(z[f + "-ADL0"]); t = lin(z[f"{f}-ADL{v}"])
                res[v].append(de(apply2d(o, tab, s), t))
        print(f"(b) sigma {s:.3f} LOO mean dE: " + "  ".join(f"{LEVELS[v]} {np.mean(r):.2f}" for v, r in res.items()))
