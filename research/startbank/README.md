# Does the fit stop in a local minimum from the default starts? (2026-11-27)

Roadmap item of 2026-11-26. Scripts here, outputs in `_local/research/startbank/`.

- `common.py` — runs `match.Matcher.fit` (its real objective and LM) from any start vector
- `lm_active.py` — candidate LM: the curve as non-negative variables with an active set (see below)
- `chart_starts.py` — the `--chart` objective from given starts: `chart_starts.py patches.npz out.json zero,zones,fit4 [orig|active]`
- `prep.py` — the 34 SA pairs (`--rawpy` where dcraw_emu is absent); `sa_starts.py out.json user4 r4a ...` — the SA sets

## Charts: not a basin, a dead zone of the jacobian

The curve is `knots = cumsum(|c|)` and the jacobian is a central difference with step 2e-3. At `c ≈ 0`
the column `(|c+h| - |c-h|) / 2h` is zero (`c / h` inside the step), so an increment that lands near
zero never leaves it. `x100v_cc_chart` has `c1 = 1.4e-6`, `c2 = 1.8e-3`: the crushed shadows.

`np3-fit-charts/out/all_r2` (20 pairs, 2358 patches), cost of `Matcher.fit`, 30 iterations:

| start | original LM | active-set LM |
|---|---|---|
| zero | 47.82 (dE 3.01, c1 pinned) | **36.62** (dE 2.30) |
| zero, 100 iterations | 47.77 (all 100 accepted, crawling) | — |
| zones | 48.55 (c1, c2 pinned) | 36.62 |
| fit4 / nekit / fuji_pro_400_v3 | 47.19 / 49.69 / 53.83 (2 it) | 36.62 / 36.61 / 36.61 |
| x100v_cc_chart (pinned) | 49.73, 0 accepted steps | — |
| x100v_cc_chart_r2 | 36.60 | 36.60 |

Every start reaches r2's solution (curve 0, 4.5, 15.5, 30.8; zone brightness -100 / -97 / -42) once
the dead zone is gone. A start bank is not needed for the charts.

The `--chart-refine` objective (`all_r1` minus bias, prev `x100v_cc_chart_r1`) has no trap: zero,
zones and prev all end at 28.90-28.91 with either LM (prev's `c1 = 4e-4` is inside the step but
not at zero, so its derivative is small but not zero).

`lm_active.py`: curve entries (black level included) are kept `>= 0`, an entry within one step of
zero gets a forward-difference column, and an entry at zero whose gradient points below zero is
left out of that iteration's solve. A first version that only clipped after the step (no active
set) fixed the charts but crawled on photo fits from finished profiles (user4 from `nekit`: 17.25
after 150 iterations against 16.69), so the active set matters.

## Photo pairs (SA): the default starts are already as good as any

34 SA pairs (`renders/sa`, current development model, density off), sets of 4-17 frames, held-out
= the other frames, model-predicted dE2000. Starts: zero, zones, zero with 100 iterations, zero
and zones with the active-set LM, six finished profiles (chart r2, fit4, portra400_r2,
fuji160_r2, lr_test_p0.5_all, nekit). Cost relative to "zero", %:

| set | n | zero | zones | zero x100 | zero, active | best profile | chart r2 |
|---|---|---|---|---|---|---|---|
| user4 | 4 | 16.70 | +0.33 | 0.00 | -0.07 | +0.15 | +12.4 |
| r4a | 4 | 18.75 | +0.35 | 0.00 | -0.04 | -0.04 | +6.2 |
| r4b | 4 | 18.75 | -0.05 | 0.00 | -0.01 | -0.03 | +1.3 |
| user6 | 6 | 19.48 | +0.54 | -0.05 | -0.25 | -0.08 | +1.5 |
| r6a | 6 | 19.35 | +0.01 | 0.00 | +0.04 | -0.02 | +6.6 |
| r10 | 10 | 20.59 | 0.00 | 0.00 | +0.05 | -0.01 | +8.9 |
| T17 | 17 | 19.62 | 0.00 | — | +0.02 | — | — |

Held-out dE moves by at most ±0.02 for every start except two. `portra400_r2` on user4: +14% cost,
+0.20 held-out with the original LM — the same dead zone (its `c1 = -3e-4`, final curve 0, 1.0,
4.4); with the active-set LM it ends at 16.71 (+0.10%), held-out 3.028. The chart r2 start
(+0.13..+0.15 held-out on user4, r4a, r6a, r10) converges (stops by itself after 150 iterations, user4 18.76) to a
real second minimum: grading Blending ~50 and Balance ~48 kept, highlights zone +85, against
Blending 0, shadows -80, midtone +50 from zero. Finished profiles never beat zero by more than
0.08% of cost.

## Conclusions

- Charts: fix the dead zone in `fit.lm` and `web/lib/fit.js`, not a start bank. Done 2026-11-27
  (the `lm_active.py` algorithm, spec/decisions.md); `lm_active.py` stays here for the scripts. Photo fits stay the same (cost within ±0.25%, held-out ±0.01).
- No start bank in `STARTS`: no gain on photos, and a profile from another look (chart r2) leads
  to a worse minimum through Blending/Balance.
- The original LM never moves the black level from 0 (its column is zero at the zero start): a
  faded-blacks look could not be fitted. The active-set LM can lift it; on SA and charts it stayed 0.
- Not checked here: real NX renders (all numbers are the model's prediction), web level 9.

## Black and white point (2026-11-27)

`bw.py` (real targets), `synth.py` (synthetic). Model prediction, held-out dE overall / dark (L < 25) / bright (L > 85).

**Black.** The original LM never moves the black level `c0` from 0. In practice this costs little:
on a synthetic target with black 12/255 (the r6a SA solution rescaled to 12..235, r6a neutrals) the
active-set LM lifts it only to 0.9, dark dE 0.62 -> 0.60. The knot at x = 0 acts only below
13/255 of the input, where the neutral development rarely goes; zone brightness and the low knots
cover the rest. On real SA and Fuji Pro 400 targets the black stays 0 with either LM.

**White.** Not a dead zone but the deliberate pin `F.WHITE * (k[-1] - 1)` (WHITE = 30). Fuji Pro 400
targets (`renders/sa/fuji_pro_400`, 22 frames) have whites at about 226 (p99.9 of Y, median by
frame), the SA preset about 250. Synthetic white 235: with the pin the curve ends at 254, bright dE
0.55; WHITE = 0 recovers 236, bright 0.28. Real Fuji Pro 400, three splits of 6 fit / 16 held out:

| split | pinned (30) | WHITE 3 | WHITE 0 |
|---|---|---|---|
| s0 | 3.331 / bright 3.389, white 255 | 3.328 / 3.326, 250 | 3.327 / 3.323, 250 |
| s1 | 3.387 / 3.246, 255 | 3.487 / 3.633, 232 | 3.502 / 4.067, 224 |
| s2 | 3.280 / 3.914, 254 | 3.270 / 3.997, 237 | 3.270 / 4.034, 236 |

The free white goes to the preset's level but held-out highlights get worse in two splits of
three (+0.4..+0.8 in s1): the pin protects held-out frames from a white chosen on fit frames that
lack highlights. On the SA preset a free white rises above 255 (clipped) and changes nothing
(±0.02). Relaxing the pin needs a guard: see the next section.

## White point on a real matte-white export (2026-11-27)

`white235.py`. The 34 SA frames exported again with the Lightroom curve output white at 235
(`renders/sa/whites-235`; the SA preset itself has 250). Where the neutral development is white
in all channels (min >= 0.95) the targets read 240-241 on every frame (SA: 250-252; Fuji Pro 400:
214-249 by frame, adaptive). Variants of the white term: the shipped pin to 1 (WHITE 30), free
(WHITE 0), and a pin to the white measured on the fit frames — the median target there — when at
least two fit frames have >= 20 such pixels and their medians agree within 10/255 (else the pin to 1).
Held-out dE overall / bright (L > 85), the other SA frames:

| set (frames with white) | pin to 1 | pin to measured | measured |
|---|---|---|---|
| r6a (4) | 3.151 / 2.320 | 3.144 / 2.208 | 240.3 |
| r10 (5) | 3.107 / 2.164 | 3.099 / 2.101 | 241.0 |
| wA (3) | 3.077 / 2.146 | 3.064 / 2.010 | 240.6 |
| wB (4) | 3.366 / 2.604 | 3.366 / 2.550 | 240.9 |
| wC (2) | 3.090 / 2.362 | 3.085 / 2.240 | 239.5 |

- The fit takes the measured white exactly (curve end 239.6-241.1); highlights on held-out frames
  -0.05..-0.14, overall 0.00..-0.013.
- Without evidence (user4, r4a, r4b, user6: 0-1 frames with white) a free white wanders: 226, 247,
  250, 267 on whites-235 and 263-305 on SA, bright held-out -0.12..+0.20. The guard keeps the pin there.
- On the SA preset (white 250-252) the measured pin is neutral: overall -0.011..+0.008.
- Fuji Pro 400: the guard refuses every split (medians 214 / 243, 227-243: spread 16-29), the pin stays.
- Model prediction only; an NX render of a measured-white profile is not checked yet.

Implemented 2026-11-27 as the measured pin with the guard (`match.white_level`, `web/lib/fit.js` `whiteLevel`;
spec/decisions.md). Check on whites-235 wB through the real code: Python and JS give the same white (0.94477),
the Python fit ends the curve at 240.93, the JS free fit at 240.92.
