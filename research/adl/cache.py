"""ADL research, step 1: the NX exports of renders/sweep/adl -> one cache of half-size sRGB frames.

    python3 research/adl/cache.py      # -> _local/research/adl/cache.npz (key "<stem>-ADL<v>" / "<stem>-SET-<L>")
"""
import glob, json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PACK = os.path.join(HERE, "renders", "sweep", "adl")
OUT = os.path.join(HERE, "_local", "research", "adl")


def load(path: str) -> np.ndarray:
    a = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0
    h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
    a = a[:h, :w]
    return ((a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4).astype(np.float16)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    data = {os.path.basename(p)[:-4]: load(p) for p in sorted(glob.glob(os.path.join(PACK, "*.TIF")))}
    np.savez(os.path.join(OUT, "cache.npz"), **data)
    m = json.load(open(os.path.join(PACK, "manifest.json")))
    json.dump(m, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    print(len(data), next(iter(data.values())).shape)
