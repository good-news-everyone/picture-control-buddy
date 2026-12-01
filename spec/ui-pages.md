# Pages: landing, Fuji recipes, fitting wizard, profile editor

Decision 2026-11-20 (user). Status: specification, not implemented. Supersedes the single-page layout where `web/index.html` hosted both the fitting flow and the standalone editor, and the page names of [ui-mobile.md](ui-mobile.md) (`index.html` / `mobile.html`).

## Two flows, four pages

Fitting a profile to JPEG targets and editing an NP3 on a RAW are **different flows on different pages**. They share the JS pipeline (`web/lib/`) and the editor modules, never a session.

| Page | Flow | Devices | Router |
|---|---|---|---|
| `web/index.html` | **Landing**: what the tools do, with real samples; leads to the wizard or the editor. EN / RU / DE / FR | any | forwards legacy `?np3=` links (below) |
| `web/recipes.html` | **Fuji recipes**: the ready-made Fuji X100V recipe profiles for the Zf, compared with Fuji renders; downloads. EN / RU / DE / FR | desktop first, works on phones | none |
| `web/picture-control-jpg-fit.html` | **Fitting wizard**: [ui.md](ui.md) steps 1 → 2 → 3.1 → 3.2 (Start, Compare, manual adjustment with the report, More frames), versions, NP3 export | desktop only | none |
| `web/picture-control-editor.html` | **Profile editor, desktop**: open a RAW, import/edit/export/share an NP3 | desktop, laptop, tablet | `view-route.js` → mobile on phones |
| `web/picture-control-editor-mobile.html` | **Profile editor, mobile**: the same editor in the [ui-mobile.md](ui-mobile.md) layout | phones | `view-route.js` → desktop elsewhere |

## Fitting wizard (`picture-control-jpg-fit.html`)

- Everything of [ui.md](ui.md): the RAW-first pair cards (decision #7), Compare (decision #8), the manual adjustment step 3.1 with the fitted baseline, the report beside it and the leave warning, More frames, refit, versions, strength, Save NP3 (no strength set — [ui.md](ui.md) decision #10).
- Step 3.1 stays inside the wizard. It is not the profile editor page: it edits a fitted version against its targets (report, reset to the fitted version, back to refitting). There is no "Open in the editor" hand-off; a user who wants the standalone editor saves the NP3 and imports it there.
- **No NP3 import** in the wizard: profiles enter it only through a fit. The page-level drop router accepts only RAW files (cards) and JPEGs dropped on a card.
- **Share link** stays in step 3.1 (decided 2026-11-20): it copies the editor link `picture-control-editor.html?np3=…` with the current profile (see "Share links"), never a wizard link — the wizard has no URL state. The link opens the profile in the standalone editor; the pairs, versions and report are not part of it.
- **Languages** (decided 2026-11-20): EN / RU / DE / FR, the rules of "Profile editor" → "Languages".
  `lib/fit-app.js` registers the editor dictionaries (the shared modules, the quick editor) and
  `lib/i18n-fit-{ru,de,fr}.js` (the wizard's own strings, no editor key repeated). Two globes, each right
  of a GitHub icon (the bottom one after (i)): at the top of the Start screen (the menu opens downwards) and at the bottom of
  the wizard panel on Compare and in the quick editor (it opens upwards, as in the profile editor;
  decided 2026-11-24, superseding "Start only"). A switch re-translates the static texts,
  re-renders the Start cards, the Compare strip, the coverage, the Refit button, the canvas labels
  and the report; the session, a running fit and the quick editor are untouched. The colour groups
  of the coverage and the report table are translated (keys = `analyze.GROUPS`; the narrow tables
  show a `"<group>|short"` name kept on one line, e.g. RU «тёпл. насыщ.», the full one as the
  tooltip; a context key without a translation falls back to its plain key's), so are the report
  parameter rows ("Red Hue" …). Plural strings ("{n} pairs will be fitted", the Refit sub-label)
  use `{ one, few, many, other }` translations.
- **Layout** (decided 2026-11-24): Compare and the quick editor use the profile editor's three
  columns — 260 px left, the viewer, 380 px right; both side columns are `--panel` with a
  `--line` border. The left column is the wizard panel `#cmp-sidepanel` at full height, ordered
  like the editor's `#files`: the project name (see "Project name"), the title "Fitting wizard"
  with a one-line explanation, the status, the colour coverage; at the bottom the actions
  stacked as the editor's file buttons (an icon before the label: Manual adjustments, Revert to
  fit, Download NP3 — still the primary button — and Copy link to the profile editor), then the
  icon row (i) / GitHub / language. The hotkeys are not shown in the column: (i) opens them in a
  small panel above it (`lib/info-pop.js`; Escape or a click outside closes it). The middle
  column keeps the pair strip with Refit, the mode / strength bar, the canvas and under it the
  editor's caption "Approximate calculation in the browser — not an exact NX Studio render."; the
  right column is the report (Compare) or the parameter panel (quick editor). The Start screen keeps its centred column, with the project
  name above the title.
- **Desktop only.** No mobile layout, no router. On a phone (the router's auto rule: `pointer: coarse` and the short screen side < 600 px) the page opens as is with a non-blocking banner: "Fitting is designed for a desktop: it takes minutes of CPU and several hundred MB of memory." The banner can be closed; nothing is stored.

## Profile editor (`picture-control-editor.html` / `-mobile.html`)

- The editor of [ui-manual-mvp.md](ui-manual-mvp.md) (+ UI-2): desktop — up to six RAWs in the photo strip (see "Photo strip"), mobile — one RAW (picker or drop), all NP3 tools, strength, before/after, undo, NP3 import / export / share link (no strength set, ui.md decision #10). Reset goes to the **neutral defaults** (the standalone semantics of [ui.md](ui.md) decision #2, now living on this page only).
- **No pairs, no JPEG targets, no fit, no report, no versions.** The page has no Start screen: it opens straight into the editor with the empty state ("Open a RAW to see the profile"); an NP3 can be imported and edited before any RAW is opened, as today.
- A dropped JPEG gets the status "JPEG targets are used by the fitting wizard" with a link to `picture-control-jpg-fit.html`.
- The mobile page is the M0–M3 implementation of [ui-mobile-plan.md](ui-mobile-plan.md) (branch `mobile`, `_local/_cloud_transfer/mobile.bundle`) **without its Start screen**: the "Start screen on mobile" section of ui-mobile.md and the Start parts of level 9b are dropped.

- **Columns** (desktop): 260 px left (`#files`), the viewer, 380 px right (`#panel`) — the wizard's
  widths (decided 2026-11-24; the right panel was 330 px).
- **Left column** (desktop, decided 2026-11-24; the drop zone left it for the photo strip on 2026-11-30): the project
  name, the title, Files (the frame info of the shown photo), the status; at the bottom the known limitations, the file buttons (Import /
  Export NP3, Copy link) and the icon row (i) / GitHub / language. The hotkeys sit behind (i), as
  in the wizard.

### Photo strip

Decided 2026-11-30 (desktop page only; the mobile page keeps one RAW and its "+" button). Modelled on the wizard's pair
strip (Compare screen): a dark film strip along the bottom of the viewer (`#strip` in `#center`, `lib/photo-strip.js`;
background `--strip`, darker than the side panels, moved down 2026-11-30 as in photo editors) of up to **six** RAWs.

- **Tiles:** a quick RAW thumbnail (`lib/raw-thumb.js`, shared with the wizard; long side 72 px), the shown photo with
  the accent border, "decoding…" on a photo waiting for or in the decoder, "RAW error" on one that failed (it stays
  until removed), × removes a photo. At the end the "+" tile with the count ("2/6") opens the picker (multiple files);
  disabled at six. Tiles are buttons (Tab, Enter / Space).
- **Adding:** the picker, the empty-state button in the viewer ("Drop up to 6 NEF or DNG files / or click to choose",
  hidden once there is a photo), or a drop anywhere on the page (the strip and the button light up while dragging). The
  RAWs of one drop are added together and decoded one by one (one loader, tag "photo"); the first of the batch is shown
  as soon as it is decoded (the last dropped RAW wins, as before). Beyond six: "Up to 6 photos: N not added"; a file
  already in the strip (same name, size and date) is skipped ("Already in the strip: …").
- **One profile for every photo:** a switch keeps the profile, the strength and the edit history (Ctrl+Z works across
  photos); a decoded frame is kept with its photo (~20 MB at 1600 px), so a switch does not decode again. The 100% zoom
  re-reads the File of the shown photo.
- **Removing** the shown photo shows the next decoded one (else the previous); the last one returns to the empty state
  (no frame, the profile kept, "Open a RAW to see the profile").

### Exposure preview

Decided 2026-11-30 (desktop page, with the photo strip). Every photo of the strip has its own exposure in EV, set
in the panel group **"Exposure (for preview only)"** (since the ADL preview: "Exposure & ADL (for preview only)") right under Profile (open, shown while a photo is shown; built
by `lib/photo-strip.js`): the slider "Exposure of this photo" (−3…+3 EV in thirds, 0 = as shot, double-click back
to 0), the value beside it ("+0.7 EV", amber while not 0), the group's changed mark and reset like the profile
groups, and an EV badge on the photo's tile. The profile's Reset does not touch it.

- **Preview only, never in the recipe.** The NP3 has no exposure. The group title says so, its
  note says "Preview only. Not saved in the recipe (NP3): set exposure compensation on the camera.", it is not
  in the edit history, the share link or the export; Export NP3 and Copy link add "— the exposure preview
  (+1.0 EV) is not in the NP3" to their status while the shown photo is not at 0 (`transfer.js exportNote`).
- **How:** `renderer.setExposure(ev)` multiplies the linear frame by 2^ev in the neutral pass; a brighter
  exposure clips at the decoder's white (1.0 after WB), as the sensor would; a darker one cannot bring back
  clipped highlights (they turn grey, as in NX). The before view (the neutral), the curve backdrop and the
  100% zoom regions use the same exposure. At 0 EV the pipeline is unchanged bit for bit.
- Not checked against NX Studio's exposure compensation yet (a small pack: 3 frames × −1 / +1 EV).

### ADL preview

Decided 2026-11-30, in the same panel group as the exposure (renamed **"Exposure & ADL (for preview only)"**; desktop
page, per photo of the strip). An "Active D-Lighting" select: **As shot (<level>)** — the default, the camera's level
from the NEF's MakerNote 0x0022 (`lib/nef-adl.js`; Auto, a DNG or no tag: "unknown, shown as Off") — or Off / Low /
Normal / High / Extra high. The group's changed mark and reset cover both previews; the note reads "Preview only. Not
saved in the recipe (NP3): set exposure compensation and Active D-Lighting on the camera."; Export NP3 / Copy link add
"— the preview (+1.0 EV, ADL High) is not in the NP3" while the photo is off 0 EV or off "as shot".

- **What it shows:** NX Studio's ADL over its Off render. Our neutral is NX's ADL Off render (the training packs use
  sidecar value 1 = Off; spec/memory/adl-as-shot.md), so "as shot" on a frame shot with ADL Normal is now brighter than
  the neutral was before — as the camera's JPEG is.
- **Model** (`web/model/adl.json`, `research/adl/export.py`, from the `renders/sweep/adl` pack): per level a 24 x 24
  table of the log2 luma gain over (log2 Y, log2 of Y blurred at sigma = 3% of the long side), linear RGB x 2^gain.
  Against NX (13 frames, leave one out, half size): dE2000 0.55 / 0.78 / 1.08 / 1.31 for Low / Normal / High / Extra
  high; the effect itself is 1.0 / 3.5 / 6.1 / 8.2 and two identical NX exports differ by ~0.5. NX also adds a little
  chroma in the shadows that the model does not (≤ 1 dC at Extra high).
- **GPU** (`lib/adl.js`): the blurred base from 1/d-size block means of log2 Y and a separable Gaussian; the apply pass
  reads it bilinearly; the 100% zoom regions use the main frame's base through their affine. GPU vs the Python
  reference: dE 0.003–0.007.

### Starting point

Decided 2026-11-30. The Profile group of the panel starts with a "Starting point" select above the name (both editor
pages; `lib/start-point.js`, mounted into `#start-slot` of `panels.js` by `lib/editor-app.js`; the wizard leaves the
slot empty): **Neutral** (the default: the NP3 defaults, every slider at zero, the old behaviour) and, in the group
"Fuji X100V recipes", the eight recipes of `recipes/recipes.json` (the recipes page's profiles, names in English).

- **The recipe is the baseline** (`state.baseline = { versionId: "recipe:<key>", control, recipe: true }`, as a fit
  version is in the wizard): Reset, the group resets, a double click / double tap on a slider and the changed marks
  (desktop marks, mobile tool dots) go back to / compare against the recipe. Reset also returns the strength to 100%.
  The mobile Reset confirmation names the recipe ("All settings return to the Classic Chrome recipe…").
- **Choosing** replaces the whole profile at strength 100% and is one finished action: Ctrl+Z / Undo returns the previous
  profile together with its starting point (history snapshots carry `start`, the baseline id; core hooks
  `snapshotExtra` / `applyExtra`). The name follows the starting point while it is a default one (NPF-MANUAL or a recipe
  name); a name the user typed is kept.
- **Import and links:** an NP3 import or a `?np3=` link selects the recipe whose fields it matches exactly (the recipes
  page's "Open in the editor", a recipe exported unchanged); anything else gets Neutral (core hook `onImported`).
  A share link of an edited recipe therefore opens against Neutral.
- `recipes.json` loads beside the models; when it fails, the select is not shown and the editor works as before.

### Project name

Decided 2026-11-24. The desktop editor and the wizard show the project name at the top of the
left column (on the wizard's Start screen: at the top of the page, left of GitHub and the
globe): the landing's logo (its dark-theme colours) and "Picture Control Buddy", one link to the
landing `index.html` (tooltip "Picture Control Buddy — home page"). The name is not translated.
Styles: `css/brand.css`, linked by both pages. The mobile editor has none yet.

### Languages

Decided 2026-11-20. The editor pages speak the landing's languages: English, Russian, German, French.

- **Dictionaries:** `lib/i18n-editor-{ru,de,fr}.js` (one key set), registered by `lib/editor-app.js`
  before the editor core builds the panel. They cover both pages and every editor module they load
  (the panel, curve, Color Blender, Color Grading, before/after, transfer, marks, the mobile shell).
  The wizard registers them too, with its own `lib/i18n-fit-*` (see "Fitting wizard").
- **Choice:** the landing's rule — the stored `lang` (shared with the landing), otherwise the
  browser's first known preference (`navigator.languages`), otherwise English (`i18n.js initLang`;
  an automatic pick is not stored). `lib/i18n-boot.js` hides the page until it is applied.
- **Picker:** a globe icon button right of the GitHub icon (both icons only, no captions; their
  names are the tooltip and the aria-label) — desktop at the bottom of the left column, mobile in the
  Info sheet above "Desktop version". It opens a menu of the endonyms, the current one checked, as
  on the landing (`lib/lang-select.js`; arrows, Escape, a click outside closes). A switch is stored
  and applied at once, without a reload (the opened RAW and the history stay): every text carries
  `data-i18n*` (with `data-i18n-title` and `data-i18n-vars` for titles and `{var}` strings) and is
  re-translated in place; the status line is re-translated too when it is one t() output (i18n.js
  remembers the key and vars of its recent outputs); a status glued from several parts (a file
  name + a decoder error) keeps its language until the next one. The language styles (the hidden
  page, the icons, the menu) are `css/i18n.css`, linked by all three app pages.
- **Wording:** RU «ты», DE «du», FR «vous», as on the landing. The NX Studio panel names Basic,
  Curve, Color Blender, Color Grading (and the mobile tool bar's Blender, Grading) stay English;
  the slider labels inside them are translated. A label that needs a shorter word in one place uses
  a context key (`"Reset|toolbar"`: the mobile tool bar's Reset; English shows "Reset").
- **Tests:** level 1k (`web/test-node-i18n.mjs`) checks the key sets and that every key the pages
  use is translated; the browser levels pin the browser language to English.

### Redirect between the two editor pages

`web/lib/view-route.js` as specified in [ui-mobile.md](ui-mobile.md) "Two pages and the redirect", with the page names changed:

- `PAGES = { desktop: "picture-control-editor.html", mobile: "picture-control-editor-mobile.html" }`;
- included first in `<head>` of **these two pages only** (not in the landing, not in the wizard);
- the same rule order (`?view=` override → stored `np3view` → auto by screen), `location.replace()` with the same `search` and `hash`, redirect only at load;
- the manual switch ("Desktop version" / "Mobile version") navigates between these two pages with the current profile as `?np3=`.

### Share links

`shareLink()` builds `picture-control-editor.html?np3=…` on the directory of the current page (`new URL("picture-control-editor.html", location.href)`), from either editor page and from the wizard. Opened on a phone, the router moves it to the mobile page with `?np3=` intact.

**Legacy links:** links already shared as `…/web/?np3=…` or `…/web/index.html?np3=…` keep working: the landing, when its URL has `np3=`, does `location.replace("picture-control-editor.html" + search + hash)` before rendering anything (the editor page's router then picks desktop or mobile). This is the only logic the landing needs before its own design is settled.

## Landing (`index.html`)

Decided 2026-11-20 (supersedes the "title and two links" stage of the same day). A one-page landing
for photographers, not engineers: plain words, few of them.

- **Sections:** hero (headline, the two entry CTAs, under them the text link "…or just take the free
  Fuji recipes ↓" to `#recipes`, a neutral / profile before-after curtain);
  "From your edits" (three steps and a frame picker: the source NEF, then a curtain NEF + NP3 vs the
  target JPEG with the frame's dE2000 from the wizard report); "By hand" (a carousel of real editor
  screenshots, desktop and phone, and the four tool groups); "Fuji recipes" (`#recipes`, "Eight Fuji looks, ready
  for your Nikon."; decided 2026-11-30, reworked 2026-12-01: one big portrait frame and a recipe picker instead of
  the carousel). The frame is the NX Studio render of one extra frame (`renders/sa/DSC_6972.NEF`, colourful houses,
  Nikon only, no Fuji pair: the comparisons live on the recipes page) with the picked recipe
  (`recipes/landing_<key>.jpg`, 640 × 960), captioned `DSC_6972.NEF` and the recipe name. Next to it: the recipe
  name, "Compare with the real Fuji →" (`#look-cmp` → `recipes.html#<recipe-key>`) above all the buttons, the picker
  (`#looks-pick`, a radio group of the eight recipes in two columns, arrows / Home / End, Classic Chrome first),
  two equal-width buttons "Download .NP3" (`#look-dl`, `recipes/np3/<Recipe Name>.NP3`, follows the pick) and
  "Download all 8 (.zip)" (`#recipes-zip`), then "Pro Tips:" over the two tip rows (chips, muted text). A new pick
  comes in through the pixel curtain (`lib/pixel-curtain.js`, about 0.45 s: a checkered ink / mustard edge, a 32 px
  and a 16 px mosaic of the new look, then the new frame; instant with reduced motion); all eight frames preload
  when the section nears the screen. On phones the frame shrinks to 300 px so it and the picker fit one screen.
  The picker is static markup, so a new recipe needs a button here); "Into the camera" (save, copy to
  `NIKON/CUSTOMPC/`, load via Manage Picture Control); FAQ; the author block (a round photo of the author left of
  the heading, `landing/author.jpg` 288 px shown at 144 px / 88 px on phones; GitHub, Ko-fi); the
  trademark notice.
- **Entry links:** `#to-fit` → `picture-control-jpg-fit.html`, `#to-editor` → `picture-control-editor.html`,
  `#to-recipes` → `#recipes`, `#look-cmp` → `recipes.html#<recipe-key>`, `#recipes-zip` → the archive. The header has a
  "Fuji recipes" section link. The legal footer adds the Fujifilm trademark line.
- **Camera name:** "Zf", without a space, on all pages (decided 2026-11-30).
- **Rhythm** (decided 2026-11-30): no small accent label (kicker) above the section headings; sections 56 px apart
  (top and bottom padding), 32 px between a section's intro and its content.
- **Wording:** "NEF", not "RAW"; "any NEF" carries a footnote that High Efficiency NEFs (HE / HE★)
  must be converted to DNG without JPEG XL first.
- **Samples:** `web/landing/` (600×900 frames, editor screenshots). They come from one wizard fit
  ("SA") over 8 NEF + Lightroom JPEG pairs; the per-frame dE2000 is a constant in the page.
- **Languages:** English, Russian, German and French. The strings go through
  `lib/i18n.js` (`data-i18n`, `data-i18n-aria`, `data-i18n-alt`, `t()`); the dictionaries
  `lib/i18n-landing-{ru,de,fr}.js` (one key set) are registered by the landing alone (the editor
  pages have their own, see "Profile editor" → "Languages" and "Fitting wizard" → "Languages"). A globe button next to the GitHub icon opens the language menu (endonyms,
  the current one checked); the choice is stored as `lang`. With no stored choice the browser's
  first known preference (`navigator.languages`) wins. The page is hidden until the language is
  applied (no English flash). Numbers follow the language (2.1 / 2,1).
- **Weight:** no model download, no WASM, no workers, no third-party requests; the two pixel fonts are
  self-hosted (see "Pixel style").
- The invisible legacy `?np3=` forward above runs first, before anything renders.

### Pixel style (landing and Fuji recipes)

Decided 2026-12-01 (mocks reviewed with the user; project docs "landing-pixel-art", "recipes-pixel-mock").

- **The world:** an isometric pixel-art landscape, city → fields → sea, drawn in the browser by `lib/iso-art.js`
  (procedural, no image assets, deterministic seed). The landing shows the whole map full-bleed behind the header
  and the hero (3×, 2× under 700 px; the bottom dithers into the page colour); strips of one bigger virtual map
  (1700 × 950, `data-view` u,v) replace the section hairlines (editor = city, recipes = coast, camera = suburbs,
  FAQ = fields → sea, the pier before the author block; none right under the hero). The recipes page shows the
  map around the lighthouse behind its header and intro. The dark theme gets the night version (lit windows,
  street lamps, headlights, the lighthouse beam).
- **Animation:** waves roll to the shore, the surf pulses, windows switch on and off, wind turbines turn; 10 fps,
  only canvases on screen, paused in a hidden tab, none with `prefers-reduced-motion` (a still picture).
- **Chrome:** square corners; panels and cards with a 4 px ink border with notched corners (box-shadows, no
  clip-path) and a hard 8 px shadow; buttons with a 3 px border that lift on hover and press in on click; square
  chips, tags, dots and bullets; 8 × 8 pixel icons; a 16 × 16 pixel logo; FAQ / "How they were made" with pixel
  plus / minus and a mustard bar when open; terminal-style labels in "Into the camera" with a blinking cursor.
- **Type:** two self-hosted SIL OFL 1.1 pixel fonts in `fonts/` with their licences next to them — Press Start 2P
  (the full font re-encoded to WOFF2, not subset: it has a Reserved Font Name) for the headings and the logo,
  Departure Mono (the author's WOFF2) for titles, buttons, labels and tags; body text in the system font; the
  section links and the Ko-fi button in the header stay in the system font (the French / German bar would not fit).
  `lib/pixel-type.js` snaps every pixel-font size to whole screen pixels for the current devicePixelRatio (zoom
  and OS scaling included) and falls back to the system font for the small UI sizes when no whole-pixel size is
  within 15 % (on a 1× screen the 16.5 px UI text is in the system font). It also keeps the centred column on a
  whole pixel. The footer credits both fonts with links to the licences.

## Fuji recipes (`recipes.html`)

Decided 2026-11-30 (mockup reviewed with the user; project doc "landing-fuji-recipes-plan"). A separate page, not a
landing section: the eight Fuji X100V recipe profiles fitted for the Nikon Zf (`np3-fit/out/fuji_recipes`,
maintained by `np3-fit-charts/kit`), each compared with the real Fuji render on the same scenes.

- **Header and look:** the landing's palette (light and dark) and pixel style (see "Landing" → "Pixel style"),
  header (logo → landing, "← Home", language globe, GitHub, Ko-fi / CloudTips for Russian). The intro sits on a
  pixel card over the map: title "Eight Fuji recipes for your Nikon."; the lede; "Pro Tips:" over the shooting tip
  as two rows, each a small chip and a line of text: (EV) "Exposure compensation +0.3 EV", (ADL) "Active
  D-Lighting: Low to High"; "Download all 8 (.zip)"; the note "The detailed comparison is made for a computer."
- **Scenes:** markers (DSC_0060, shown first), interior (DSC_0063, cropped on the right before the TV), yellows
  (DSC_0075); a segmented switch, no heading. The record covers scene (DSC_0062) is not used: copyrighted
  cover art. Portraits may come later.
- **Recipe cards:** one card per recipe in alphabetical order (Nikon render of the scene, name, frame mean
  dE2000 from the kit report) in a 4 × 2 grid (2 columns below 980 px; decided 2026-12-01, replaces the carousel).
  The selected card has the accent border and an ink caption with a ▶ cursor; `#<recipe-key>` (e.g.
  `#classic-chrome`) selects a recipe and follows the selection. Hovering a card preloads its two frames; a new
  recipe on the same scene comes in through the pixel curtain on both frames (a scene change swaps at once).
- **Comparison block:** the recipe name, "Scene “…”. Left: the real Fuji. Right: a Nikon with <Recipe>.NP3.",
  Fujifilm X100V | Nikon Zf + NP3 side by side (stacked below 700 px). The Nikon frame is warped into the Fuji frame
  by the kit geometry, so one position is the same spot in both.
- **Eyedropper:** a square region, 2 % of the frame area by default, the wheel over a frame changes it in 0.25 %
  steps between 1 % and 3 %. A click or a press and drag (mouse, pen) on either frame moves it on both; on touch a
  tap moves it and a swipe scrolls. Each scene opens with a preset region (`recipes.json`; a matched spot: the
  apple, the tiles, the yellow board). No preset chips, no
  size control, no label.
- **Loupe:** both regions magnified, two mean-colour swatches (mean of linear RGB over the matched pixels, kit
  `valid` mask), "Fuji · L n" / "Nikon · L n", ΔE2000 between the two means (the number only), one line of words
  ("Here the Nikon is slightly darker, less saturated, redder." — thresholds ΔL 1, ΔC 1.5, Δa/Δb 1.5; "less
  yellow" instead of "bluer" when the Fuji colour is yellow, b* > 15) and, when under 60 % of the region is matched,
  "Part of the region could not be matched…". The line has two lines reserved: the block keeps its height on every
  click. No "mixed colours" warning, no explanation paragraph.
- **Scale:** four equal zones — indistinguishable 0–1, almost indistinguishable 1–2.5, visible side by side
  2.5–5, noticeable at once > 5 (drawn to 8); the marker moves linearly inside its zone; the zone of the shown
  (rounded) value is bold. Reason for the bounds: about 1 ΔE2000 is noticeable on flat swatches side by side.
- **Downloads:** "Download <Recipe>.NP3" (primary) and the text link "Open in the editor →"
  (`picture-control-editor.html?np3=…`, see "Share links") at the bottom of the block; "How they were made and how
  to install them on a Nikon" (collapsible: the Fuji settings; fitted on the Zf on test shots with Active D-Lighting
  off, why +0.3 EV and ADL Low–High — a Fuji JPEG is ~0.6 EV darker in the midtones than Nikon Neutral at the same
  exposure and the profiles repeat it, ADL lifts the shadows, slightly lighter and softer than the Fuji; other EXPEED 7
  bodies unchecked; install steps and the PICCON01.NP3 renaming fallback); the trademark footer (Fujifilm and Nikon).
- **Spacing:** the pixel style's own (cards 20–22 px apart, 30–40 px between blocks).
- **Copy:** Russian in the author's first person, "ты" to the reader; brand names in Latin (Fuji, Nikon), "Zf".
- **Languages:** EN / RU / DE / FR, the landing's rules; dictionaries `lib/i18n-recipes-{ru,de,fr}.js` (one key set,
  level 1k family "recipes"); `initLang()` of `lib/i18n.js`.
- **Assets:** `web/recipes/`, generated by `np3-fit-charts/kit/scripts/report/web.py` (run after `promote.py` and a
  fresh `report.py reports/current`; it refuses a report that does not match `fuji_recipes/SOURCE.txt`):
  `<scene>_<key>_fu.jpg` / `_ni.jpg` (1100 px, JPEG q82), `_th.jpg` (480 px), `landing_<key>.jpg` (the landing's
  recipe frame, from `kit/nikon/landing`, see the kit's `landing_pack.py`), `<scene>_valid.png`,
  `np3/<Recipe Name>.NP3`, `fuji-recipes-nikon-zf.zip` (`NIKON/CUSTOMPC/*.NP3` + `README.txt` in English, fixed
  timestamps) and `recipes.json` (recipes with name, file, base64url NP3, version; scenes with size, preset region,
  frame dE2000 per recipe). About 9.2 MB, the comparison frames load on demand.
- **Weight:** no model, WASM or workers, no third-party requests. Tests: level 8e "recipes" checks.

## Code structure

`web/lib/app.js` today orchestrates both flows (`state.step`: start | compare | edit | more, plus the standalone editor). It is split by entry point; modules below the orchestration are not changed by the split itself.

| Module | Role | Used by |
|---|---|---|
| `lib/editor-core.js` (new, extracted from `app.js`) | renderer + LUT worker, loader, panels, curve editor, blender, grading, history, before/after, transfer, `renderCurrent`, `setStatus(text, kind)`, the `NP3_SHELL` options | both entries |
| `lib/editor-app.js` (new) | the editor pages: one RAW, NP3 import/export/share, neutral reset, the page drop router (RAW / NP3; JPEG → hint) | `picture-control-editor*.html` |
| `lib/editor-zoom.js` (new) | the desktop editor's 100% zoom: overlay canvas over `#c`, the detailed ROI layer, Fit / 100% overlay, Z / 0 keys ([ui-zoom-plan.md](ui-zoom-plan.md) "Profile editor"); plugs in through the optional `hooks.onDrawn` / `hooks.onFrame` of the core | `picture-control-editor.html` only |
| `lib/fit-app.js` (new, the rest of today's `app.js`) | the wizard: session, `start.js`, `compare-view.js`, `report-view.js`, `more-view.js`, fit/pair/report workers, versions, baseline, leave warning; step 3.1 mounts the editor core | `picture-control-jpg-fit.html` |
| `lib/view-route.js` | router (new page names) | editor pages |
| `css/common.css`, `css/mobile.css` | from M0/M1 of the mobile branch; the wizard and the desktop editor link `common.css` and keep their own layout inline | all but the landing |

Each page has its own DOM id contract (the M0 table of ui-mobile-plan.md split by page). `window.__np3app` stays the test entry on every page and exposes only what that page has.

## Tests

- Level 8 / 8b (the full flow) open `picture-control-jpg-fit.html`; their standalone-editor checks move to a new level on `picture-control-editor.html`.
- Levels 9a–9d open the editor pages (`?view=` as before); the router tests use the new `PAGES`; 9b loses the mobile Start-screen checks.
- New checks: the landing forwards `index.html?np3=…` and `/web/?np3=…` to `picture-control-editor.html` with search and hash intact (and on to the mobile page under a stored `mobile` preference); the landing loads no WASM/model/worker; the wizard on an emulated phone shows the banner and does not redirect; `shareLink()` from all three app pages ends with `/web/picture-control-editor.html?np3=…`; a JPEG dropped on an editor page does not start a decode and shows the hint.
- The static test server's `/` → `index.html` mapping stays (for the legacy-link test).

## Order of work

See [ui-plan.md](ui-plan.md) stage 11. In short: split `app.js` into the editor core and two entries on the current branch first (desktop editor page + wizard page, level 8/8b green); then port the mobile branch (M0–M3) onto the split with the new page names and without its Start screen; the landing last, once its content is agreed.

## Open questions

1. ~~Landing content~~ Resolved 2026-11-20: see "Landing" above.
2. ~~Whether the wizard's step 3.1 keeps "Share link"~~ Resolved 2026-11-20: it stays and leads to the editor.
