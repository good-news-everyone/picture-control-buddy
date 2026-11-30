// A RAW thumbnail from a decoded linear frame ({w, h, rgb}): a quick display transform (the 99th
// percentile to white, gamma 2.2) — a recognizable preview, not a render. Used by the wizard's pair
// strip (lib/compare-view.js) and the profile editor's photo strip (lib/photo-strip.js). Cached per
// frame object: the same frame always returns the same canvas (copy it before putting it in the DOM).
const rawCache = new WeakMap();

/** The thumbnail canvas of `img`, its long side `long` px (72 by default, never upscaled). */
export function rawThumb(img, long = 72) {
  let c = rawCache.get(img);
  if (c) return c;
  const sc = Math.min(1, long / Math.max(img.w, img.h));
  const w = Math.max(1, Math.round(img.w * sc)), h = Math.max(1, Math.round(img.h * sc));
  const px = new Float32Array(w * h * 3);
  const lum = [];
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const sx = Math.min(img.w - 1, Math.floor(x / sc)), sy = Math.min(img.h - 1, Math.floor(y / sc));
      const i = (sy * img.w + sx) * 3, o = (y * w + x) * 3;
      px[o] = img.rgb[i]; px[o + 1] = img.rgb[i + 1]; px[o + 2] = img.rgb[i + 2];
      lum.push(Math.max(px[o], px[o + 1], px[o + 2]));
    }
  }
  lum.sort((u, v) => u - v);
  const white = lum[Math.floor(lum.length * 0.99)] || 1;
  c = document.createElement("canvas");
  c.width = w; c.height = h;
  const cx = c.getContext("2d"), im = cx.createImageData(w, h);
  for (let i = 0, j = 0; i < im.data.length; i += 4, j += 3) {
    for (let k = 0; k < 3; k++) im.data[i + k] = Math.round(255 * Math.min(1, Math.max(0, px[j + k] / white)) ** (1 / 2.2));
    im.data[i + 3] = 255;
  }
  cx.putImageData(im, 0, 0);
  rawCache.set(img, c);
  return c;
}
