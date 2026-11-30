---
name: adl-as-shot
description: "NX exports used with np3-fit are rendered with Active D-Lighting Off (sidecar value 1); value 0 is as shot"
metadata:
  node_type: memory
  type: project
  originSessionId: 6394d91c-9232-42d3-a575-39f6aff12e6c
  modified: 2026-11-09T23:18:22.176Z
---

The development model was trained on NX exports with ActiveDLightingFilter = 1 in the sidecar, which is ADL **Off**
(corrected 2026-11-30: NX writes 1 when Off is chosen by hand, and 0 renders "as shot"; the sidecar menu values are
0 as shot, 1 Off, 2 Low, 3 Normal, 4 High, 7 Extra high — `sweep.ADL_LEVELS`). So our neutral is NX's ADL Off render,
whatever ADL the camera used; the camera's own JPEG applies its ADL on top (the editor's ADL preview models that).

**Why:** the 2026-11-10 preset test exported with value 0 (as shot) and frames shot with ADL Normal came out 3–6 L
brighter than our neutral; switching the packs to value 1 fixed it — at the time this was read as "1 = as shot".

**How to apply:** `sweep.py` packs set value 1 through `adl_off` (`adl_as_shot` is the old alias). When a frame's
neutral is uniformly brighter or darker than NX, check camera ADL (MakerNote 0x0022, `sweep.camera_adl`) and the
sidecar ADL value first: value 0 on a frame shot with ADL on renders that ADL.

Related: [[goal-ui-manual-tuning]]
