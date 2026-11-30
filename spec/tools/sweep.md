# sweep.py

Training-data preparation: builds packs of NEF copies with a profile written into each sidecar,
so that NX Studio renders the whole pack in one action. `extract` collects the exports into
`.npz` datasets for training.

## Usage

```
python3 sweep.py pilot        # 2 frames, 6 profiles: check that NX accepts such sidecars
python3 sweep.py full         # 5 frames, 200 profiles: slider pairs, 14 finished profiles, 150 recipe-like
python3 sweep.py colors       # 10 frames, 97 profiles: each blender color separately, grading every 45 deg
python3 sweep.py tools        # 10 frames, 118 profiles: Saturation, tonal sliders, grading brightness,
                              #   Blending, Balance, Clarity, pairs and 30 random recipes
python3 sweep.py detail       # 4 frames, 29 profiles: Sharpening, Mid-range, Clarity, pairs, order with curve
                              #   (export TIFF at FULL size, then: python3 detail.py collect detail)
python3 sweep.py colors-sa    # 6 South Africa frames, 103 profiles: strong +-100 of blue, cyan, orange, red
python3 sweep.py range        # 6 South Africa frames, 169 profiles: blender sets at 80/100, every color alone
                              #   at +-100, zone chroma 60/80/100 on eight hues, 24 random recipes up to +-100
                              #   (hard links instead of NEF copies; an interrupted pack resumes)
python3 sweep.py chart        # continuous-tone chart image for shooting off the screen
python3 sweep.py chart-pack DSC_xxxx   # the "colors" profile set on a chart shot
python3 sweep.py extract [colors|colors_sa|tools|range]   # collect exports -> data/sweep<N>.npz
python3 sweep.py adl          # 19 frames x ADL Off / Low / Normal / High / Extra high (neutral profile) + 4 copies of
                              #   DSC_7100 with the levels set by hand in NX -> renders/sweep/adl (for the ADL preview)
```

## How it works

Each pack is a folder under `renders/sweep/<name>/`: copies of the chosen NEFs plus rewritten
`.nksc` sidecars (`NKSC_PARAM/<name>.NEF.nksc`). The NP3 is base64-inserted into the
`nikon::PictureControl` filter of the sidecar; a sidecar with a built-in profile is brought to the
custom form (a `Custom` block is added, `PictureControl` = 1). ADL is set Off (`adl_off`, sidecar value 1; until
2026-11-30 it was called `adl_as_shot`, the old name stays as an alias).
The writing matched real NX sidecars byte for byte (88/89; the mismatch is the identity-curve
probe). The probe table (`NEUTRAL`, `NEUTRAL-B`, singles, pairs, recipes) is generated in code,
so packs are reproducible.

`extract` reads the exported TIFFs from `<pack>/tif/` (TIFF 8 bit, sRGB, long side 1512 px, no
other settings changed), shrinks them and writes `data/sweep<N>.npz` together with the NP3 bytes
of every profile.

## Notes

- After `sweep.py <pack>`: open the folder in NX Studio, select all, export into `tif/`.
- The first pack (`full_v1`, 10 frames, 120 profiles) was deleted; its exports live in
  `data/sweep.npz`. Of `full` only the NEUTRAL and R-* TIFFs remain (`data/sweep2.npz`).
- Needs the frames locally in `_local/` (see `FRAMES`, `FRAMES_V1`, `SA_FRAMES`, `DETAIL_FRAMES`).
- `adl` (2026-11-30): Active D-Lighting for the editor's ADL preview. `adl_set` writes the level the way NX
  writes it by hand: `ActiveDLightingFilter` (`ADL_LEVELS`: 0 as shot, 1 Off, 2 Low, 3 Normal, 4 High, 7 Extra
  high — read from the `-SET-<LEVEL>` copies after the user set them in NX: the levels on DSC_7100, Off on DSC_6132
  and DSC_4918) and the menu state in
  `nikon::ApplicationData`. `camera_adl` reads the in-camera ADL from the NEF MakerNote (tag 0x0022) without
  exiv2. Frames: `ADL_FRAMES` (11 shot with ADL Off, 5 Normal, 3 Low; clean sidecar sets only: the
  `renders/sa` sidecars carry Brightness +0.28). The first build probed values 0..8; the unneeded copies
  (1, 5, 6, 8) were moved to `adl/_unused/`. Hard links; `manifest.json` lists file, frame, ADL value, camera ADL
  and whether NX wrote the sidecar (`by_hand`).
