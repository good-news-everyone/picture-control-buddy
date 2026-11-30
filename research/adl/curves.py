"""ADL research, step 2: how big ADL is and how much of it a tone curve explains.

    python3 research/adl/curves.py    # needs cache.py first; prints tables, writes _local/research/adl/step2.json
Per frame and level X (Low 2, Normal 3, High 4, Extra high 7) against NX Off (0), all at half size:
  dE      — mean dE2000 X vs Off (the effect to model);
  global  — after the best ONE curve per level over all frames (gain on linear RGB as a function of Off luma);
  frame   — after the best curve for this frame and level (oracle: the most any pointwise curve can do);
  the rest is local (depends on the neighbourhood).
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
import color

OUT = os.path.join(HERE, "_local", "research", "adl")
LEVELS = {2: "Low", 3: "Normal", 4: "High", 7: "XHigh"}
BINS = np.linspace(-14, 0, 57)            # log2 luma bins


def lin(a):
    return color.srgb_to_linear(np.clip(a.astype(np.float32), 0, 1))


def luma(l):
    return np.maximum(l @ np.array([0.2126, 0.7152, 0.0722], np.float32), 2 ** -14)


def curve_fit(xs, gs):
    """Median log2-gain per log2-luma bin (pooled samples), interpolated; empty bins filled from neighbours."""
    idx = np.clip(np.digitize(xs, BINS) - 1, 0, len(BINS) - 2)
    med = np.full(len(BINS) - 1, np.nan)
    for i in range(len(BINS) - 1):
        m = idx == i
        if m.sum() > 50: med[i] = np.median(gs[m])
    ok = ~np.isnan(med)
    centers = (BINS[:-1] + BINS[1:]) / 2
    return centers, np.interp(centers, centers[ok], med[ok]) if ok.any() else np.zeros_like(centers)


def apply(l_off, c):
    x = np.log2(luma(l_off))
    g = np.interp(x, *c)
    return np.clip(l_off * (2 ** g)[..., None], 0, 1)


def de(a_lin, b_lin):
    return float(color.de2000(color.srgb_to_lab(color.linear_to_srgb(a_lin)), color.srgb_to_lab(color.linear_to_srgb(b_lin))).mean())


if __name__ == "__main__":
    z = np.load(os.path.join(OUT, "cache.npz"))
    man = {m["file"][:-4]: m for m in json.load(open(os.path.join(OUT, "manifest.json")))}
    frames = sorted({k.split("-")[0] + "_" + k.split("-")[1] for k in z.files if "-ADL" in k}, key=str)
    frames = sorted({k.split("-ADL")[0] for k in z.files if "-ADL" in k})
    # the NX-made references vs ours
    for lv, v in (("LOW", 2), ("NORMAL", 3), ("HIGH", 4), ("XHIGH", 7)):
        a, b = lin(z[f"DSC_7100-SET-{lv}"]), lin(z[f"DSC_7100-ADL{v}"])
        print(f"reference {lv:7s} SET vs ADL{v}: dE {de(a, b):.3f}, max |d| {np.abs(a - b).max():.4f}")
    # pooled global curves (camera-Off frames only: our neutral = NX Off there)
    sub = 4
    curves = {}
    for v in LEVELS:
        xs, gs = [], []
        for f in frames:
            if man[f + "-ADL0"]["camera_adl"] != 0: continue
            o, x = lin(z[f + "-ADL0"])[::sub, ::sub], lin(z[f"{f}-ADL{v}"])[::sub, ::sub]
            lo, lx = luma(o), luma(x)
            keep = (lo > 2 ** -12) & (lx < 0.98)
            xs.append(np.log2(lo[keep])); gs.append(np.log2(lx[keep] / lo[keep]))
        curves[v] = curve_fit(np.concatenate(xs), np.concatenate(gs))
    out = {"curves": {LEVELS[v]: [c[0].tolist(), c[1].tolist()] for v, c in curves.items()}, "frames": {}}
    print(f"\n{'frame':9s} cam  " + "  ".join(f"{LEVELS[v]:>18s}" for v in LEVELS) + "   (dE vs Off / after global curve / after frame curve)")
    tot = {v: np.zeros(3) for v in LEVELS}; n = {v: 0 for v in LEVELS}
    for f in frames:
        cam = man[f + "-ADL0"]["camera_adl"]
        o = lin(z[f + "-ADL0"])
        row = []
        for v in LEVELS:
            x = lin(z[f"{f}-ADL{v}"])
            lo, lx = luma(o), luma(x)
            keep = (lo > 2 ** -12) & (lx < 0.98)
            fc = curve_fit(np.log2(lo[keep]), np.log2(lx[keep] / lo[keep]))
            r = (de(o, x), de(apply(o, curves[v]), x), de(apply(o, fc), x))
            row.append(r)
            out["frames"].setdefault(f, {})[LEVELS[v]] = r
            if cam == 0: tot[v] += r; n[v] += 1
        print(f"{f:9s} {cam:3d}  " + "  ".join(f"{a:5.2f} /{b:5.2f} /{c:5.2f}" for a, b, c in row))
    print("mean cam-Off " + "  ".join(f"{LEVELS[v]}: " + " / ".join(f"{t:.2f}" for t in tot[v] / n[v]) for v in LEVELS))
    for v, c in curves.items():
        pts = [(x, g) for x, g in zip(*c) if x in (-10.375, -8.375, -6.375, -4.375, -2.375, -0.375) or True][::8]
        print(LEVELS[v], "gain stops at log2 Y:", " ".join(f"{x:+.1f}:{g:+.2f}" for x, g in pts))
    json.dump(out, open(os.path.join(OUT, "step2.json"), "w"), indent=1)
