# AGENTS.md

## Language

Everything in this repository is written in **English**: code, comments,
docstrings, commit messages, specs and UI strings. Write all new code and
comments in English only — no Russian (or other non-English) text, including
printouts and error messages. The one exception is UI translation dictionaries for
`web/lib/i18n.js` (today `web/lib/i18n-landing-{ru,de,fr}.js`, the landing translations, `web/lib/i18n-recipes-{ru,de,fr}.js`, the Fuji recipes
page translations, and
`web/lib/i18n-editor-{ru,de,fr}.js`, the profile editor translations, and
`web/lib/i18n-fit-{ru,de,fr}.js`, the fitting wizard's own strings).

## Project

np3-fit infers and emulates Nikon Flexible Color picture control (NP3)
profiles. A Python pipeline fits profile parameters against real NX Studio
renders; `web/` is a browser port of the same pipeline (WASM raw decoder +
WebGL) that applies and exports NP3 profiles.

## Layout

- `np3.py` — NP3 binary format (de)serialization, bit-exact against Nikon samples
- `color.py`, `model.py`, `devmodel.py`, `profile_model.py`, `detail.py`,
  `ceiling.py`, `vignette.py`, `wbmap.py` — color science and response models
- `fit.py` — shared fitting core (parameter packing, LM solver)
- `detailfit.py` — fits Clarity / Mid-range after the color fit (`web/lib/detail-fit.js` is its port)
- `match.py` — fits an NP3 profile to target renders; `analyze.py` — candidate
  scoring helpers used by `match.py`
- `render.py`, `rawdev.py`, `pairs.py`, `devpairs.py`, `scene.py`,
  `strength.py`, `make_pack.py` — development/rendering and packaging tools
- `sweep.py` — exports/measures NX Studio response sweeps (training data prep)
- `web/` — browser app (`lib/` JS pipeline, `raw/` Rust→WASM decoder,
  `model/` exported weights, `golden/` reference fixtures for `test.mjs`). Pages
  (`spec/ui-pages.md`): `index.html` (landing, EN / RU / DE / FR via `lib/i18n-landing-*.js`), `recipes.html` (Fuji
  recipes: the out/fuji_recipes profiles compared with Fuji renders, EN / RU / DE / FR via `lib/i18n-recipes-*.js`;
  assets `recipes/` from `../np3-fit-charts/kit/scripts/report/web.py`), `picture-control-jpg-fit.html` (fitting
  wizard, `lib/fit-app.js`, EN / RU / DE / FR via `lib/i18n-editor-*.js` + `lib/i18n-fit-*.js`),
  `picture-control-editor.html` and
  `picture-control-editor-mobile.html` (profile editor, `lib/editor-app.js`, EN / RU / DE / FR via
  `lib/i18n-editor-*.js`; the starting point select, Neutral or one of the eight Fuji recipes of `recipes/recipes.json`,
  is `lib/start-point.js`; the desktop photo strip of up to six RAWs with the per-photo exposure and ADL previews is `lib/photo-strip.js`, the ADL
  pass `lib/adl.js` with `model/adl.json` from `research/adl/export.py`); both entries
  build on `lib/editor-core.js`
- `data/` — committed model weights (`*_model.npz`) and small fixtures; `data/profiles/<name>/` = finished project
  profiles kept as fixtures (golden sources of `web/make_golden.py`, `sweep.py` REAL/SA_REAL, research/startbank, the
  `np3-fit-charts` chart test), found by `strength.locate` after `out/`
- `research/` — research scripts kept for reproducibility (inputs in `renders/`, outputs in `_local/`)
- `spec/` — design docs and test rules

## Local-only data (gitignored)

`_local/` (raw photos, sweep exports, aligned pairs, check renders), `out/`
(fitted profiles and packs), `renders/` (NX Studio renders and target
exports). `out/fuji_recipes/NIKON/CUSTOMPC/<Recipe Name>.NP3` (Astia Soft, Classic Chrome, Classic Neg, Eterna, Pro Neg Hi,
Pro Neg Std, Provia Standard, Velvia Vivid) are the current Fuji X100V recipe profiles for the Z f; they are maintained by
`../np3-fit-charts/kit` (refit when a recipe changes; see its AGENTS.md); after a change, `kit/scripts/report/web.py`
regenerates `web/recipes/` (the recipes page and its archive). `out/__to_delete_*` are obsolete (cleaned up
2026-11-27: nothing in code or tests reads them; profiles still needed were copied to `data/profiles`).
Pipeline scripts that fit or validate models (`sweep.py`, `match.py`,
`profile_model.py`, `detail.py`, `render.py` on real files) need this data
present locally; a fresh clone only supports the tests below.

## Tests

- `python3 test_np3.py` — NP3 round-trip against official samples (always runs)
- `python3 test_detailfit.py` — the detail fit on synthetic frames (always runs)
- `cd web && node test.mjs --only 1k` — the UI translation dictionaries (Node, instant)
- `cd web && node test.mjs` — full browser pipeline suite (needs Firefox and
  `puppeteer-core` from `web/node_modules`); levels 1/1a/8 additionally need
  the raw files in `_local/` and are skipped otherwise; files the pages download (NP3 exports, the recipes) go to a
  temporary folder (`np3-fit-test-downloads-*` in the system temp dir) that is removed when the run ends
- `python3 web/export_model.py` — re-export `web/model/` from `data/*.npz`
