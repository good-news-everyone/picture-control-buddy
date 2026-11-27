"""Build the 34 SA pairs (match.prepared: renders/sa/*.NEF + renders/sa/done/*.jpg) into SA_PAIRS as <frame>.npz.
Without dcraw_emu (the Cowork VM) pass --rawpy: the same LibRaw call through rawpy (x within 0.1% of dcraw_emu)."""
import glob, os, shutil, sys
from common import ROOT, match, np
if "--rawpy" in sys.argv:
    import rawpy, rawdev
    def develop(raw):
        with rawpy.imread(raw) as r:
            a = r.postprocess(use_camera_wb=True, output_color=rawpy.ColorSpace.raw, output_bps=16, gamma=(1, 1),
                              no_auto_bright=True, half_size=True, user_flip=0, adjust_maximum_thr=0.0)   # -c 0
        return a.astype(np.float32) / 65535
    rawdev.develop = develop
OUT = os.environ.get("SA_PAIRS", os.path.join(ROOT, "_local", "research", "startbank", "pairs"))
match.CACHE = os.path.join(OUT, "cache")
os.makedirs(OUT, exist_ok=True)
for nef in sorted(glob.glob(f"{ROOT}/renders/sa/*.NEF")):
    n = os.path.basename(nef)[:-4]
    if os.path.exists(f"{OUT}/{n}.npz"):
        continue
    r = match.prepared(nef, f"{ROOT}/renders/sa/done/{n}.jpg")
    assert not match.edit_gain(nef, f"{ROOT}/renders/sa/done/{n}.jpg")[1], "the SA targets are As Shot"
    shutil.copy(glob.glob(f"{match.CACHE}/{n}-*.npz")[0], f"{OUT}/{n}.npz")
    print(n, f"ncc {r['ncc']:.3f}", flush=True)
