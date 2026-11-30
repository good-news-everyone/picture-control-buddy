"""A pack for NX Studio: NEF copies, each with its own profile right in the sidecar.

Profiles are not assigned by hand: the NP3 is written into the nikon::PictureControl filter of the
same copy's .nksc. In NX Studio all that remains is to select everything and export once.

    python3 sweep.py pilot     # 2 frames, 6 profiles: checks that NX accepts such sidecars
    python3 sweep.py full      # 5 frames, 200 profiles: slider pairs, real and similar profiles
    python3 sweep.py extract   # NX exports from full/tif -> data/sweep2.npz
    python3 sweep.py colors    # 10 frames, 97 profiles: each blender color separately and grading every 45 degrees
    python3 sweep.py extract colors   # -> data/sweep3.npz
    python3 sweep.py tools     # 10 frames, 118 profiles: Saturation, tonal sliders, grading brightness, Blending, Balance, Clarity
    python3 sweep.py extract tools    # -> data/sweep4.npz
    python3 sweep.py detail    # 4 frames, 29 profiles: Sharpening, Mid-range sharpening, Clarity, their pairs and order with the curve
                               # export TIFF at FULL size, then python3 detail.py collect detail
    python3 sweep.py colors-sa # 6 South Africa frames (sky, vest, bright warm colors, skin, water), 103 profiles: blender sets
                               # and colors as in training, strong +-100 of blue, cyan, orange, red, two finished profiles
    python3 sweep.py extract colors_sa   # -> data/sweep5.npz
    python3 sweep.py zones     # 6 South Africa frames, 113 profiles: zone brightness x low Blending / Balance,
                               # color + brightness at hard masks, fit-like combos, random recipes in that regime
    python3 sweep.py extract zones       # -> data/sweep6.npz
    python3 sweep.py zones2    # 4 South Africa frames, 253 profiles: the Blending x Balance grid for zone
                               # brightness and zone color, fit-like combos with Balance, random recipes
    python3 sweep.py extract zones2      # -> data/sweep7.npz
    python3 sweep.py zones3    # the zones2 frames, 293 profiles: Balance +-35/+-75 for zone brightness, zone color
                               # at four hues on a Blending x Balance subgrid, two-zone additivity, random recipes
    python3 sweep.py extract zones3      # -> data/sweep8.npz
    python3 sweep.py zones4    # the zones2 frames, 401 profiles: extreme Balance at hard masks (brightness, color
                               # at four hues), two-zone interaction on a hard-mask subgrid, random recipes
    python3 sweep.py extract zones4      # -> data/sweep9.npz
    python3 sweep.py zones5    # the zones2 frames, 621 profiles: zone color at eight hues and three chroma
                               # levels, color + brightness in one zone at extreme Balance, random recipes
    python3 sweep.py extract zones5      # -> data/sweep10.npz
    python3 sweep.py zones6    # the zones2 frames, 393 profiles: color in two and three zones at once, color in
                               # one zone with brightness in another, random recipes with and without the rest
    python3 sweep.py extract zones6      # -> data/sweep11.npz
    python3 sweep.py zones7    # the zones2 frames, 537 profiles: zone color on eight hues at Balance +-20/+-50
    python3 sweep.py extract zones7      # -> data/sweep12.npz
    python3 sweep.py zones8    # the zones2 frames, 489 profiles: high zone chroma over the Blending x Balance grid
    python3 sweep.py extract zones8      # -> data/sweep13.npz
    python3 sweep.py range     # the 6 South Africa frames, 169 profiles: the blender beyond +-60 (sets A/B at 80/100, every
                               # color alone at +-100), zone grading chroma 60/80/100 on eight hues, random recipes up to +-100
    python3 sweep.py extract range       # -> data/sweep14.npz
    python3 sweep.py chart     # continuous-tone chart for shooting off the screen -> renders/sweep/chart/hue_chart.png
    python3 sweep.py chart-pack DSC_xxxx   # the same profile set on a chart shot -> renders/sweep/chart_colors
    python3 sweep.py adl       # Active D-Lighting: 19 frames x Off / Low / Normal / High / Extra high with the neutral
                               # profile, plus 4 copies of DSC_7100 with the levels set by hand in NX (the reference)
                               # -> renders/sweep/adl (export TIFF 8 bit, sRGB, long side 1512 into adl/tif/)

The first pack (10 frames, 120 profiles, full_v1) was deleted; its shrunk exports are in data/sweep.npz.
Of the second (full) only the NEUTRAL and R-* TIFFs remain, the probe TIFFs were deleted: they are
already in data/sweep2.npz, so re-running extract full is impossible.
"""
from __future__ import annotations

import base64
import glob
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageOps

import color as C
import devpairs
import pairs
import make_pack as MP
import np3
import strength

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "renders", "sweep")
LINE = 60
FRAMES_V1 = ("DSC_5118", "DSC_5966", "DSC_6008", "DSC_6203", "DSC_6299",
          "DSC_6456", "DSC_6522", "DSC_6663", "DSC_6969", "DSC_6981")
LEVELS = (20, 40, 60)
GRADE_HUES = (0, 90, 180, 270)
GRADE_CHROMA = (15, 40)
RANDOM = 50
SEED = 20261107
FRAMES = ("DSC_5966", "DSC_6203", "DSC_6522", "DSC_6663", "DSC_6981")
REAL = ("fit2", "fit4", "fuji160", "fuji160_r2", "m1b", "m3b", "nekit", "portra400", "portra400_r2",
        "skl", "test1", "test2_SKL_3027", "test2_SKL_3030", "test_nekit_autumn")
REALISTIC = 150
SEED2 = 20261108
PAIR = 40                 # level in pairs: single probes at this level are in data/sweep.npz
SHRINK = 4                # 1512 px export -> 378 px
DATA = {"full": os.path.join(HERE, "data", "sweep2.npz"), "colors": os.path.join(HERE, "data", "sweep3.npz"),
        "chart_colors": os.path.join(HERE, "data", "sweep_chart.npz"),
        "tools": os.path.join(HERE, "data", "sweep4.npz"), "colors_sa": os.path.join(HERE, "data", "sweep5.npz"),
        "zones": os.path.join(HERE, "data", "sweep6.npz"),
        "zones2": os.path.join(HERE, "data", "sweep7.npz"),
        "zones3": os.path.join(HERE, "data", "sweep8.npz"),
        "zones4": os.path.join(HERE, "data", "sweep9.npz"),
        "zones5": os.path.join(HERE, "data", "sweep10.npz"),
        "zones6": os.path.join(HERE, "data", "sweep11.npz"),
        "zones7": os.path.join(HERE, "data", "sweep12.npz"),
        "zones8": os.path.join(HERE, "data", "sweep13.npz"),
        "range": os.path.join(HERE, "data", "sweep14.npz")}
TONE = ("contrast", "highlights", "shadows", "white", "black")   # incompatible with a curve in NP3
TOOL_LEVELS = (25, 50, 100)
TOOLS_RANDOM = 30
SEED4 = 20261110
SEED6 = 20261123
SEED7 = 20261124
ZONES2_FRAMES = ("DSC_6296", "DSC_6455", "DSC_6975", "DSC_7203")
GRID_BLENDINGS = (0, 10, 25, 50, 100)
GRID_BALANCES = (-100, -50, -20, 20, 50, 100)
SEED8 = 20261125
SEED9 = 20261126
SEED10 = 20261127
SEED11 = 20261128
SEED12 = 20261129
SEED13 = 20261130
COLOR_LEVEL = 40
GRADE_HUES3 = tuple(range(0, 360, 45))
GRADE_CHROMA3 = (15, 25, 40)
CHART = os.path.join(ROOT, "chart")
CHART_L = (0.42, 0.56, 0.70, 0.84)          # Oklab lightness of the bands
CHART_K = (0.3, 0.6, 1.0)                   # fraction of the screen's maximum chroma
# Frames for sharpening were chosen by focus sharpness on the half development, not by the texture of the 1512 px export:
# there DSC_6008 and DSC_5966 looked textured but were in fact the worst of 71 (soft focus, 1/60 s).
# Wall and sky, portrait with fabric at ISO 1250 (noise), small grass, branches against the sky (halos).
# South Africa frames for additional training of the profile model on sky and bright colors: chosen from previews
# of 1284 NEFs, not closer than +-40 to the 11 Lightroom-preset validation frames. Vest against the sky, orange wall,
# deep blue sky over an ochre wall, boats with water and sky, portrait, water.
SA_FRAMES = ("DSC_7203", "DSC_6975", "DSC_6455", "DSC_6474", "DSC_6296", "DSC_6593")
SA_DIR = os.path.join(HERE, "renders", "dev_sa")
STRONG = ("blue", "cyan", "orange", "red")
SA_REAL = ("lr_test_kc0.5_flat", "lr_test_p0.5_off")
DETAIL_FRAMES = ("DSC_6456", "DSC_6000", "DSC_5058", "DSC_5029")
# Full slider range (2026-11-27): the fit was limited to +-60 (fit.LIMIT) because probes stopped there; the +-100 check
# of colors_sa showed NX is nonlinear past it (blue chroma -100: NX -23..-32, the linear model -17..-23).
RANGE_LEVELS = (80, 100)          # set probes beyond LEVELS; 20/40/60 of the same frames are in data/sweep5.npz
RANGE_GRADE_CHROMA = (60, 80, 100)
RANGE_RANDOM = 24
SEED14 = 20261201
ESCAPED_NL = b"&#xA;"
O_CURVE_MARK = 0x3E       # NX puts 2 into ExportData if there is a curve; in CustomData and in the NP3 file it is 0


def find_nef(stem: str) -> str:
    for folder in [os.path.join(HERE, "renders", name) for name in devpairs.SETS] + [CHART, os.path.join(HERE, "renders", "lr_test"), SA_DIR]:
        p = os.path.join(folder, stem + ".NEF")
        if os.path.exists(p):
            return p
    raise FileNotFoundError(stem)


def encode(data: bytes, newline: bytes) -> tuple[bytes, int]:
    """base64 in lines of 60 characters, as NX writes; size counts the newlines."""
    b = base64.b64encode(data)
    lines = [b[i:i + LINE] for i in range(0, len(b), LINE)]
    return newline.join(lines) + newline, len(b) + len(lines)


def as_custom(sidecar: bytes) -> bytes:
    """Brings a sidecar with a built-in profile to the form with a custom one: as NX writes it after assigning an NP3.

    A built-in profile has no Custom block, and PictureControl equals its number (40 for Flexible Color).
    """
    if b"&lt;CustomData&gt;" in sidecar:
        return sidecar
    block = b"&lt;Custom&gt;&lt;CustomData&gt;" + ESCAPED_NL + b"&lt;/CustomData&gt;&lt;CustomDataSize&gt;0&lt;/CustomDataSize&gt;&lt;/Custom&gt;"
    anchor = b"&lt;/AutoSaturation&gt;"
    assert sidecar.count(anchor) == 1
    sidecar = sidecar.replace(anchor, anchor + block)
    return re.sub(rb"(&lt;PictureControl&gt;)\d+(&lt;/PictureControl&gt;)", rb"\g<1>1\g<2>", sidecar, count=1)


def adl_off(sidecar: bytes) -> bytes:
    """Active D-Lighting Off in NX (sidecar value 1): how every training pack is rendered, so our neutral development
    is NX's ADL Off render. Corrected 2026-11-30 (the adl pack): value 1 is Off, value 0 is "as shot" — the
    function used to be called adl_as_shot and its note had the two swapped; the packs themselves were always Off.
    With value 0 (as shot) NX brightens frames shot with ADL Normal by about 0.3–0.5 stop."""
    sidecar = re.sub(rb"(&lt;ApplyActiveDLightingFilter&gt;)\w+(&lt;)", rb"\g<1>true\g<2>", sidecar, count=1)
    return re.sub(rb"(&lt;ActiveDLightingFilter&gt;)\d+(&lt;)", rb"\g<1>1\g<2>", sidecar, count=1)


adl_as_shot = adl_off   # the old (misleading) name, kept for older scripts (np3-fit-charts/kit, research)


# The sidecar values of NX's Active D-Lighting menu, read from sidecars NX wrote after setting each level by hand
# (2026-11-30): Low / Normal / High / Extra high on DSC_7100 (shot with ADL Off) gave 2 / 3 / 4 / 7; Off on DSC_6132
# (shot Normal) and DSC_4918 (shot Low) gave 1, and their renders are darker than value 0, which renders as shot.
# The nikon::ApplicationData filter keeps the menu state: State 2 / Type 0 for as shot, State 1 / Type <value> else.
ADL_LEVELS = {"AS_SHOT": 0, "OFF": 1, "LOW": 2, "NORMAL": 3, "HIGH": 4, "XHIGH": 7}


def adl_set(sidecar: bytes, value: int) -> bytes:
    """Active D-Lighting in NX set to a sidecar value (ADL_LEVELS), written the way NX writes a level set by hand:
    the ActiveDLightingFilter field and the menu state in nikon::ApplicationData."""
    sidecar = re.sub(rb"(&lt;ApplyActiveDLightingFilter&gt;)\w+(&lt;)", rb"\g<1>true\g<2>", sidecar, count=1)
    sidecar = re.sub(rb"(&lt;ActiveDLightingFilter&gt;)\d+(&lt;)", rb"\g<1>%d\g<2>" % value, sidecar, count=1)
    state, typ = (2, 0) if value == 0 else (1, value)
    sidecar = re.sub(rb'(CNkvEditActiveDLighting:State"&gt;)\d+(&lt;)', rb"\g<1>%d\g<2>" % state, sidecar, count=1)
    return re.sub(rb'(CNkvEditActiveDLighting:Type"&gt;)\d+(&lt;)', rb"\g<1>%d\g<2>" % typ, sidecar, count=1)


def camera_adl(nef: str) -> int | None:
    """The in-camera ADL of a NEF: MakerNote tag 0x0022 (0 Off, 1 Low, 3 Normal, 5 High, 7 Extra High, 65535 Auto),
    read with a minimal TIFF walk (no exiv2 needed)."""
    import struct
    buf = open(nef, "rb").read(4 << 20)
    end = "<" if buf[:2] == b"II" else ">"

    def ifd(off: int, e: str, base: int = 0) -> dict:
        n = struct.unpack(e + "H", buf[base + off:base + off + 2])[0]
        out = {}
        for i in range(n):
            p = base + off + 2 + 12 * i
            tag = struct.unpack(e + "H", buf[p:p + 2])[0]
            out[tag] = buf[p + 8:p + 12]
        return out
    exif = struct.unpack(end + "I", ifd(struct.unpack(end + "I", buf[4:8])[0], end)[0x8769])[0]
    base = struct.unpack(end + "I", ifd(exif, end)[0x927C])[0] + 10      # "Nikon\0" + version, then a TIFF header
    e2 = "<" if buf[base:base + 2] == b"II" else ">"
    v = ifd(struct.unpack(e2 + "I", buf[base + 4:base + 8])[0], e2, base).get(0x22)
    return None if v is None else struct.unpack(e2 + "H", v[:2])[0]


# The ADL pack (2026-11-30): for an ADL preview in the web editor. Camera ADL Off frames first (value 0 = as shot =
# Off there), then Normal and Low ones. Contrasty scenes, a night
# and two interiors; picked from the clean sidecar sets (renders/sa sidecars carry Brightness +0.28).
ADL_FRAMES = ("DSC_7100", "DSC_7030", "DSC_6969", "DSC_7072", "DSC_7181", "DSC_6840", "DSC_6878", "DSC_6757",
              "DSC_6755", "DSC_7155", "DSC_6995",                                    # camera Off
              "DSC_6132", "DSC_6582", "DSC_6702", "DSC_6299", "DSC_5940",            # camera Normal
              "DSC_4918", "DSC_4985", "DSC_5210")                                    # camera Low
ADL_VALUES = (0, 2, 3, 4, 7)                  # as shot, Low, Normal, High, Extra high (ADL_LEVELS); as shot = Off on
                                              # the camera-Off frames, the -SET-OFF copies give Off on two others
# copies on which the level is set by hand in NX: DSC_7100 (camera Off) at every level, Off on two frames shot with
# ADL on (Normal, Low); together they gave ADL_LEVELS
ADL_MANUAL = (("DSC_7100", "LOW"), ("DSC_7100", "NORMAL"), ("DSC_7100", "HIGH"), ("DSC_7100", "XHIGH"),
              ("DSC_6132", "OFF"), ("DSC_4918", "OFF"))


def adl_pack(folder: str = "adl") -> str:
    """Hard links of the frames, each with the neutral profile and the sidecar ADL value v (`<stem>-ADL<v>.NEF`),
    and `<stem>-SET-<LEVEL>.NEF` copies (ADL_MANUAL) on which the level is set by hand in NX: their sidecars gave
    ADL_LEVELS, and their renders check ours (a sidecar NX already wrote is never overwritten)."""
    dest = os.path.join(ROOT, folder)
    side = os.path.join(dest, "NKSC_PARAM")
    os.makedirs(side, exist_ok=True)
    neutral = np3.serialize(MP.neutral("NPF-NEUTRAL"))
    made = []

    def one(stem: str, name: str, value: int | None) -> None:
        nef = find_nef(stem)
        target = os.path.join(dest, name)
        if not os.path.exists(target):
            try:
                os.link(nef, target)
            except OSError:
                subprocess.run(["cp", "--reflink=auto", nef, target], check=True)
        out = os.path.join(side, name + ".nksc")
        if value is not None or not os.path.exists(out):
            template = open(os.path.join(os.path.dirname(nef), "NKSC_PARAM", stem + ".NEF.nksc"), "rb").read()
            sc = adl_set(template, ADL_LEVELS["OFF"] if value is None else value)
            open(out, "wb").write(embed(sc, neutral))
        m = re.search(rb"&lt;ActiveDLightingFilter&gt;(\d+)&lt;", open(out, "rb").read())
        made.append({"file": name, "frame": stem, "adl": int(m.group(1)), "camera_adl": camera_adl(nef),
                     "by_hand": value is None})

    for stem in ADL_FRAMES:
        for v in ADL_VALUES:
            one(stem, f"{stem}-ADL{v}.NEF", v)
    for stem, level in ADL_MANUAL:
        one(stem, f"{stem}-SET-{level}.NEF", None)
    json.dump(made, open(os.path.join(dest, "manifest.json"), "w"), ensure_ascii=False, indent=1)
    return dest


def embed(sidecar: bytes, data: bytes) -> bytes:
    """Replaces the profile in the sidecar. Everything else, including ADL and WB, stays as it was."""
    sidecar = as_custom(sidecar)
    export, custom = bytearray(data), bytearray(data)
    export[O_CURVE_MARK] = 2 if np3.deserialize(data).curve else 0
    custom[O_CURVE_MARK] = 0
    for tag, data in ((b"Export", bytes(export)), (b"Custom", bytes(custom))):
        pattern = rb"(&lt;%sData&gt;)(.*?)(&lt;/%sData&gt;&lt;%sDataSize&gt;)\d+(&lt;/%sDataSize&gt;)" % (tag, tag, tag, tag)
        m = re.search(pattern, sidecar, re.S)
        newline = ESCAPED_NL if ESCAPED_NL in m.group(2) else b"\n"
        text, size = encode(data, newline)
        sidecar = sidecar[:m.start()] + m.group(1) + text + m.group(3) + str(size).encode() + m.group(4) + sidecar[m.end():]
    return sidecar


def np3_of(sidecar: bytes) -> bytes:
    m = re.search(rb"&lt;ExportData&gt;(.*?)&lt;/ExportData&gt;", sidecar, re.S)
    return base64.b64decode(m.group(1).replace(ESCAPED_NL, b""))


def pack(folder: str, frames: list[str], profiles: list[tuple[str, bytes]], link: bool = False) -> str:
    """NEF copies and sidecars. A copy takes space only if the file system cannot reflink.

    link: hard links instead of copies (no space, instant; NX only reads the NEF and writes the sidecar),
    falling back to a copy; NEFs already in place are kept, so an interrupted pack resumes."""
    dest = os.path.join(ROOT, folder)
    side = os.path.join(dest, "NKSC_PARAM")
    os.makedirs(side, exist_ok=True)
    made = []
    for stem in frames:
        nef = find_nef(stem)
        template = open(os.path.join(os.path.dirname(nef), "NKSC_PARAM", stem + ".NEF.nksc"), "rb").read()
        for tag, data in profiles:
            name = f"{stem}-{tag}.NEF"
            target = os.path.join(dest, name)
            if link and os.path.exists(target):
                pass
            elif link:
                try:
                    os.link(nef, target)
                except OSError:
                    subprocess.run(["cp", "--reflink=auto", nef, target], check=True)
            else:
                subprocess.run(["cp", "--reflink=auto", nef, target], check=True)
            open(os.path.join(side, name + ".nksc"), "wb").write(embed(adl_off(template), data))
            made.append({"file": name, "frame": stem, "profile": tag})
    json.dump(made, open(os.path.join(dest, "manifest.json"), "w"), ensure_ascii=False, indent=1)
    return dest


def pilot() -> list[tuple[str, bytes]]:
    def file(name: str) -> bytes:
        return open(strength.locate(name)[0], "rb").read()

    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    portra = np3_of(open(os.path.join(HERE, "renders/dev/NKSC_PARAM/DSC_4860.NEF.nksc"), "rb").read())
    return [control("NEUTRAL"),
            ("PORTRA", portra),
            ("FIT4", file("fit4")),
            control("BLUE-H40", blender={"blue": (-40, 0, 0)}),
            control("BLUE-H20", blender={"blue": (-20, 0, 0)}),
            control("MIX", blender={"blue": (-30, 20, 0), "cyan": (40, -20, 10), "red": (-20, 30, 0)},
                    grade={"shadows": (80, 15, 0)})]


def random_curve(rng: random.Random) -> np3.Curve:
    a, b = rng.uniform(-.08, .08), rng.uniform(.8, 1.25)
    return MP.curve_from(lambda x: x ** b - a * math.sin(2 * math.pi * x))


def random_control(tag: str, rng: random.Random) -> np3.Control:
    """All sliders at once, as in a real profile. Some stay at zero."""
    def value() -> int:
        return rng.randint(-60, 60) if rng.random() < .7 else 0
    return MP.neutral("NPF-" + tag,
                      blender={c: (value(), value(), value()) for c in np3.COLORS},
                      grade={z: (rng.randint(0, 359), rng.randint(0, 40), 0) for z in np3.ZONES},
                      curve=random_curve(rng) if rng.random() < .6 else None)


def full_v1() -> list[tuple[str, bytes]]:
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    out = pilot()[:3]
    out.append(("FUJI", open(strength.locate("fuji160")[0], "rb").read()))
    for attr in MP.ATTR:
        for v in LEVELS:
            for sign, s in ((1, "P"), (-1, "M")):
                for label, colors in (("A", MP.SET_A), ("B", MP.SET_B)):
                    out.append(control(f"{attr[:2].upper()}{s}{v}{label}", blender=MP.blender(colors, attr, sign * v)))
    for zone in np3.ZONES:
        for hue in GRADE_HUES:
            for chroma in GRADE_CHROMA:
                out.append(control(f"G{np3.ZONE_TAG[zone]}{hue}-{chroma}", grade={zone: (hue, chroma, 0)}))
    curves = {"G80": lambda x: x ** .8, "G125": lambda x: x ** 1.25,
              "S5": lambda x: x - .05 * math.sin(2 * math.pi * x), "S10": lambda x: x - .1 * math.sin(2 * math.pi * x),
              "R5": lambda x: x + .05 * math.sin(2 * math.pi * x), "LIFT": lambda x: .06 + .94 * x}
    for tag, f in curves.items():
        out.append(control("C" + tag, curve=MP.curve_from(f)))
    rng = random.Random(SEED)
    for i in range(RANDOM):
        tag = f"RND{i:02d}"
        out.append((tag, np3.serialize(random_control(tag, rng))))
    return out


def export_path(folder: str, file: str) -> str:
    """Export of a copy in tif/ or in the folder itself. NX may append a suffix to the name, e.g. _portra400."""
    stem = file[:-4]
    found = []
    for d in (os.path.join(ROOT, folder, "tif"), os.path.join(ROOT, folder)):
        exact = glob.glob(os.path.join(d, stem + ".TIF")) + glob.glob(os.path.join(d, stem + ".tif"))
        found += exact or glob.glob(os.path.join(d, stem + "_*.TIF"))
    if len(found) != 1:
        raise FileNotFoundError(f"{stem}: found {len(found)}")
    return found[0]


def extract(folder: str = "full"):
    """Shrunk exports by frame: uint8, profiles in manifest order."""
    made = json.load(open(os.path.join(ROOT, folder, "manifest.json")))
    frames = list(dict.fromkeys(m["frame"] for m in made))
    profiles = list(dict.fromkeys(m["profile"] for m in made))
    out = {"frames": np.array(frames), "profiles": np.array(profiles)}
    for f in frames:
        stack = []
        for p in profiles:
            im = pairs.to_srgb(ImageOps.exif_transpose(Image.open(export_path(folder, f"{f}-{p}.NEF"))))
            stack.append(np.asarray(im.resize((im.size[0] // SHRINK, im.size[1] // SHRINK), Image.BOX)))
        out[f] = np.stack(stack)
        print(f, out[f].shape, flush=True)
    out["controls"] = np.array([sweep_control(folder, f"{frames[0]}-{p}.NEF").hex() for p in profiles])
    np.savez_compressed(DATA[folder], **out)


def sweep_control(folder: str, file: str) -> bytes:
    return np3_of(open(os.path.join(ROOT, folder, "NKSC_PARAM", file + ".nksc"), "rb").read())


def realistic_control(tag: str, rng: random.Random) -> np3.Control:
    """Like a real recipe: half of the sliders at zero, the rest mostly within +-30."""
    def value() -> int:
        return max(-60, min(60, round(rng.gauss(0, 20)))) if rng.random() < .5 else 0
    grade = {z: (rng.randint(0, 359), rng.randint(3, 30), 0) for z in np3.ZONES if rng.random() < .6}
    curve = None
    if rng.random() < .7:
        a, b = rng.uniform(-.06, .06), rng.uniform(.85, 1.15)
        curve = MP.curve_from(lambda x: x ** b - a * math.sin(2 * math.pi * x))
    return MP.neutral("NPF-" + tag, blender={c: (value(), value(), value()) for c in np3.COLORS},
                      grade=grade, curve=curve)


def real(name: str) -> bytes:
    """A finished profile without sharpening and clarity: the render does not compute them and they interfere with color models."""
    c = np3.deserialize(open(strength.locate(name)[0], "rb").read())
    c.sharpening = c.mid_sharpening = c.clarity = 0
    return np3.serialize(c)


def full() -> list[tuple[str, bytes]]:
    """Slider pairs at level PAIR to see how NX combines them, plus profiles for validation."""
    def control(tag: str, blender=None, grade=None, curve=None) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, blender=blender or {}, grade=grade or {}, curve=curve))

    def bl(*parts) -> dict:
        """parts: (set, attribute, sign). A color's values add up across attributes."""
        out = {}
        for colors, attr, sign in parts:
            for c in colors:
                v = list(out.get(c, (0, 0, 0)))
                v[MP.ATTR.index(attr)] = sign * PAIR
                out[c] = tuple(v)
        return out

    curves = {"S10": lambda x: x - .1 * math.sin(2 * math.pi * x), "G125": lambda x: x ** 1.25,
              "LIFT": lambda x: .06 + .94 * x}
    out = [control("NEUTRAL")] + [("R-" + n.upper()[:15], real(n)) for n in REAL]
    sets = (("A", MP.SET_A), ("B", MP.SET_B))
    for label, colors in sets:
        for (a1, s1), (a2, s2) in ((("hue", 1), ("chroma", 1)), (("hue", 1), ("chroma", -1)), (("hue", -1), ("chroma", 1)),
                                   (("hue", 1), ("brightness", 1)), (("hue", 1), ("brightness", -1)),
                                   (("chroma", 1), ("brightness", 1)), (("chroma", -1), ("brightness", 1))):
            tag = f"P{a1[:2].upper()}{'P' if s1 > 0 else 'M'}{a2[:2].upper()}{'P' if s2 > 0 else 'M'}{label}"
            out.append(control(tag, bl((colors, a1, s1), (colors, a2, s2))))
        for s in (1, -1):
            out.append(control(f"PALL{'P' if s > 0 else 'M'}{label}", bl(*((colors, a, s) for a in MP.ATTR))))
    for attr in MP.ATTR:
        for s in (1, -1):
            out.append(control(f"PAB{attr[:2].upper()}{'P' if s > 0 else 'M'}", bl((MP.SET_A, attr, s), (MP.SET_B, attr, s))))
    for tag, part, grade in (("PHUPA-GM90", (MP.SET_A, "hue", 1), {"midtone": (90, 40, 0)}),
                             ("PCHPB-GH0", (MP.SET_B, "chroma", 1), {"shadows": (0, 40, 0)}),
                             ("PBRPA-GS180", (MP.SET_A, "brightness", 1), {"highlights": (180, 40, 0)}),
                             ("PHUPB-GM270", (MP.SET_B, "hue", 1), {"midtone": (270, 15, 0)})):
        out.append(control(tag, bl(part), grade))
    for tag, part, curve in (("PHUPA-CS10", (MP.SET_A, "hue", 1), "S10"), ("PCHPB-CG125", (MP.SET_B, "chroma", 1), "G125"),
                             ("PCHMA-CLIFT", (MP.SET_A, "chroma", -1), "LIFT")):
        out.append(control(tag, bl(part), curve=MP.curve_from(curves[curve])))
    out.append(control("PGH0-GS180", grade={"shadows": (0, 40, 0), "highlights": (180, 40, 0)}))
    out.append(control("PGM90-GH270", grade={"midtone": (90, 40, 0), "shadows": (270, 40, 0)}))
    out.append(control("PG3-15", grade={"shadows": (0, 15, 0), "midtone": (90, 15, 0), "highlights": (180, 15, 0)}))
    out.append(control("PCS10-GM90", grade={"midtone": (90, 40, 0)}, curve=MP.curve_from(curves["S10"])))
    rng = random.Random(SEED2)
    for i in range(REALISTIC):
        tag = f"RND{i:03d}"
        out.append((tag, np3.serialize(realistic_control(tag, rng))))
    return out


def colors() -> list[tuple[str, bytes]]:
    """Each blender color separately and grading along 8 directions.

    In the first pack the sliders moved set A or B as a whole, so the boundary between the
    colors of a set was not measured. Grading there was only along 0/90/180/270 degrees:
    the double angle is invisible. Grading probes already shot in the first pack on these
    frames are not repeated.
    """
    def control(tag: str, blender=None, grade=None) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, blender=blender or {}, grade=grade or {}))

    out = [control("NEUTRAL")]
    for c in np3.COLORS:
        for attr in MP.ATTR:
            for sign in (1, -1):
                v = [0, 0, 0]
                v[MP.ATTR.index(attr)] = sign * COLOR_LEVEL
                out.append(control(f"C{c[:3].upper()}{attr[:2].upper()}{'P' if sign > 0 else 'M'}", {c: tuple(v)}))
    for zone, z in np3.ZONE_TAG.items():
        for hue in GRADE_HUES3:
            for chroma in GRADE_CHROMA3:
                if hue in GRADE_HUES and chroma in GRADE_CHROMA:
                    continue
                out.append(control(f"G{z}{hue}-{chroma}", grade={zone: (hue, chroma, 0)}))
    return out


def colors_sa() -> list[tuple[str, bytes]]:
    """Probes for additional blender training on sky and bright colors.

    Sets A/B at 20/40/60 (as data/sweep.npz) and single colors at 40 (as data/sweep3.npz):
    the model learns on new frames with the same functions. Strong +-100 values and finished
    profiles are not part of training, they are a check: the model learned up to +-60, and the
    fit runs into the sky at blue brightness -20..-50.
    """
    def control(tag: str, blender=None) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, blender=blender or {}))

    out = [control("NEUTRAL")]
    for attr in MP.ATTR:
        for v in LEVELS:
            for sign, s in ((1, "P"), (-1, "M")):
                for label, members in (("A", MP.SET_A), ("B", MP.SET_B)):
                    out.append(control(f"{attr[:2].upper()}{s}{v}{label}", MP.blender(members, attr, sign * v)))
    out += [p for p in colors() if p[0].startswith("C")]
    for c in STRONG:
        for attr in ("chroma", "brightness"):
            for sign in (1, -1):
                v = [0, 0, 0]
                v[MP.ATTR.index(attr)] = sign * 100
                out.append(control(f"S{c[:3].upper()}{attr[:2].upper()}{'P' if sign > 0 else 'M'}", {c: tuple(v)}))
    for i, name in enumerate(SA_REAL):
        out.append((f"R-{i}", open(strength.locate(name)[0], "rb").read()))
    return out


def full_range() -> list[tuple[str, bytes]]:
    """Probes past +-60 for a model of the whole slider range.

    Sets A/B at 80 and 100 continue the 20/40/60 set probes of colors_sa on the same frames (the per-unit
    response is learned per level, so the nonlinearity past 60 becomes visible); every color alone at +-100
    (prefix X; colors_sa had only blue/cyan/orange/red chroma and brightness as S*) for the shares at the
    extreme; zone grading chroma 60/80/100 on eight hues at Blending 50 / Balance 0 (the color probes stop at
    40, zones8 has 80 only on the grid hues); random recipes with sliders up to +-100 are validation.
    """
    def control(tag: str, blender=None, grade=None) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, blender=blender or {}, grade=grade or {}))

    out = [control("NEUTRAL")]
    for attr in MP.ATTR:
        for v in RANGE_LEVELS:
            for sign, s in ((1, "P"), (-1, "M")):
                for label, members in (("A", MP.SET_A), ("B", MP.SET_B)):
                    out.append(control(f"{attr[:2].upper()}{s}{v}{label}", MP.blender(members, attr, sign * v)))
    for c in np3.COLORS:
        for attr in MP.ATTR:
            for sign in (1, -1):
                v = [0, 0, 0]
                v[MP.ATTR.index(attr)] = sign * 100
                out.append(control(f"X{c[:3].upper()}{attr[:2].upper()}{'P' if sign > 0 else 'M'}", {c: tuple(v)}))
    for zone, z in np3.ZONE_TAG.items():
        for hue in GRADE_HUES3:
            for chroma in RANGE_GRADE_CHROMA:
                out.append(control(f"G{z}{hue}-{chroma}", grade={zone: (hue, chroma, 0)}))
    rng = random.Random(SEED14)
    for i in range(RANGE_RANDOM):
        blend = {}
        for c in rng.sample(np3.COLORS, rng.randint(2, 5)):
            blend[c] = tuple(rng.choice((-1, 1)) * rng.randint(40, 100) if rng.random() < 0.6 else rng.randint(-30, 30)
                             for _ in range(3))
        grade = {zone: (rng.randrange(0, 360, 15), rng.randint(30, 100), 0)
                 for zone in rng.sample(list(np3.ZONE_TAG), rng.randint(0, 2))}
        out.append(control(f"V-{i}", blend, grade))
    return out


def chart(width=1920, height=1200) -> str:
    """Oklab hue varies continuously along the horizontal, bands of lightness and chroma along the vertical.

    The blender color boundary is visible to fractions of a degree: each pixel column is its own
    hue, not a patch of 15 degrees. A gray scale at the bottom.
    """
    margin, gap = 40, 8
    rows = [(L, k) for L in CHART_L for k in CHART_K]
    band = (height - 2 * margin) // (len(rows) + 1)
    img = np.full((height, width, 3), 0.18)
    xs = np.arange(width - 2 * margin)
    hues = 2 * math.pi * xs / len(xs) * 375 / 360           # slightly more than a full turn: the seam is visible on both sides
    for r, (L, k) in enumerate(rows):
        lin = np.stack([C.oklab_to_linear(np.array([L, c * math.cos(h), c * math.sin(h)]))
                        for h in hues for c in [MP.max_chroma(L, h) * k]])
        y = margin + r * band
        img[y:y + band - gap, margin:width - margin] = C.linear_to_srgb(np.clip(lin, 0, 1))[None]
    y = margin + len(rows) * band
    img[y:y + band - gap, margin:width - margin] = (xs / (len(xs) - 1))[None, :, None]
    os.makedirs(CHART, exist_ok=True)
    path = os.path.join(CHART, "hue_chart.png")
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)
    return path


def tools() -> list[tuple[str, bytes]]:
    """The remaining Flexible Color tools: singly, in pairs and in random recipes for validation."""
    def control(tag: str, **kw) -> tuple[str, bytes]:
        c = MP.neutral("NPF-" + tag, **{k: v for k, v in kw.items() if k != "clarity"})
        c.clarity = kw.get("clarity", 0)
        return tag, np3.serialize(c)

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v))

    s10 = MP.curve_from(lambda x: x - .1 * math.sin(2 * math.pi * x))
    out = [control("NEUTRAL")]
    for name in TONE + ("saturation",):
        for level in TOOL_LEVELS:
            for v in (level, -level):
                out.append(control(f"{name[:3].upper()}{sign(v)}", **{name: v}))
    for zone, z in np3.ZONE_TAG.items():
        for v in (50, -50, 100, -100):
            out.append(control(f"GB{z}{sign(v)}", grade={zone: (0, 0, v)}))
        out.append(control(f"GB{z}P50-C25", grade={zone: (45, 25, 50)}))
    toned = {"shadows": (225, 40, 0), "midtone": (45, 40, 0), "highlights": (135, 40, 0)}
    for zone, z in np3.ZONE_TAG.items():
        for v in (0, 25, 75, 100):
            out.append(control(f"BLD{v}{z}", grade={zone: toned[zone]}, blending=v))
        for v in (-100, -50, 50, 100):
            out.append(control(f"BAL{sign(v)}{z}", grade={zone: toned[zone]}, balance=v))
    for v in (2, -2, 5, -5):
        out.append(control(f"CLA{sign(v)}", clarity=v))
    set_a = {c: (0, 40, 0) for c in MP.SET_A}
    set_b = {c: (0, 0, 40) for c in MP.SET_B}
    out += [control("X-CONP50-SATP50", contrast=50, saturation=50),
            control("X-SATP50-CHPA", saturation=50, blender=set_a),
            control("X-SATM50-GM45", saturation=-50, grade={"midtone": (45, 40, 0)}),
            control("X-CONP50-GM225", contrast=50, grade={"midtone": (225, 40, 0)}),
            control("X-HIGM50-SHAP50", highlights=-50, shadows=50),
            control("X-WHIM50-BLAP50", white=-50, black=50),
            control("X-SATP50-CS10", saturation=50, curve=s10),
            control("X-CONM50-BRPB", contrast=-50, blender=set_b)]
    rng = random.Random(SEED4)
    def v(scale=25, p=.5) -> int:
        return max(-100, min(100, round(rng.gauss(0, scale)))) if rng.random() < p else 0
    for i in range(TOOLS_RANDOM):
        kw = {"blender": {c: (v(20), v(20), v(20)) for c in np3.COLORS},
              "grade": {z: (rng.randint(0, 359), rng.randint(0, 30), v(25, .4)) for z in np3.ZONES if rng.random() < .6},
              "saturation": v(25, .6), "blending": rng.choice((50, 50, rng.randint(0, 100))), "balance": v(30, .3)}
        if i % 2:
            a, b = rng.uniform(-.06, .06), rng.uniform(.85, 1.15)
            kw["curve"] = MP.curve_from(lambda x, a=a, b=b: x ** b - a * math.sin(2 * math.pi * x))
        else:
            kw.update({name: v(30, .6) for name in TONE})
        out.append(control(f"RT{i:02d}", **kw))
    return out


def zones() -> list[tuple[str, bytes]]:
    """Zone brightness with hard or shifted zone masks: the regime the fit runs into.

    The tools pack measured zone brightness only at Blending 50 / Balance 0, and Blending /
    Balance only with zone color. A check against NX (2026-11-23, renders/sweep/nxcheck) showed
    the model is off by 2-3 dE when strong zone brightness meets Blending 0-4, while each alone
    is within 1 dE. Probes: brightness x Blending, brightness x Balance (at 50 and at 5), color +
    brightness at hard masks, the fitted shadows -100 / midtone +67 / highlights -6 combination
    at several Blending / Balance values, and random recipes in the regime for validation.
    """
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v))

    out = [control("NEUTRAL")]
    for zone, z in np3.ZONE_TAG.items():
        for v in (-100, -50, 50, 100):
            for b in (0, 10, 25, 100):
                out.append(control(f"ZB{z}{sign(v)}B{b}", grade={zone: (0, 0, v)}, blending=b))
        for v in (-100, 100):
            out.append(control(f"ZB{z}{sign(v)}B50", grade={zone: (0, 0, v)}))
            for bal in (-50, 50):
                out.append(control(f"ZB{z}{sign(v)}L{sign(bal)}", grade={zone: (0, 0, v)}, balance=bal))
            for bal in (-20, 20):
                out.append(control(f"ZB{z}{sign(v)}B5L{sign(bal)}", grade={zone: (0, 0, v)}, blending=5, balance=bal))
    toned = {"shadows": (225, 40), "midtone": (45, 40), "highlights": (135, 40)}
    for zone, z in np3.ZONE_TAG.items():
        for b in (0, 25):
            for v in (-60, 60):
                out.append(control(f"ZC{z}{sign(v)}B{b}", grade={zone: (*toned[zone], v)}, blending=b))
    fitted = {"shadows": (118, 5, -100), "midtone": (41, 5, 67), "highlights": (54, 1, -6)}
    for b in (0, 4, 10, 25, 50):
        for bal in (-14, 0):
            out.append(control(f"ZFITB{b}L{sign(bal) if bal else 0}", grade=fitted, blending=b, balance=bal))
    rng = random.Random(SEED6)
    for i in range(12):
        grade = {zz: (rng.randint(0, 359), rng.randint(0, 30), rng.randint(-100, 100))
                 for zz in np3.ZONES if rng.random() < .8}
        blender = {c: tuple(max(-60, min(60, round(rng.gauss(0, 15)))) for _ in range(3)) for c in np3.COLORS}
        out.append(control(f"ZR{i:02d}", grade=grade, blender=blender, blending=rng.randint(0, 40),
                           balance=max(-100, min(100, round(rng.gauss(0, 20)))),
                           saturation=max(-100, min(100, round(rng.gauss(0, 20))))))
    names = [t for t, _ in out]
    assert len(names) == len(set(names)) and all(len("NPF-" + t) <= 19 for t in names)
    return out


def zones2() -> list[tuple[str, bytes]]:
    """The Blending x Balance grid: the zones pack showed the two do not add up at hard masks.

    Zone brightness +-100 and zone color (chroma 40) on every Blending x Balance cell (Balance 0
    cells are in the zones pack), fit-like combos with Balance, random recipes over the whole
    Blending / Balance range for validation.
    """
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v))

    out = [control("NEUTRAL")]
    toned = {"shadows": (225, 40), "midtone": (45, 40), "highlights": (135, 40)}
    for zone, z in np3.ZONE_TAG.items():
        for b in GRID_BLENDINGS:
            for bal in GRID_BALANCES:
                for v in (100, -100):
                    out.append(control(f"Q{z}{'P' if v > 0 else 'M'}B{b}L{sign(bal)}", grade={zone: (0, 0, v)},
                                       blending=b, balance=bal))
                if abs(bal) in (20, 50) or b == 0:
                    out.append(control(f"QC{z}B{b}L{sign(bal)}", grade={zone: (*toned[zone], 0)}, blending=b, balance=bal))
        for b in (0, 10, 25, 100):
            out.append(control(f"QC{z}B{b}L0", grade={zone: (*toned[zone], 0)}, blending=b))
    fitted = {"shadows": (118, 5, -100), "midtone": (41, 5, 67), "highlights": (54, 1, -6)}
    for b in (0, 4, 10):
        for bal in (-30, -14, 14):
            out.append(control(f"QFITB{b}L{sign(bal)}", grade=fitted, blending=b, balance=bal))
    rng = random.Random(SEED7)
    for i in range(12):
        grade = {zz: (rng.randint(0, 359), rng.randint(0, 30), rng.randint(-100, 100))
                 for zz in np3.ZONES if rng.random() < .8}
        blender = {c: tuple(max(-60, min(60, round(rng.gauss(0, 15)))) for _ in range(3)) for c in np3.COLORS}
        out.append(control(f"QR{i:02d}", grade=grade, blender=blender, blending=rng.randint(0, 100),
                           balance=rng.randint(-100, 100), saturation=max(-100, min(100, round(rng.gauss(0, 20))))))
    names = [t for t, _ in out]
    assert len(names) == len(set(names)) and all(len("NPF-" + t) <= 19 for t in names)
    return out


def zones3() -> list[tuple[str, bytes]]:
    """Densifies the zones2 grid where it was not enough (2026-11-23 cross-validation).

    Zone brightness: Balance +-35 and +-75 on every Blending level (the 50..100 gap is nonlinear).
    Zone color: four hues (0/90/180/270, chroma 40) on Blending {0, 25, 50, 100} x Balance
    {-75, 0, 75}, so the color shift can be learned across hues, not for one hue per zone.
    Two zones at once (additivity) and random recipes over the full range for validation.
    """
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v))

    out = [control("NEUTRAL")]
    for zone, z in np3.ZONE_TAG.items():
        for b in GRID_BLENDINGS:
            for bal in (-75, -35, 35, 75):
                for v in (100, -100):
                    out.append(control(f"R{z}{'P' if v > 0 else 'M'}B{b}L{sign(bal)}", grade={zone: (0, 0, v)},
                                       blending=b, balance=bal))
        for b in (0, 25, 50, 100):
            for bal in (-75, 0, 75):
                if b == 50 and bal == 0:
                    continue
                for hue in (0, 90, 180, 270):
                    out.append(control(f"RC{z}{hue}B{b}L{sign(bal) if bal else 0}", grade={zone: (hue, 40, 0)},
                                       blending=b, balance=bal))
    pairs_ = (("shadows", "midtone"), ("midtone", "highlights"), ("shadows", "highlights"))
    for a, c in pairs_:
        for b, bal in ((0, 0), (0, 50), (25, -50), (100, 75)):
            for vs in ((100, 100), (100, -100)):
                tag = f"RP{np3.ZONE_TAG[a]}{np3.ZONE_TAG[c]}{'S' if vs[1] > 0 else 'O'}B{b}L{sign(bal) if bal else 0}"
                out.append(control(tag, grade={a: (0, 0, vs[0]), c: (0, 0, vs[1])}, blending=b, balance=bal))
    rng = random.Random(SEED8)
    for i in range(16):
        grade = {zz: (rng.randint(0, 359), rng.randint(0, 30), rng.randint(-100, 100))
                 for zz in np3.ZONES if rng.random() < .8}
        blender = {c: tuple(max(-60, min(60, round(rng.gauss(0, 15)))) for _ in range(3)) for c in np3.COLORS}
        out.append(control(f"RR{i:02d}", grade=grade, blender=blender, blending=rng.randint(0, 100),
                           balance=rng.randint(-100, 100), saturation=max(-100, min(100, round(rng.gauss(0, 20))))))
    names = [t for t, _ in out]
    assert len(names) == len(set(names)) and all(len("NPF-" + t) <= 19 for t in names)
    return out


def zones4() -> list[tuple[str, bytes]]:
    """The remainder after zones3 (2026-11-23): extreme Balance at hard masks and two-zone interaction.

    Zone brightness +-100 at Balance +-85/+-95 for Blending 0/10/25, plus +-50 at +-85 / Blending 0
    (linearity where a zone collapses). Zone color at four hues on Blending 0/25 x Balance
    +-85/+-100. Two zones at once (all sign combinations) on Blending 0/10/25 x Balance
    -75/-35/0/35/75, with a half-strength check at two cells. Random recipes in the hard-mask,
    extreme-Balance corner for validation.
    """
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v))

    out = [control("NEUTRAL")]
    for zone, z in np3.ZONE_TAG.items():
        for b in (0, 10, 25):
            for bal in (-95, -85, 85, 95):
                for v in (100, -100):
                    out.append(control(f"X{z}{'P' if v > 0 else 'M'}B{b}L{sign(bal)}", grade={zone: (0, 0, v)},
                                       blending=b, balance=bal))
        for bal in (-85, 85):
            for v in (50, -50):
                out.append(control(f"X{z}{'P' if v > 0 else 'M'}50B0L{sign(bal)}", grade={zone: (0, 0, v)},
                                   blending=0, balance=bal))
        for b in (0, 25):
            for bal in (-100, -85, 85, 100):
                for hue in (0, 90, 180, 270):
                    out.append(control(f"XC{z}{hue}B{b}L{sign(bal)}", grade={zone: (hue, 40, 0)}, blending=b, balance=bal))
    pairs_ = (("shadows", "midtone"), ("midtone", "highlights"), ("shadows", "highlights"))
    signs = ((100, 100), (100, -100), (-100, 100), (-100, -100))
    for a, c in pairs_:
        za, zc = np3.ZONE_TAG[a], np3.ZONE_TAG[c]
        for va, vc in signs:
            st = ("P" if va > 0 else "M") + ("P" if vc > 0 else "M")
            for b in (0, 10, 25):
                for bal in (-75, -35, 0, 35, 75):
                    out.append(control(f"XP{za}{zc}{st}B{b}L{sign(bal) if bal else 0}",
                                       grade={a: (0, 0, va), c: (0, 0, vc)}, blending=b, balance=bal))
            for b, bal in ((0, 0), (10, 35)):
                out.append(control(f"XQ{za}{zc}{st}B{b}L{sign(bal) if bal else 0}",
                                   grade={a: (0, 0, va // 2), c: (0, 0, vc // 2)}, blending=b, balance=bal))
    rng = random.Random(SEED9)
    for i in range(16):
        grade = {zz: (rng.randint(0, 359), rng.randint(0, 30), rng.randint(-100, 100))
                 for zz in np3.ZONES if rng.random() < .8}
        blender = {c: tuple(max(-60, min(60, round(rng.gauss(0, 15)))) for _ in range(3)) for c in np3.COLORS}
        bal = rng.choice((-1, 1)) * rng.randint(60, 100)
        out.append(control(f"XR{i:02d}", grade=grade, blender=blender, blending=rng.randint(0, 30),
                           balance=bal, saturation=max(-100, min(100, round(rng.gauss(0, 20))))))
    names = [t for t, _ in out]
    assert len(names) == len(set(names)) and all(len("NPF-" + t) <= 19 for t in names)
    return out


def zones5() -> list[tuple[str, bytes]]:
    """The remainder after zones4 (2026-11-23): zone color by hue and chroma, color + brightness in one zone.

    Zone color (chroma 40) at the four in-between hues 45/135/225/315 on Blending 0/10/25/50/100 x
    Balance -75/0/75 plus Blending 0/25 x Balance +-85/+-100, and the four zones3 hues at Blending 10.
    Chroma 15 and 80 at four hues on four cells (chroma linearity). Color and brightness +-100 in the
    same zone at four hues on the hard-mask, extreme-Balance corner and two reference cells. Random
    recipes over the whole range and in the corner for validation.
    """
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v)) if v else "0"

    out = [control("NEUTRAL")]
    for zone, z in np3.ZONE_TAG.items():
        cells = [(b, bal) for b in (0, 10, 25, 50, 100) for bal in (-75, 0, 75) if (b, bal) != (50, 0)]
        cells += [(b, bal) for b in (0, 25) for bal in (-100, -85, 85, 100)]
        for b, bal in cells:
            for hue in (45, 135, 225, 315):
                out.append(control(f"YC{z}{hue}B{b}L{sign(bal)}", grade={zone: (hue, 40, 0)}, blending=b, balance=bal))
        for bal in (-75, 0, 75):
            for hue in (0, 90, 180, 270):
                out.append(control(f"YC{z}{hue}B10L{sign(bal)}", grade={zone: (hue, 40, 0)}, blending=10, balance=bal))
        for ch, c in ((15, "L"), (80, "U")):
            for b, bal in ((0, 0), (25, -75), (0, 85), (50, 0)):
                for hue in (0, 90, 180, 270):
                    out.append(control(f"Y{c}{z}{hue}B{b}L{sign(bal)}", grade={zone: (hue, ch, 0)},
                                       blending=b, balance=bal))
        for v in (100, -100):
            for b, bal in ((0, -100), (0, -85), (0, 85), (0, 100), (10, -95), (10, 95), (0, 0), (25, 0)):
                for hue in (0, 90, 180, 270):
                    out.append(control(f"YB{z}{hue}{'P' if v > 0 else 'M'}B{b}L{sign(bal)}",
                                       grade={zone: (hue, 40, v)}, blending=b, balance=bal))
    rng = random.Random(SEED10)
    for i in range(32):
        corner = i >= 16
        grade = {zz: (rng.randint(0, 359), rng.randint(0, 60), rng.randint(-100, 100))
                 for zz in np3.ZONES if rng.random() < .8}
        blender = {c: tuple(max(-60, min(60, round(rng.gauss(0, 15)))) for _ in range(3)) for c in np3.COLORS}
        b = rng.randint(0, 15) if corner else rng.randint(0, 100)
        bal = rng.choice((-1, 1)) * rng.randint(80, 100) if corner else rng.randint(-100, 100)
        out.append(control(f"YR{i:02d}", grade=grade, blender=blender, blending=b, balance=bal,
                           saturation=max(-100, min(100, round(rng.gauss(0, 20))))))
    names = [t for t, _ in out]
    assert len(names) == len(set(names)) and all(len("NPF-" + t) <= 19 for t in names)
    return out


ZONE6_COMBOS = {"a": (45, 45), "b": (225, 225), "c": (0, 180), "d": (90, 270)}     # hue pairs of zones6
ZONE6_TRIPLES = {"a": (45, 45, 45), "b": (225, 45, 135), "c": (0, 120, 240), "d": (180, 0, 180)}


def zones6() -> list[tuple[str, bytes]]:
    """Several zones at once (2026-11-23): the remainder after zones5 grows with the total chroma.

    Color (chroma 40) in two zones at once, four hue pairs (same hue twice, opposite, crossed) on
    Blending 0/10/25/50/100 x Balance -75/0/75; all three zones on eight cells; chroma 20 and 60 in
    pairs on three cells; color in one zone with brightness +-100 in another on four cells. Random
    recipes: half with zone grading only (all three zones, chroma up to 60), half with blender and
    Saturation as well.
    """
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v)) if v else "0"

    pairs_ = (("shadows", "midtone"), ("midtone", "highlights"), ("shadows", "highlights"))
    T = np3.ZONE_TAG
    out = [control("NEUTRAL")]
    cells = [(b, bal) for b in (0, 10, 25, 50, 100) for bal in (-75, 0, 75)]
    for a, c in pairs_:
        for code, (ha, hc) in ZONE6_COMBOS.items():
            for b, bal in cells:
                out.append(control(f"WC{T[a]}{T[c]}{code}B{b}L{sign(bal)}", grade={a: (ha, 40, 0), c: (hc, 40, 0)},
                                   blending=b, balance=bal))
    for a, c in pairs_:
        for code in ("a", "c"):
            ha, hc = ZONE6_COMBOS[code]
            for ch in (20, 60):
                for b, bal in ((0, 0), (50, 0), (25, 75)):
                    out.append(control(f"WK{T[a]}{T[c]}{code}{ch}B{b}L{sign(bal)}",
                                       grade={a: (ha, ch, 0), c: (hc, ch, 0)}, blending=b, balance=bal))
    for code, hues in ZONE6_TRIPLES.items():
        for b, bal in ((0, 0), (10, 0), (25, 0), (50, 0), (100, 0), (0, -75), (0, 75), (25, -75)):
            out.append(control(f"WT{code}B{b}L{sign(bal)}", grade={z: (h, 40, 0) for z, h in zip(np3.ZONES, hues)},
                               blending=b, balance=bal))
    for zc in np3.ZONES:
        for zb in np3.ZONES:
            if zb == zc:
                continue
            for v in (100, -100):
                for code, h in (("a", 45), ("b", 225)):
                    for b, bal in ((0, 0), (50, 0), (25, -75), (10, 95)):
                        out.append(control(f"WX{T[zc]}{T[zb]}{'P' if v > 0 else 'M'}{code}B{b}L{sign(bal)}",
                                           grade={zc: (h, 40, 0), zb: (0, 0, v)}, blending=b, balance=bal))
    rng = random.Random(SEED11)
    for i in range(48):
        grade = {z: (rng.randint(0, 359), rng.randint(10, 60), rng.randint(-100, 100) if rng.random() < .7 else 0)
                 for z in np3.ZONES}
        kw = dict(grade=grade, blending=rng.randint(0, 100), balance=rng.randint(-100, 100))
        if i >= 24:
            kw["blender"] = {c: tuple(max(-60, min(60, round(rng.gauss(0, 15)))) for _ in range(3)) for c in np3.COLORS}
            kw["saturation"] = max(-100, min(100, round(rng.gauss(0, 20))))
        out.append(control(f"WR{i:02d}", **kw))
    names = [t for t, _ in out]
    assert len(names) == len(set(names)) and all(len("NPF-" + t) <= 19 for t in names)
    return out


def zones7() -> list[tuple[str, bytes]]:
    """Zone color between the measured Balance columns (2026-11-23): zones6 showed that NX adds the zones
    up, and that the model's error on recipes comes from color at Balance +-20/+-50, which had only one
    hue per zone (zones2) and was interpolated between -75, 0 and 75 (1.1-1.9 dE against 0.8-0.9).

    Zone color (chroma 40) at all eight GRADE hues on Blending 0/10/25/50/100 x Balance -50/-20/20/50;
    two zones at once at Balance +-50 (validation of the sum); random recipes with Balance within
    +-65, half with zone grading only.
    """
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v)) if v else "0"

    T = np3.ZONE_TAG
    out = [control("NEUTRAL")]
    for zone, z in T.items():
        for b in (0, 10, 25, 50, 100):
            for bal in (-50, -20, 20, 50):
                for hue in range(0, 360, 45):
                    out.append(control(f"VC{z}{hue}B{b}L{sign(bal)}", grade={zone: (hue, 40, 0)}, blending=b, balance=bal))
    for a, c in (("shadows", "midtone"), ("midtone", "highlights"), ("shadows", "highlights")):
        for code in ("a", "c"):
            ha, hc = ZONE6_COMBOS[code]
            for b in (0, 25):
                for bal in (-50, 50):
                    out.append(control(f"VP{T[a]}{T[c]}{code}B{b}L{sign(bal)}", grade={a: (ha, 40, 0), c: (hc, 40, 0)},
                                       blending=b, balance=bal))
    rng = random.Random(SEED12)
    for i in range(32):
        grade = {z: (rng.randint(0, 359), rng.randint(10, 60), rng.randint(-100, 100) if rng.random() < .7 else 0)
                 for z in np3.ZONES}
        kw = dict(grade=grade, blending=rng.randint(0, 100), balance=rng.choice((-1, 1)) * rng.randint(10, 65))
        if i >= 16:
            kw["blender"] = {c: tuple(max(-60, min(60, round(rng.gauss(0, 15)))) for _ in range(3)) for c in np3.COLORS}
            kw["saturation"] = max(-100, min(100, round(rng.gauss(0, 20))))
        out.append(control(f"VR{i:02d}", **kw))
    names = [t for t, _ in out]
    assert len(names) == len(set(names)) and all(len("NPF-" + t) <= 19 for t in names)
    return out


def zones8() -> list[tuple[str, bytes]]:
    """High zone chroma over the grid (2026-11-23): after zones7 the error of recipes grows with chroma, and
    the chroma term (zones5, four cells) explained chroma 80 much better per cell (0.82) than shared (1.20).

    Chroma 80 at four hues on Blending 0/10/25/50/100 x Balance -75/-50/-20/0/20/50/75 (without the
    zones5 cells); chroma 60 at hues 45/225 on Blending 0/25/50/100 x Balance -50/0/50 (the form of
    the term and hues between); random recipes with chroma 40-80 in all three zones.
    """
    def control(tag: str, **kw) -> tuple[str, bytes]:
        return tag, np3.serialize(MP.neutral("NPF-" + tag, **kw))

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v)) if v else "0"

    out = [control("NEUTRAL")]
    for zone, z in np3.ZONE_TAG.items():
        for b in (0, 10, 25, 50, 100):
            for bal in (-75, -50, -20, 0, 20, 50, 75):
                if (b, bal) in ((0, 0), (25, -75), (50, 0)):
                    continue
                for hue in (0, 90, 180, 270):
                    out.append(control(f"UU{z}{hue}B{b}L{sign(bal)}", grade={zone: (hue, 80, 0)}, blending=b, balance=bal))
        for b in (0, 25, 50, 100):
            for bal in (-50, 0, 50):
                for hue in (45, 225):
                    out.append(control(f"US{z}{hue}B{b}L{sign(bal)}", grade={zone: (hue, 60, 0)}, blending=b, balance=bal))
    rng = random.Random(SEED13)
    for i in range(32):
        grade = {z: (rng.randint(0, 359), rng.randint(40, 80), rng.randint(-100, 100) if rng.random() < .5 else 0)
                 for z in np3.ZONES}
        out.append(control(f"UR{i:02d}", grade=grade, blending=rng.randint(0, 100), balance=rng.randint(-100, 100)))
    names = [t for t, _ in out]
    assert len(names) == len(set(names)) and all(len("NPF-" + t) <= 19 for t in names)
    return out


def detail() -> list[tuple[str, bytes]]:
    """Detail tools singly, in pairs, at default values and on top of the curve and contrast.

    NEUTRAL-B repeats NEUTRAL: the difference of two exports gives NX noise at full size.
    Each probe's base is the pack profile with the same settings without detail (detail.collect).
    """
    def control(tag: str, sharpening=0, mid_sharpening=0, clarity=0, **kw) -> tuple[str, bytes]:
        c = MP.neutral("NPF-" + tag, **kw)
        c.sharpening, c.mid_sharpening, c.clarity = sharpening, mid_sharpening, clarity
        return tag, np3.serialize(c)

    def sign(v: int) -> str:
        return ("P" if v > 0 else "M") + str(abs(v))

    s10 = MP.curve_from(lambda x: x - .1 * math.sin(2 * math.pi * x))
    out = [control("NEUTRAL"), control("NEUTRAL-B")]
    out += [control(f"SHA{sign(v)}", sharpening=v) for v in (1, 3, 6, 9, -2, -3)]
    out += [control(f"MID{sign(v)}", mid_sharpening=v) for v in (1, 2, 5, -2, -5)]
    out += [control(f"CLA{sign(v)}", clarity=v) for v in (1, 2, 5, -2, -5)]
    out += [control("X-S3-M2", sharpening=3, mid_sharpening=2),
            control("X-S3-C2", sharpening=3, clarity=2),
            control("X-M2-C2", mid_sharpening=2, clarity=2),
            control("X-S3-M2-C2", sharpening=3, mid_sharpening=2, clarity=2),
            control("X-DEFAULT", sharpening=2, mid_sharpening=1, clarity=.5)]
    out += [control("CS10", curve=s10),
            control("X-CLA5-CS10", clarity=5, curve=s10),
            control("X-SHA6-CS10", sharpening=6, curve=s10),
            control("X-MID5-CS10", mid_sharpening=5, curve=s10),
            control("CONP50", contrast=50),
            control("X-CLA5-CONP50", clarity=5, contrast=50)]
    return out


def main():
    if sys.argv[1:] == ["pilot"]:
        print(pack("pilot", ["DSC_4860", "DSC_6203"], pilot()))
    elif sys.argv[1:] == ["full"]:
        print(pack("full", list(FRAMES), full()))
    elif sys.argv[1:] == ["colors"]:
        print(pack("colors", list(FRAMES_V1), colors()))
    elif sys.argv[1:] == ["tools"]:
        print(pack("tools", list(FRAMES_V1), tools()))
    elif sys.argv[1:] == ["colors-sa"]:
        print(pack("colors_sa", list(SA_FRAMES), colors_sa()))
    elif sys.argv[1:] == ["zones"]:
        print(pack("zones", list(SA_FRAMES), zones()))
    elif sys.argv[1:] == ["zones2"]:
        print(pack("zones2", list(ZONES2_FRAMES), zones2()))
    elif sys.argv[1:] == ["zones3"]:
        print(pack("zones3", list(ZONES2_FRAMES), zones3()))
    elif sys.argv[1:] == ["zones4"]:
        print(pack("zones4", list(ZONES2_FRAMES), zones4()))
    elif sys.argv[1:] == ["zones5"]:
        print(pack("zones5", list(ZONES2_FRAMES), zones5()))
    elif sys.argv[1:] == ["zones6"]:
        print(pack("zones6", list(ZONES2_FRAMES), zones6()))
    elif sys.argv[1:] == ["zones7"]:
        print(pack("zones7", list(ZONES2_FRAMES), zones7()))
    elif sys.argv[1:] == ["zones8"]:
        print(pack("zones8", list(ZONES2_FRAMES), zones8()))
    elif sys.argv[1:] == ["range"]:
        print(pack("range", list(SA_FRAMES), full_range(), link=True))
    elif sys.argv[1:] == ["detail"]:
        print(pack("detail", list(DETAIL_FRAMES), detail()))
    elif sys.argv[1:] == ["chart"]:
        print(chart())
    elif sys.argv[1:2] == ["chart-pack"] and len(sys.argv) == 3:
        print(pack("chart_colors", [sys.argv[2]], colors()))
    elif sys.argv[1:] == ["adl"]:
        print(adl_pack())
    elif sys.argv[1:2] == ["extract"]:
        extract(*sys.argv[2:3])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
