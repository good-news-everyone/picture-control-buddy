// Pixel curtain: turns a shown <img> into another picture through a sweep of pixel blocks
// (the landing's Fuji-recipes frame and the two panes of recipes.html).
//
// The sweep goes left to right. Each cell passes: the old picture → a checkered ink/mustard leading edge
// → a 32 px mosaic of the new picture → a 16 px mosaic → the new picture.
// The canvas goes right after the <img>, so labels and boxes that follow it in the DOM stay on top;
// the page styles it with the class "curtain" (absolute, full size, image-rendering: pixelated).

const B = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

/** from: the <img> on screen (loaded); to: a loaded Image of the new picture.
 *  Returns { canvas, done, cancel }. `done` resolves when the sweep is over or cancelled. */
export function pixelCurtain(from, to, { duration = 420, cell = 32, edge = ["#15171c", "#d6a21e"] } = {}) {
  const W = to.naturalWidth, H = to.naturalHeight, C = cell;
  const cols = Math.ceil(W / C), rows = Math.ceil(H / C);
  const cv = document.createElement("canvas");
  cv.width = W; cv.height = H; cv.className = "curtain"; cv.setAttribute("aria-hidden", "true");
  const g = cv.getContext("2d");
  g.drawImage(from, 0, 0, W, H);
  from.after(cv);
  const avg = (n) => {
    const c = document.createElement("canvas"); c.width = cols * n; c.height = rows * n;
    const x = c.getContext("2d", { willReadFrequently: true });
    x.imageSmoothingQuality = "high";
    x.drawImage(to, 0, 0, c.width, c.height);
    return x.getImageData(0, 0, c.width, c.height).data;
  };
  const m1 = avg(1), m2 = avg(2);
  const rgb = (d, i) => `rgb(${d[i]},${d[i + 1]},${d[i + 2]})`;
  const state = new Int8Array(cols * rows).fill(-2);
  let cancelled = false;
  const done = new Promise((resolve) => {
    const start = performance.now();
    function tick(now) {
      if (cancelled) return resolve(false);
      const p = Math.min(1, (now - start) / duration) * 1.6;      // the band is 0.6 wide, so it fully passes
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
        const th = (c / cols) * 0.85 + (B[(r & 3) * 4 + (c & 3)] / 16) * 0.15;
        const k = p - th, st = k < 0 ? -1 : k < 0.07 ? 3 : k < 0.3 ? 0 : k < 0.6 ? 1 : 2, i = r * cols + c;
        if (st === state[i]) continue;
        state[i] = st;
        if (st === -1) continue;
        const x = c * C, y = r * C;
        if (st === 3) { g.fillStyle = edge[(r + c) & 1]; g.fillRect(x, y, C, C); }
        else if (st === 0) { g.fillStyle = rgb(m1, i * 4); g.fillRect(x, y, C, C); }
        else if (st === 1) {
          for (let dy = 0; dy < 2; dy++) for (let dx = 0; dx < 2; dx++) {
            g.fillStyle = rgb(m2, ((r * 2 + dy) * cols * 2 + c * 2 + dx) * 4);
            g.fillRect(x + dx * C / 2, y + dy * C / 2, C / 2, C / 2);
          }
        } else g.drawImage(to, x, y, C, C, x, y, C, C);
      }
      if (p >= 1.6) return resolve(true);
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  });
  return { canvas: cv, done, cancel() { cancelled = true; } };
}

const cache = new Map();
/** A loaded Image for src (cached; the same promise for the same src). */
export function loadImage(src) {
  if (!cache.has(src)) cache.set(src, new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => { cache.delete(src); rej(new Error(src)); };
    im.src = src;
  }));
  return cache.get(src);
}

/** Show src in img; through the curtain when `animate` and the img already shows a picture.
 *  A newer call on the same img cancels an older one. */
export async function swapImage(img, src, { animate = true, duration } = {}) {
  const token = (img._pcToken = (img._pcToken || 0) + 1);
  img._pcCancel?.(); img._pcCancel = null;
  img.parentElement?.querySelectorAll(":scope > .curtain").forEach((c) => c.remove());
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!animate || still || !img.complete || !img.naturalWidth || img.getAttribute("src") === src) { img.src = src; return; }
  let to;
  try { to = await loadImage(src); } catch { img.src = src; return; }
  if (img._pcToken !== token) return;
  const c = pixelCurtain(img, to, duration ? { duration } : {});
  img._pcCancel = c.cancel;
  const finished = await c.done;
  if (finished && img._pcToken === token) { img.src = src; try { await img.decode(); } catch { /* shown anyway */ } }
  c.canvas.remove();
}
