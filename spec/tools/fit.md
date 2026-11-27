# fit.py

The shared fitting core (library, no CLI): parameter packing and the Levenberg-Marquardt solver
used by `match.py` (and the legacy chart-fitting entry points).

## Contents

- `unpack(x) -> model.Params` / packing of the parameter vector: 24 blender values (8 colors x
  hue/chroma/brightness), 3 grading zones (hue, chroma, brightness), 20 curve anchors
  (`XS = round(i*255/19)/255`), Saturation, three zone brightnesses, Blending and Balance.
- `lm(...)` — the Levenberg-Marquardt solver with a numerical jacobian and a lower bound on the
  diagonal (a zero jacobian on a flat curve segment used to blow the step up). The curve block
  (black level and increments, used as `|c|` by `knots`) is non-negative with an active set at
  zero: folded to `|c|` at the start, a central difference whose lower point would cross zero
  starts at zero, an entry at zero whose gradient points below zero stays out of that iteration's
  solve, steps are clipped at zero. With plain `|c|` the central difference at `c ≈ 0` is zero and
  an increment that reached zero never left it (spec/decisions.md, 2026-11-27).
- Photo-sampling helpers (`nearest`, pixel sampling with weights), used by `match.py` and
  `render.py`.
- Constants: `SMOOTH` (curve smoothness), `RIDGE`, `LIMIT = 100` (the full slider range: the range pack
  measured the blender and zone chroma to ±100, before 2026-11-27 it was 60), `WHITE` (the weight of the pin of the curve end: to `match.white_level`, 1 where the shots have no data).

## Notes

No direct tests; it is exercised through `match.py` fits and the browser reference tests
(`strength.scaled` vs Python is checked at web test level 4). The plan is in `spec/test-plan.md`.
