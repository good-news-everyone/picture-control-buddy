# devmodel.py

Training of the NEF development: linear camera RGB -> the Nikon neutral (the NX Studio render
with a neutral profile and Active D-Lighting "as shot").

## Usage

```
python3 devmodel.py           # cross-validation report (matrix+curve, LUT 17/25/33)
python3 devmodel.py --render  # train the render model -> data/devmodel_render.npz + data/devmodel_density.npy
python3 devmodel.py --density # recompute only the density -> data/devmodel_density.npy
```

## How it works

Training frames come from `devpairs.SETS` (`renders/dev/`, `renders/dev_africa/`...): NEFs with
neutral NX exports, aligned and shrunk (`data/<set>/*.npz` caches via `devpairs.py`).

The model `Dev` is a linear matrix (least squares), a monotone tone curve per channel, and a residual
3D LUT (`ceiling.Lut`, the render variant uses 25 knots) trained on warm-color frames in addition
to the random sample, because rebalancing the whole sample trades reds against green/magenta.

`--render` trains on all frames and saves `data/devmodel_render.npz` (used by `render.py` and
`match.py`) plus the development density `data/devmodel_density.npy` — training data density in
color cells, used by `match.py` as the pixel trust weight. Move the density to `_local/` after
`--render`: the reference working copy runs without it (`trust = 1`, spec/web-schemas.md §5), and
the web fixtures assume that.

Tone curve (2026-11-26). The curve is fitted with `monotone_solve` (an active-set QP, `w[i + 1] >= w[i]`)
and without the channels the matrix pushes below the floor 2^-11: those are saturated colors, not dark
ones, and the LUT takes them. Before, the unconstrained curve dipped at the bottom (0.113 at 2^-11 down to
0.050 at 2^-9.5, the old model too): darker input gave a lighter channel, and a channel near zero jumped by
tens of 8-bit levels on a 0.1% input change (web level 2a, DSC_6474: 18 levels between LibRaw and the
browser decoder). The curve now starts at 0.038. This is the NX neutral development, so it must be
monotone; preset curves (lifted blacks and the like) belong to the profile, not here. Held-out, the render
variant with charts: frames 1.21 -> 1.15 (20 better, 2 worse, 38 within 0.02), shadows below L* 15
1.62 -> 1.17, warm muted 1.24 -> 1.07, greens 1.31 -> 1.19. Worse: DSC_6757 2.26 -> 2.52 (a dark frame
whose deep shadows already had a magenta-blue cast against NX; the dip used to lift the near-zero channels
and hid part of it) and DSC_6976 1.14 -> 1.23 (warm saturated). A plain monotone fit with the floor kept
flattened the bottom at 0.073 and crushed the deep greys (frames 1.17).

Accuracy: dE 1.85 on held-out frames for the LUT-25 variant (see `spec/results.md`).

Chart patches (2026-11-26). `CHARTS` points to the `np3-fit-charts` set built with the NX renders
of the chart NEFs under NPF01-NEUTRAL (`charts.py shoots all_neutral --render-dir shoots/charts_neutral_fc`,
fields `nikon0` and `render`). They join only the residual LUT, `CHART_K` = 100 copies each. Measured on
the training pairs with the `-c 0` development (frame-block validation, chart sheets held out one at a time):

| | held-out frames | held-out chart sheets 1 / 2 / 3 / 4 |
|---|---|---|
| without `-c 0` (old pairs) | 1.43 | — |
| `-c 0` | 1.27 (median 1.10) | 2.77 / 1.79 / 1.52 / 2.85 |
| `-c 0` + charts in the LUT | 1.21 (median 1.01) | 1.95 / 1.31 / 1.27 / 1.88 |
| the same, monotone curve without floor channels (saved) | 1.15 (median 0.98) | 1.95 / 1.23 / 1.12 / 1.82 |
| `-c 0` + charts in matrix, curve and LUT | 1.28, DSC_4946 3.3 -> 5.4 | 1.93 / 1.23 / 1.16 / 1.79 |

The 8 frames the LibRaw adaptive maximum had brightened (spec/web-tests.md) fall from about 2.0 to 1.0
with `-c 0`. With the charts in the LUT, the NP3 render model on held-out sheets (profile model on
our development vs the NX render) goes 2.03 -> 1.56 for x100v_cc_chart and 2.32 -> 1.88 for its r1
(VM estimate). Measured with the saved model against real NX renders of all 20 chart NEFs: r2 2.89 -> 2.00
(sheets 2.30 / 1.59 / 1.40 / 2.71), NPF01-NEUTRAL 2.14 -> 0.69 (in-sample: these patches are in the LUT).
Development + profile model against real NX renders of the 12 SA frames x 4 profiles of
`renders/sweep/fitcheck`: 2.08 -> 2.00 (neutral 1.51 -> 1.39; DSC_6151 and DSC_6397 -0.3, DSC_5932 +0.11,
DSC_7979 +0.07).
Retraining needs the pairs rebuilt with `-c 0`: `devpairs.py` into `data/<set>/` (the old pairs sit in
`_local/<set>/`; `frames()` reads `data/` first).

## Data

Needs the neutral renders in `renders/<set>/neutral/` and NEFs locally; see `spec/tools.md`.
