// Isometric pixel-art landscape: city -> fields -> sea.
// isoScene(W, H, opt) -> Uint32Array (RGBA little-endian) of W*H native pixels.
(function (global) {
  'use strict';

  function isoScene(W, H, opt = {}) {
    const seed = opt.seed ?? 11;
    const buf = new Uint32Array(W * H);
    const shadowMask = new Uint8Array(W * H);
    const night = !!opt.night, emit = new Uint32Array(W * H);
    // Animation: items (waves, surf, windows, turbines) own pixels through `tag`; any later draw over a pixel
    // clears its tag, so an item only animates the pixels that stay visible in the final picture.
    const animate = !!opt.animate, tag = new Int32Array(W * H), items = [];
    let curTag = 0;
    const item = (o) => { items.push(o); return items.length; };

    // ---------- colour ----------
    const rgb = (hex) => { const n = parseInt(hex.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; };
    const pack = (c) => (0xff000000 | (c[2] << 16) | (c[1] << 8) | c[0]) >>> 0;
    const SH = rgb('#33305a');               // shadow hue (cool purple)
    const HI = rgb('#fff4d6');               // highlight hue (warm)
    const mix = (a, b, t) => [0, 1, 2].map((k) => Math.round(a[k] + (b[k] - a[k]) * t));
    const dark = (c, t) => mix(c, SH, t);
    const lite = (c, t) => mix(c, HI, t);
    const P_ = {};
    const col = (hex) => (P_[hex] ??= rgb(hex));
    // material: top / left (lit) / right (shade)
    const mat = (hex, l = 0.18, r = 0.38) => { const c = col(hex); return [pack(c), pack(dark(c, l)), pack(dark(c, r))]; };
    const K = (hex) => pack(col(hex));

    // ---------- random ----------
    const hash = (i, j, k = 0) => {
      let h = (Math.imul(i | 0, 374761393) + Math.imul(j | 0, 668265263) + Math.imul(k | 0, 1274126177) + Math.imul(seed, 1013904223)) | 0;
      h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16; h = Math.imul(h, 2246822519); h ^= h >>> 13;
      return (h >>> 0) / 4294967296;
    };
    const vnoise = (x, y, k) => {
      const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
      const sm = (t) => t * t * (3 - 2 * t);
      const a = hash(xi, yi, k), b = hash(xi + 1, yi, k), c = hash(xi, yi + 1, k), d = hash(xi + 1, yi + 1, k);
      const u = sm(xf), v = sm(yf);
      return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
    };
    const fbm = (x, y, k = 0) => vnoise(x, y, k) * 0.55 + vnoise(x * 2.03, y * 2.03, k + 1) * 0.3 + vnoise(x * 4.1, y * 4.1, k + 2) * 0.15;
    const mod = (a, n) => ((a % n) + n) % n;

    // ---------- raster ----------
    // opt.virt = { W, H, x, y }: this canvas is the window [x, x+W) × [y, y+H) of a bigger virtual map,
    // so several small canvases show parts of one and the same world.
    const VW = opt.virt?.W ?? W, VH = opt.virt?.H ?? H, VX = Math.round(opt.virt?.x ?? 0), VY = Math.round(opt.virt?.y ?? 0);
    const ox = Math.round(VW * (opt.cx ?? 0.5)) - VX, oy = Math.round(opt.oy ?? -VH * 0.15) - VY;
    const U = (s) => (s * 8 + ox + VX) / VW, V = (d) => (d * 4 + oy + VY) / VH;
    const P = (X, Y, Z = 0) => [ox + (X - Y) * 8, oy + (X + Y) * 4 - Z];
    const put = (x, y, c) => { x = Math.round(x); y = Math.round(y); if (x >= 0 && y >= 0 && x < W && y < H) { buf[y * W + x] = c; emit[y * W + x] = 0; tag[y * W + x] = curTag; } };
    // emissive pixel: day colour into the frame, night colour kept above the night tone
    const glow = (x, y, dc, nc) => { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= W || y >= H) return; buf[y * W + x] = dc; emit[y * W + x] = night ? nc : 0; tag[y * W + x] = curTag; };
    const glowLine = (x0, y0, x1, y1, dc, nc) => bres(x0, y0, x1, y1, (x, y) => glow(x, y, dc, nc));
    function scan(pts, fn) {
      let y0 = Infinity, y1 = -Infinity;
      for (const p of pts) { y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
      y0 = Math.max(0, Math.floor(y0)); y1 = Math.min(H - 1, Math.ceil(y1));
      const n = pts.length, xs = [];
      for (let y = y0; y <= y1; y++) {
        const yc = y + 0.5; xs.length = 0;
        for (let a = 0; a < n; a++) {
          const p = pts[a], q = pts[(a + 1) % n];
          if ((p[1] <= yc && yc < q[1]) || (q[1] <= yc && yc < p[1])) xs.push(p[0] + (yc - p[1]) * (q[0] - p[0]) / (q[1] - p[1]));
        }
        xs.sort((a, b) => a - b);
        for (let k = 0; k + 1 < xs.length; k += 2) {
          const xa = Math.max(0, Math.ceil(xs[k] - 0.5)), xb = Math.min(W - 1, Math.ceil(xs[k + 1] - 0.5) - 1);
          for (let x = xa; x <= xb; x++) fn(y * W + x);
        }
      }
    }
    const poly = (pts, c) => scan(pts, (o) => { buf[o] = c; emit[o] = 0; tag[o] = 0; });
    // draw(fn) with every put/glow inside tagged as item `id`
    const asItem = (id, fn) => { curTag = animate ? id : 0; fn(); curTag = 0; };
    const emitPoly = (pts, nc) => { if (night) scan(pts, (o) => { emit[o] = nc; }); };
    function line(x0, y0, x1, y1, c) { bres(x0, y0, x1, y1, (x, y) => put(x, y, c)); }
    function bres(x0, y0, x1, y1, f) {
      x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
      const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
      let e = dx + dy;
      for (;;) { f(x0, y0); if (x0 === x1 && y0 === y1) break; const e2 = 2 * e; if (e2 >= dy) { e += dy; x0 += sx; } if (e2 <= dx) { e += dx; y0 += sy; } }
    }
    const L3 = (a, b, c) => line(a[0], a[1], b[0], b[1], c);
    const diamond = (X0, Y0, X1, Y1, Z, c) => poly([P(X0, Y0, Z), P(X1, Y0, Z), P(X1, Y1, Z), P(X0, Y1, Z)], c);
    function box(x0, y0, x1, y1, z0, z1, m) {
      poly([P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], m[1]);
      poly([P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], m[2]);
      poly([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], m[0]);
    }
    // gable roof; along = 'X' ridge parallel to X
    function gable(x0, y0, x1, y1, z, r, m, along) {
      if (along === 'X') {
        const ym = (y0 + y1) / 2;
        poly([P(x0, y0, z), P(x1, y0, z), P(x1, ym, z + r), P(x0, ym, z + r)], m[0]);
        poly([P(x0, ym, z + r), P(x1, ym, z + r), P(x1, y1, z), P(x0, y1, z)], m[1]);
        return ym;
      } else {
        const xm = (x0 + x1) / 2;
        poly([P(x0, y0, z), P(xm, y0, z + r), P(xm, y1, z + r), P(x0, y1, z)], m[0]);
        poly([P(xm, y0, z + r), P(x1, y0, z), P(x1, y1, z), P(xm, y1, z + r)], m[2]);
        return xm;
      }
    }
    function gableEnd(x0, y0, x1, y1, z, r, c, along) {
      if (along === 'X') poly([P(x1, y0, z), P(x1, y1, z), P(x1, (y0 + y1) / 2, z + r)], c);
      else poly([P(x0, y1, z), P(x1, y1, z), P((x0 + x1) / 2, y1, z + r)], c);
    }
    function sprite(rows, cmap, x, y) { // anchor: bottom centre
      const h = rows.length, w = rows[0].length, x0 = Math.round(x - (w >> 1)), y0 = Math.round(y - h + 1);
      for (let r = 0; r < h; r++) for (let c = 0; c < w; c++) { const ch = rows[r][c]; if (cmap[ch] !== undefined) put(x0 + c, y0 + r, cmap[ch]); }
    }
    function cylinder(cx, cy, r, h, m, topC) {
      for (let dx = -r; dx < r; dx++) {
        const f = (dx + 0.5) / r, ey = Math.round(Math.sqrt(Math.max(0, 1 - f * f)) * r / 2);
        const c = f < -0.35 ? m[0] : f < 0.35 ? m[1] : m[2];
        for (let y = cy - h + ey; y <= cy + ey; y++) put(cx + dx, y, c);
        for (let y = cy - h - ey; y < cy - h + ey; y++) put(cx + dx, y, topC);
      }
    }
    function shadowPoly(pts) { scan(hull(pts), (o) => { shadowMask[o] = 1; }); }
    function hull(p) {
      p = p.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
      const lo = [], up = [];
      for (const q of p) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
      for (let k = p.length - 1; k >= 0; k--) { const q = p[k]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
      return lo.slice(0, -1).concat(up.slice(0, -1));
    }
    const SUN = [0.030, -0.014]; // shadow offset in tiles per pixel of height
    function castBox(x0, y0, x1, y1, h) {
      const sx = SUN[0] * h, sy = SUN[1] * h, pts = [];
      for (const [X, Y] of [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) { pts.push(P(X, Y)); pts.push(P(X + sx, Y + sy)); }
      shadowPoly(pts);
    }

    // ---------- palette ----------
    const PAL = {
      grass: mat('#7fb04c', 0.25, 0.45), grass2: mat('#8cbc55'), dirt: mat('#9a6b45', 0.2, 0.42),
      sand: mat('#efd9a1', 0.18, 0.36), wetsand: mat('#d9c08a'),
      road: mat('#5d6170', 0.15, 0.3), walk: mat('#c3bfb6'), park: mat('#76ab48', 0.25, 0.45),
      plaza: mat('#d9d2c3'),
      w: ['#86dde0', '#5cc3d6', '#3d9dc8', '#2f7db7', '#26639f'].map(K),
      foam: K('#f2fbf7'), wave: K('#a9e8ea'),
      line: K('#efe8cf'), mustard: K('#d6a21e'),
      win: K('#3b4a66'), winLit: K('#ffe08a'), winSky: K('#a7d3ec'),
      trunk: K('#6b4a2f'),
    };
    const NL = { warm: K('#ffd27a'), warm2: K('#ffe9a8'), cool: K('#bfe3ff'), dim: K('#d9a04f'), red: K('#ff4a3a'), head: K('#fff6c8'),
      pool: K('#55503f'), poolEdge: K('#3f3d36'), beam: K('#fff0b0'), sea: K('#5d7bb0'), lamp: K('#ffe08a') };
    const pickWarm = (h) => h < 0.6 ? NL.warm : h < 0.85 ? NL.warm2 : NL.cool;
    const FACADES = ['#e3ddd1', '#e9d4a8', '#c97b5c', '#9fcfe2', '#f3efe6', '#8c96a8', '#d9b48a', '#b5c7a1'].map((h) => mat(h, 0.16, 0.36));
    const GLASS = [mat('#8ec9e2', 0.2, 0.42), mat('#7fb2c9', 0.2, 0.42), mat('#a3c4d6', 0.2, 0.42)];
    const ROOFS = ['#c8553d', '#a8483a', '#5c6477', '#7a5a49', '#d06b3f'].map((h) => mat(h, 0.22, 0.4));
    const HOUSE = ['#f3ede0', '#e9dcc0', '#cfe0e6', '#f0d7c2', '#e6e2b8'].map((h) => mat(h, 0.14, 0.34));
    const CROPS = {
      wheat: { base: mat('#e7bf4f', 0.2, 0.4), row: K('#c99a2a'), dot: K('#f4d97c') },
      rape: { base: mat('#f2d84a', 0.2, 0.4), row: K('#d9b82b'), dot: K('#fff1a0') },
      green: { base: mat('#93c45a', 0.25, 0.45), row: K('#5f9638'), dot: K('#b3dc7a') },
      plow: { base: mat('#a5734a', 0.2, 0.42), row: K('#7d5233'), dot: K('#bd8c60') },
      lav: { base: mat('#7c9a55', 0.25, 0.45), row: K('#9a7fd0'), dot: K('#b9a2ea') },
      meadow: { base: mat('#9fcb63', 0.25, 0.45), row: null, dot: K('#f6f0d8') },
      stubble: { base: mat('#dcc27a', 0.2, 0.4), row: K('#c3a55c'), dot: K('#ead69a') },
    };
    const CROP_KEYS = ['wheat', 'wheat', 'green', 'green', 'plow', 'lav', 'meadow', 'rape', 'stubble', 'green', 'wheat'];
    const TREE_C = { h: K('#9ccc58'), o: K('#5f9a3a'), s: K('#3f7330'), d: K('#2f5a2a'), t: K('#6b4a2f') };
    const PINE_C = { h: K('#6fa64a'), o: K('#3f7c3c'), s: K('#2c5d35'), t: K('#5b3f2a') };
    const TREE = ['..hhoo..', '.hhoooo.', 'hhoooooo', 'hoooooos', 'ooooooss', '.oooosss', '..sssss.', '...tt...', '...tt...'];
    const TREE_S = ['.hho.', 'hhooo', 'hooos', '.ooss', '..t..'];
    const PINE = ['...h...', '..hos..', '..hos..', '.hooss.', '.hooss.', 'hooosss', '.hooss.', 'hooosss', '...t...'];
    const BUSH = ['.hoo.', 'hooos', '.oss.'];
    const BALE = ['.hy.', 'hyyd', '.yd.'];
    const BALE_C = { h: K('#f7e19a'), y: K('#ddb64c'), d: K('#a9822f') };
    const CARS = ['#d94f3d', '#3f6fd1', '#f1efe8', '#d6a21e', '#2f9c8a', '#2b2f3a'].map((h) => mat(h, 0.2, 0.4));

    // ---------- world ----------
    const smin = Math.floor((-ox - 24) / 8), smax = Math.ceil((W - ox + 24) / 8);
    const dmin = Math.floor((-oy - 8) / 4), dmax = Math.ceil((H - oy + 120) / 4);
    const tiles = new Map();
    const key = (i, j) => i * 100003 + j;
    const get = (i, j) => tiles.get(key(i, j));
    const coastT = opt.coast ?? 0.73, fieldT = opt.fields ?? 0.43, cityT = opt.city ?? 0.33;
    const J0 = opt.mainRoad ?? 21;      // main road along X (constant j)

    function zoneOf(i, j) {
      const s = i - j, d = i + j;
      const u = U(s), v = V(d);
      const tilt = (v - 0.5) * (opt.tilt ?? 0.16);
      const n1 = (fbm(i * 0.11 + 3, j * 0.11 + 7, 10) - 0.5) * 0.16;
      const n2 = (fbm(i * 0.09 + 11, j * 0.09 + 5, 20) - 0.5) * 0.28;
      const tc = u + tilt + n2;
      if (tc > coastT + 0.035) {
        // islands
        const isl = fbm(i * 0.2 + 50, j * 0.2 + 9, 30);
        if (tc > coastT + 0.12 && isl > 0.74) return isl > 0.79 ? 'isle' : 'sand';
        return 'water';
      }
      if (tc > coastT) return 'sand';
      const t = u + tilt + n1;
      if (t < cityT) return 'city';
      if (t < fieldT) return 'suburb';
      return 'fields';
    }

    const pad = 10;
    for (let d = dmin - pad; d <= dmax + pad; d++) {
      for (let s = smin - pad; s <= smax + pad; s++) {
        if (mod(s + d, 2)) continue;
        const i = (s + d) / 2, j = (d - s) / 2;
        const z = zoneOf(i, j), t = { i, j, z, land: z !== 'water' };
        const r = hash(i, j, 1);
        const cityRoadX = mod(j, 7) === 0, cityRoadY = mod(i, 7) === 0;
        if (z === 'city' || z === 'suburb') {
          if (cityRoadX || cityRoadY) { t.kind = 'road'; t.rx = cityRoadX; t.ry = cityRoadY; }
          else if (z === 'city') {
            const bi = Math.floor(i / 7), bj = Math.floor(j / 7);
            const blockPark = hash(bi, bj, 3) < 0.16;
            const u = U(i - j), v = V(i + j);
            if (blockPark) { t.kind = 'park'; }
            else if (r < 0.05) { t.kind = 'plaza'; }
            else {
              t.kind = 'bldg';
              const core = Math.exp(-(Math.pow((u - (opt.dtU ?? 0.13)) / 0.1, 2) + Math.pow((v - (opt.dtV ?? 0.45)) / 0.32, 2)));
              t.h = Math.round(7 + 9 * hash(i, j, 4) + core * (14 + 50 * Math.pow(hash(i, j, 5), 1.5)));
              t.glass = core > 0.45 && hash(i, j, 6) < 0.55;
            }
          } else {
            t.kind = r < 0.58 ? 'house' : r < 0.8 ? 'garden' : 'grass';
          }
        } else if (z === 'fields') {
          const pi = Math.floor((i + 2) / 5), pj = Math.floor((j + 1) / 6);
          const li = mod(i + 2, 5), lj = mod(j + 1, 6);
          const pr = hash(pi, pj, 7);
          if (j === J0) t.kind = 'croad';
          else if (mod(i, 15) === 0 && hash(pi, 0, 8) < 0.7) t.kind = 'path';
          else if (pr < 0.12) {
            t.kind = 'farm';
            t.farm = li === 1 && lj === 1 ? 'barn' : li === 2 && lj === 1 ? 'silo' : li === 1 && lj === 3 ? 'farmhouse' : li === 3 && lj === 3 ? 'tree' : 'yard';
          } else {
            t.kind = 'crop';
            t.crop = CROP_KEYS[Math.floor(hash(pi, pj, 9) * CROP_KEYS.length)];
            t.dir = hash(pi, pj, 10) < 0.5 ? 'X' : 'Y';
            t.edge = (li === 0 || lj === 0) && hash(pi, pj, 11) < 0.55;
            if (t.crop === 'meadow' && li === 2 && lj === 3 && hash(pi, pj, 12) < 0.55) t.turbine = true;
            if (t.crop === 'stubble' && hash(i, j, 13) < 0.45) t.bales = true;
          }
        } else if (z === 'sand') {
          t.kind = 'sand';
        } else if (z === 'isle') {
          t.kind = 'isle';
        } else {
          t.kind = 'water';
        }
        if (j === J0 && (z === 'city' || z === 'suburb')) { t.kind = 'road'; t.rx = true; t.ry = cityRoadY; t.main = true; }
        if (j === J0 && z === 'sand') t.kind = 'croad';
        tiles.set(key(i, j), t);
      }
    }
    // water depth (BFS)
    const q = [];
    for (const t of tiles.values()) { if (t.land) { t.dist = 0; q.push(t); } }
    for (let h = 0; h < q.length; h++) {
      const t = q[h];
      for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const n = get(t.i + a, t.j + b);
        if (n && n.dist === undefined) { n.dist = t.dist + 1; q.push(n); }
      }
    }
    // special props: lighthouse, pier, ships
    const near = (pred, tu, tv) => {
      let best = null, bd = Infinity;
      for (const t of tiles.values()) {
        if (!pred(t)) continue;
        const u = U(t.i - t.j), v = V(t.i + t.j);
        const dd = (u - tu) ** 2 + (v - tv) ** 2;
        if (dd < bd) { bd = dd; best = t; }
      }
      return best;
    };
    const lh = near((t) => t.kind === 'sand' && get(t.i + 1, t.j)?.kind === 'water' && get(t.i, t.j - 1)?.kind !== 'water', opt.lhU ?? 0.8, opt.lhV ?? 0.42);
    if (lh) lh.light = true;
    const pierBase = near((t) => t.kind === 'sand' && !t.light && get(t.i + 1, t.j)?.kind === 'water', 0.78, 0.78);
    if (pierBase) {
      for (let k = 1; k <= 5; k++) { const w = get(pierBase.i + k, pierBase.j); if (!w || w.kind !== 'water') break; w.pier = k; }
    }
    for (const t of tiles.values()) {
      if (t.kind !== 'water' || t.pier) continue;
      const r = hash(t.i, t.j, 20);
      if (t.dist >= 3 && r < 0.010) t.boat = 'sail';
      else if (t.dist >= 6 && r < 0.016) t.boat = 'ship';
      else if (t.dist === 2 && r < 0.03) t.boat = 'row';
    }

    // ---------- draw ----------
    const order = [...tiles.values()].sort((a, b) => (a.i + a.j) - (b.i + b.j) || a.i - b.i);
    const visible = (t) => { const [x, y] = P(t.i, t.j); return x > -24 && x < W + 24 && y > -140 && y < H + 8; };
    const vis = order.filter(visible);

    const speck = (t, n, c, k) => { for (let a = 0; a < n; a++) { const u = hash(t.i, t.j, k + a * 2), v = hash(t.i, t.j, k + a * 2 + 1); const p = P(t.i + 0.1 + 0.8 * u, t.j + 0.1 + 0.8 * v); put(p[0], p[1], c); } };
    const rows = (t, dirX, n, c, a = 0.06, b = 0.94) => {
      for (let k = 0; k < n; k++) {
        const o = (k + 0.5) / n;
        if (dirX) L3(P(t.i + a, t.j + o), P(t.i + b, t.j + o), c); else L3(P(t.i + o, t.j + a), P(t.i + o, t.j + b), c);
      }
    };
    const LAND_SIDE = (t) => (t.kind === 'sand' || t.kind === 'isle' || t.kind === 'croad' && t.z === 'sand') ? PAL.sand : PAL.dirt;

    // pass 1: ground
    for (const t of vis) {
      const { i, j } = t;
      if (t.kind === 'water') {
        const lvl = Math.min(4, Math.max(0, Math.round(t.dist - 1 + (fbm(i * 0.3, j * 0.3, 40) - 0.5) * 1.6)));
        diamond(i, j, i + 1, j + 1, -3, PAL.w[lvl]);
        if (t.dist === 1) {
          const f = PAL.foam, base = PAL.w[lvl];
          const fp = (p) => { asItem(item({ k: 'surf', on: f, off: base, ph: hash(i, j, 90) * 6.283 }), () => put(p[0], p[1], f)); };
          if (get(i - 1, j)?.land) for (let a = 0.05; a < 0.95; a += 0.125) if (hash(i, j, 50 + a * 8) < 0.7) { fp(P(i + 0.1, j + a, -3)); }
          if (get(i, j - 1)?.land) for (let a = 0.05; a < 0.95; a += 0.125) if (hash(i, j, 60 + a * 8) < 0.7) { fp(P(i + a, j + 0.1, -3)); }
          if (get(i + 1, j)?.land) for (let a = 0.05; a < 0.95; a += 0.125) if (hash(i, j, 70 + a * 8) < 0.8) { fp(P(i + 0.9, j + a, -3)); }
          if (get(i, j + 1)?.land) for (let a = 0.05; a < 0.95; a += 0.125) if (hash(i, j, 80 + a * 8) < 0.8) { fp(P(i + a, j + 0.9, -3)); }
        } else if (hash(i, j, 21) < 0.6) {
          const p = P(i + 0.2 + 0.6 * hash(i, j, 22), j + 0.2 + 0.6 * hash(i, j, 23), -3);
          const c = t.dist > 3 ? PAL.w[Math.max(0, lvl - 1)] : PAL.wave;
          const lit = night && hash(i, j, 24) < 0.5;
          asItem(item({ k: 'wave', on: c, nOn: lit ? NL.sea : 0, off: PAL.w[lvl], ph: hash(i, j, 91) * 6.283 }), () => {
            if (lit) glowLine(p[0] - 1, p[1], p[0] + 1, p[1], c, NL.sea); else line(p[0] - 1, p[1], p[0] + 1, p[1], c);
          });
        }
        continue;
      }
      let m = PAL.grass;
      if (t.kind === 'road') m = PAL.road;
      else if (t.kind === 'park') m = PAL.park;
      else if (t.kind === 'plaza') m = PAL.plaza;
      else if (t.kind === 'bldg') m = PAL.walk;
      else if (t.kind === 'crop') m = CROPS[t.crop].base;
      else if (t.kind === 'sand' || t.kind === 'isle') m = PAL.sand;
      else if (t.kind === 'croad' && t.z === 'sand') m = PAL.sand;
      const side = LAND_SIDE(t);
      box(i, j, i + 1, j + 1, -7, 0, [m[0], side[1], side[2]]);

      if (t.kind === 'road') {
        if (t.rx && !t.ry) { rows(t, true, 1, t.main ? PAL.mustard : PAL.line, 0.15, 0.4); rows(t, true, 1, t.main ? PAL.mustard : PAL.line, 0.6, 0.85); L3(P(i, j + 0.03), P(i + 1, j + 0.03), PAL.walk[1]); L3(P(i, j + 0.97), P(i + 1, j + 0.97), PAL.walk[1]); }
        else if (t.ry && !t.rx) { rows(t, false, 1, PAL.line, 0.15, 0.4); rows(t, false, 1, PAL.line, 0.6, 0.85); L3(P(i + 0.03, j), P(i + 0.03, j + 1), PAL.walk[1]); L3(P(i + 0.97, j), P(i + 0.97, j + 1), PAL.walk[1]); }
      } else if (t.kind === 'bldg') {
        // pavement
      } else if (t.kind === 'crop') {
        const c = CROPS[t.crop];
        if (c.row) rows(t, t.dir === 'X', 4, c.row);
        speck(t, t.crop === 'meadow' ? 4 : 2, c.dot, 30);
      } else if (t.kind === 'croad') {
        const rm = t.z === 'sand' ? PAL.road : PAL.road;
        diamond(i, j + 0.22, i + 1, j + 0.78, 0, rm[0]);
        if (mod(i, 2) === 0) L3(P(i + 0.25, j + 0.5), P(i + 0.6, j + 0.5), PAL.mustard);
      } else if (t.kind === 'path') {
        diamond(i + 0.32, j, i + 0.68, j + 1, 0, PAL.dirt[0]);
        speck(t, 2, CROPS.plow.row, 33);
      } else if (t.kind === 'sand' || t.kind === 'isle') {
        speck(t, 3, PAL.wetsand[0], 34);
      } else {
        speck(t, 3, (t.kind === 'park' ? PAL.grass2 : PAL.grass2)[0], 35);
        speck(t, 2, PAL.grass[1], 36);
      }
    }
    // shadows from buildings & trees
    for (const t of vis) {
      const { i, j } = t;
      if (t.kind === 'bldg') { const ins = t.ins ?? (t.ins = 0.08 + (t.glass ? 0.06 : 0) * hash(i, j, 14)); castBox(i + ins, j + ins, i + 1 - ins, j + 1 - ins, t.h); }
      if (t.kind === 'house') castBox(i + 0.22, j + 0.22, i + 0.78, j + 0.78, 10);
      if (t.kind === 'farm' && (t.farm === 'barn' || t.farm === 'farmhouse')) castBox(i + 0.12, j + 0.15, i + 0.88, j + 0.85, 12);
      if (t.light) castBox(i + 0.35, j + 0.35, i + 0.65, j + 0.65, 40);
    }
    for (let o = 0; o < W * H; o++) if (shadowMask[o]) {
      const v = buf[o]; const c = [v & 255, (v >> 8) & 255, (v >> 16) & 255];
      buf[o] = pack(dark(c, 0.3));
    }

    // pass 2: objects
    const treeAt = (X, Y, kind = 'tree') => {
      const p = P(X, Y);
      if (kind === 'pine') sprite(PINE, PINE_C, p[0], p[1]);
      else if (kind === 'small') sprite(TREE_S, TREE_C, p[0], p[1]);
      else sprite(TREE, TREE_C, p[0], p[1]);
    };
    for (const t of vis) {
      const { i, j } = t;
      const r = hash(i, j, 2);
      if (t.kind === 'bldg') {
        const ins = t.ins, x0 = i + ins, y0 = j + ins, x1 = i + 1 - ins, y1 = j + 1 - ins, h = t.h;
        const m = t.glass ? GLASS[Math.floor(hash(i, j, 15) * GLASS.length)] : FACADES[Math.floor(hash(i, j, 16) * FACADES.length)];
        box(x0, y0, x1, y1, 0, h, m);
        if (t.glass) {
          for (let a = x0 + 0.12; a < x1 - 0.05; a += 0.25) L3(P(a, y1, 2), P(a, y1, h - 2), PAL.winSky);
          for (let a = y0 + 0.12; a < y1 - 0.05; a += 0.25) L3(P(x1, a, 2), P(x1, a, h - 2), m[1]);
          for (let z = 6; z < h - 2; z += 6) { L3(P(x0, y1, z), P(x1, y1, z), m[2]); L3(P(x1, y0, z), P(x1, y1, z), dark2(m[2])); }
          if (night) for (let z = 3; z < h - 3; z += 3) {
            if (hash(i, j, 200 + z) < 0.45) { const a = P(x0 + 0.05, y1, z), b = P(x1 - 0.05, y1, z); glowLine(a[0], a[1], b[0], b[1], m[1], hash(i, z, 201) < 0.75 ? NL.warm2 : NL.cool); }
            if (hash(i, j, 300 + z) < 0.3) { const a = P(x1, y0 + 0.05, z), b = P(x1, y1 - 0.05, z); glowLine(a[0], a[1], b[0], b[1], m[2], NL.dim); }
          }
        } else {
          const lit = PAL.winLit;
          for (let z = 3; z < h - 2; z += 4) {
            for (let a = x0 + 0.14; a < x1 - 0.06; a += 0.25) {
              const p = P(a, y1, z), hv = hash(i * 7 + z, j, Math.round(a * 13));
              const nc = pickWarm(hash(i, j * 3 + z, 77)), on = night ? hv < 0.42 : hv < 0.12;
              asItem(item({ k: 'win', on: lit, nOn: nc, off: PAL.win, state: on }), () => {
                if (on) { glow(p[0], p[1], lit, nc); glow(p[0], p[1] - 1, lit, nc); }
                else { put(p[0], p[1], PAL.win); put(p[0], p[1] - 1, PAL.win); }
              });
            }
            for (let a = y0 + 0.14; a < y1 - 0.06; a += 0.25) {
              const p = P(x1, a, z), hv = hash(i * 5 + z, j, Math.round(a * 17));
              const on = night && hv < 0.32;
              asItem(item({ k: 'win', on: PAL.win, nOn: NL.dim, off: PAL.win, state: on, nightOnly: true }), () => {
                if (on) { glow(p[0], p[1], PAL.win, NL.dim); glow(p[0], p[1] - 1, PAL.win, NL.dim); }
                else { put(p[0], p[1], PAL.win); put(p[0], p[1] - 1, PAL.win); }
              });
            }
          }
        }
        // roof stuff
        if (h > 60 && hash(i, j, 17) < 0.6) {
          box(x0 + 0.15, y0 + 0.15, x1 - 0.15, y1 - 0.15, h, h + 6, m);
          const p = P((x0 + x1) / 2, (y0 + y1) / 2, h + 6); line(p[0], p[1], p[0], p[1] - 7, K('#d9d4cc')); glow(p[0], p[1] - 8, K('#e5533d'), NL.red);
        } else if (hash(i, j, 18) < 0.55) {
          const ac = mat('#c9c6c0');
          box(x0 + 0.15, y0 + 0.2, x0 + 0.4, y0 + 0.45, h, h + 2, ac);
          if (hash(i, j, 19) < 0.07 && h > 18 && h < 40) { const p = P(x1 - 0.3, y1 - 0.3, h); cylinder(p[0], p[1], 2, 4, mat('#9c7a5c'), K('#b38f6c')); }
        } else {
          box(x0, y0, x1, y1, h, h + 1, [m[0], m[2], m[2]]);
          diamond(x0 + 0.08, y0 + 0.08, x1 - 0.08, y1 - 0.08, h + 1, m[1]);
        }
      } else if (t.kind === 'park') {
        if (r < 0.5) treeAt(i + 0.35 + 0.3 * hash(i, j, 24), j + 0.35 + 0.3 * hash(i, j, 25));
        else if (r < 0.7) { treeAt(i + 0.3, j + 0.3, 'small'); treeAt(i + 0.72, j + 0.7, 'small'); }
        else if (r < 0.78) { const p = P(i + 0.5, j + 0.5); sprite(BUSH, TREE_C, p[0], p[1]); }
      } else if (t.kind === 'plaza') {
        const p = P(i + 0.5, j + 0.5); cylinder(p[0], p[1], 3, 1, mat('#bdb5a5'), PAL.w[1]);
      } else if (t.kind === 'road') {
        if (!(t.rx && t.ry) && mod(i + j, 2) === 0) streetLamp(t.rx ? i + 0.5 : i + 0.97, t.rx ? j + 0.97 : j + 0.5);
        if (r < (t.main ? 0.45 : 0.22) && !(t.rx && t.ry)) {
          const cm = CARS[Math.floor(hash(i, j, 26) * CARS.length)], lane = hash(i, j, 27) < 0.5;
          if (t.rx) { const y = j + (lane ? 0.2 : 0.56); box(i + 0.3, y, i + 0.72, y + 0.24, 0, 3, cm); carLights(i + 0.72, y + 0.12, 'X'); }
          else { const x = i + (lane ? 0.2 : 0.56); box(x, j + 0.3, x + 0.24, j + 0.72, 0, 3, cm); carLights(x + 0.12, j + 0.72, 'Y'); }
        }
      } else if (t.kind === 'house') {
        const along = hash(i, j, 28) < 0.5 ? 'X' : 'Y';
        const wm = HOUSE[Math.floor(hash(i, j, 29) * HOUSE.length)], rm = ROOFS[Math.floor(hash(i, j, 30) * ROOFS.length)];
        const x0 = i + 0.22, y0 = j + 0.22, x1 = i + 0.78, y1 = j + 0.78, hh = 6;
        box(x0, y0, x1, y1, 0, hh, wm);
        gable(x0 - 0.04, y0 - 0.04, x1 + 0.04, y1 + 0.04, hh, 5, rm, along);
        gableEnd(x0, y0, x1, y1, hh, 4.6, along === 'X' ? wm[2] : wm[1], along);
        // door & window
        const d = P((x0 + x1) / 2, y1, 1); put(d[0], d[1], K('#6b4a2f')); put(d[0], d[1] - 1, K('#6b4a2f'));
        const w2 = P(x1, (y0 + y1) / 2, 3), hon = hash(i, j, 88) < 0.75;
        asItem(item({ k: 'win', on: PAL.win, nOn: NL.warm, off: PAL.win, state: night && hon, nightOnly: true }), () => { if (hon) glow(w2[0], w2[1], PAL.win, NL.warm); else put(w2[0], w2[1], PAL.win); });
        const w3 = P(x0 + 0.15, y1, 3); if (night && hash(i, j, 89) < 0.5) glow(w3[0], w3[1], wm[1], NL.warm2);
        if (r > 0.85) treeAt(i + 0.9, j + 0.15, 'small');
      } else if (t.kind === 'garden') {
        if (r < 0.6) treeAt(i + 0.5, j + 0.5, hash(i, j, 31) < 0.3 ? 'pine' : 'tree');
        else { const p = P(i + 0.5, j + 0.5); sprite(BUSH, TREE_C, p[0] - 3, p[1]); sprite(BUSH, TREE_C, p[0] + 4, p[1] + 2); }
      } else if (t.kind === 'grass') {
        if (r < 0.3) treeAt(i + 0.5, j + 0.5, 'small');
      } else if (t.kind === 'crop') {
        if (t.edge && hash(i, j, 32) < 0.55) treeAt(i + 0.15, j + 0.15, hash(i, j, 33) < 0.35 ? 'pine' : 'tree');
        if (t.bales) { const p = P(i + 0.3 + 0.4 * hash(i, j, 34), j + 0.3 + 0.4 * hash(i, j, 35)); sprite(BALE, BALE_C, p[0], p[1]); }
        if (t.turbine) turbine(i + 0.5, j + 0.5, hash(i, j, 36));
      } else if (t.kind === 'farm') {
        if (t.farm === 'barn') {
          const bm = mat('#b6432f', 0.2, 0.42), rm = mat('#4f5566', 0.2, 0.4);
          box(i + 0.12, j + 0.15, i + 0.88, j + 0.85, 0, 9, bm);
          gable(i + 0.08, j + 0.11, i + 0.92, j + 0.89, 9, 6, rm, 'X');
          gableEnd(i + 0.12, j + 0.15, i + 0.88, j + 0.85, 9, 5.5, bm[2], 'X');
          const a = P(i + 0.4, j + 0.85, 0), b = P(i + 0.62, j + 0.85, 6);
          poly([P(i + 0.38, j + 0.85, 0), P(i + 0.62, j + 0.85, 0), P(i + 0.62, j + 0.85, 6), P(i + 0.38, j + 0.85, 6)], K('#f2ebe0'));
          poly([P(i + 0.42, j + 0.85, 1), P(i + 0.58, j + 0.85, 1), P(i + 0.58, j + 0.85, 5), P(i + 0.42, j + 0.85, 5)], bm[2]);
          void a; void b; const lp = P(i + 0.5, j + 0.85, 7); glow(lp[0], lp[1], bm[1], NL.lamp);
          if (night) { const g = P(i + 0.5, j + 1.05, 0); emitPoly([[g[0] - 4, g[1]], [g[0], g[1] - 2], [g[0] + 4, g[1]], [g[0], g[1] + 2]], NL.pool); }
        } else if (t.farm === 'silo') {
          const p = P(i + 0.5, j + 0.5); cylinder(p[0], p[1], 3, 18, mat('#d8dde2', 0.15, 0.35), K('#eef1f3'));
          const p2 = P(i + 0.8, j + 0.25); cylinder(p2[0], p2[1], 2, 12, mat('#c9ced4', 0.15, 0.35), K('#e3e7ea'));
        } else if (t.farm === 'farmhouse') {
          const wm = HOUSE[0], rm = ROOFS[0];
          box(i + 0.2, j + 0.2, i + 0.8, j + 0.8, 0, 8, wm);
          gable(i + 0.16, j + 0.16, i + 0.84, j + 0.84, 8, 6, rm, 'Y');
          gableEnd(i + 0.2, j + 0.2, i + 0.8, j + 0.8, 8, 5.6, wm[1], 'Y');
          const w2 = P(i + 0.8, j + 0.5, 4); glow(w2[0], w2[1], PAL.win, NL.warm); glow(w2[0], w2[1] - 1, PAL.win, NL.warm);
          const w4 = P(i + 0.4, j + 0.8, 4); glow(w4[0], w4[1], wm[1], NL.warm2); glow(w4[0], w4[1] - 1, wm[1], NL.warm2);
        } else if (t.farm === 'tree') {
          treeAt(i + 0.5, j + 0.5);
        } else if (r < 0.25) {
          treeAt(i + 0.5, j + 0.5, 'small');
        }
      } else if (t.kind === 'sand' || t.kind === 'isle') {
        if (t.light) lighthouse(i, j);
        else if (t.kind === 'isle' && r < 0.5) palm(i + 0.5, j + 0.5);
        else if (r < 0.08) { const p = P(i + 0.5, j + 0.5); umbrella(p[0], p[1], hash(i, j, 37)); }
        else if (r < 0.14 && t.dist === 0 && !get(i + 1, j)?.land) { const p = P(i + 0.4, j + 0.5); sprite(['.h.', 'hos'], { h: K('#b8d37a'), o: K('#8fb85a'), s: K('#6c9846') }, p[0], p[1]); }
      } else if (t.kind === 'water') {
        if (t.pier) {
          const pm = mat('#a77b52', 0.2, 0.42);
          for (const a of [0.3, 0.7]) { const p = P(i + 0.5, j + a, -3); line(p[0], p[1], p[0], p[1] - 2, pm[2]); }
          box(i, j + 0.3, i + 1, j + 0.7, -1, 0, pm);
          for (let a = 0.125; a < 1; a += 0.25) L3(P(i + a, j + 0.3, 0), P(i + a, j + 0.7, 0), pm[1]);
          if (t.pier === 5 || !get(i + 1, j) || get(i + 1, j).kind !== 'water') { const p = P(i + 0.8, j + 0.35, 0); line(p[0], p[1], p[0], p[1] - 4, K('#f2efe8')); glow(p[0], p[1] - 5, PAL.mustard, NL.lamp); }
        } else if (t.boat === 'sail') sail(i + 0.5, j + 0.5, hash(i, j, 38));
        else if (t.boat === 'ship') ship(i, j);
        else if (t.boat === 'row') { box(i + 0.35, j + 0.42, i + 0.65, j + 0.58, -3, -1, mat('#c9553d')); }
      } else if (t.kind === 'croad' && t.z !== 'sand') {
        if (r < 0.12) { const cm = CARS[Math.floor(hash(i, j, 26) * CARS.length)]; box(i + 0.3, j + 0.3, i + 0.72, j + 0.5, 0, 3, cm); carLights(i + 0.72, j + 0.4, 'X'); }
      }
    }

    function dark2(c) { const v = [c & 255, (c >> 8) & 255, (c >> 16) & 255]; return pack(dark(v, 0.2)); }
    function carLights(X, Y, along) {
      if (!night) return;
      const f = along === 'X' ? P(X, Y, 1) : P(X, Y, 1);
      glow(f[0], f[1], K('#ffffff'), NL.head);
      // a short dithered headlight cone on the asphalt
      const d = along === 'X' ? [2, 1] : [-2, 1];
      for (let k = 1; k <= 5; k++) for (let w = -1; w <= 1; w++) { const x = f[0] + d[0] * k, y = f[1] + 1 + d[1] * k + w; if (x >= 0 && y >= 0 && x < W && y < H && ((x + y) & 1) === 0) emit[y * W + x] = NL.pool; }
    }
    function streetLamp(X, Y) {
      const p = P(X, Y), pole = K('#4a4f5c');
      if (night) emitPoly([[p[0] - 7, p[1]], [p[0], p[1] - 3.5], [p[0] + 7, p[1]], [p[0], p[1] + 3.5]], NL.pool);
      line(p[0], p[1], p[0], p[1] - 6, pole); put(p[0] - 1, p[1] - 6, pole);
      glow(p[0] - 2, p[1] - 6, K('#e9e4d0'), NL.lamp);
    }
    function nightAdd(v) { const c = [v & 255, (v >> 8) & 255, (v >> 16) & 255]; const n = toneNight(c); return pack([Math.min(255, n[0] + 70), Math.min(255, n[1] + 64), Math.min(255, n[2] + 40)]); }
    function toneNight(c) { return [Math.round(c[0] * 0.3 + 9), Math.round(c[1] * 0.34 + 13), Math.round(c[2] * 0.5 + 32)]; }
    function turbine(X, Y, a0) {
      const p = P(X, Y), hgt = 40, hx = p[0], hy = p[1] - hgt;
      const w = K('#f4f2ec'), g = K('#c4c6cc');
      for (let y = hy; y <= p[1]; y++) { put(hx, y, w); if (y > hy + 14) put(hx + 1, y, g); }
      put(hx - 1, hy, w); put(hx + 1, hy, g); put(hx + 2, hy, g);
      asItem(item({ k: 'blink', on: w, nOn: NL.red, off: w, ph: a0 * 6.283 }), () => glow(hx, hy - 1, w, NL.red));
      if (animate) { items.push({ k: 'turbine', hx, hy, a0: a0 * 6.283, w, g, speed: 1.1 + a0 * 0.6 }); return; }
      for (let k = 0; k < 3; k++) {
        const a = a0 * 6.283 + k * 2.094, L = 14;
        line(hx, hy, hx + Math.cos(a) * L, hy + Math.sin(a) * L, w);
        line(hx, hy, hx + Math.cos(a + 0.12) * 6, hy + Math.sin(a + 0.12) * 6, g);
      }
    }
    function lighthouse(i, j) {
      const wht = mat('#f4f0e8', 0.15, 0.34), red = mat('#d2473a', 0.2, 0.4);
      const x0 = i + 0.32, x1 = i + 0.68;
      box(i + 0.2, j + 0.2, i + 0.8, j + 0.8, 0, 3, mat('#9aa0a8'));
      let z = 3;
      for (let k = 0; k < 6; k++) { box(x0, j + 0.32, x1, j + 0.68, z, z + 6, k % 2 ? red : wht); z += 6; }
      box(i + 0.26, j + 0.26, i + 0.74, j + 0.74, z, z + 1, mat('#3c4250'));
      box(x0 + 0.04, j + 0.36, x1 - 0.04, j + 0.64, z + 1, z + 5, mat('#ffe08a', 0.1, 0.25));
      const tp = P(i + 0.5, j + 0.5, z + 9);
      poly([P(x0, j + 0.68, z + 5), P(x1, j + 0.68, z + 5), tp], red[1]);
      poly([P(x1, j + 0.32, z + 5), P(x1, j + 0.68, z + 5), tp], red[2]);
      // beam
      const b = P(i + 0.5, j + 0.5, z + 3);
      if (!night) { for (let k = 2; k < 22; k++) { if (k % 2 === 0) put(b[0] - k, b[1] - Math.round(k * 0.18), K('#fff1b8')); } }
      else {
        // dithered light cone sweeping to the upper-left, a shorter one to the right
        for (const [dir, len, slope, spread] of [[-1, 90, 0.22, 0.16], [1, 34, 0.12, 0.12]]) {
          for (let k = 2; k < len; k++) {
            const x = b[0] + dir * k, yc = b[1] - k * slope, half = 1 + k * spread;
            for (let y = Math.round(yc - half); y <= Math.round(yc + half); y++) {
              const fall = k / len, edge = Math.abs(y - yc) / half;
              if (x < 0 || y < 0 || x >= W || y >= H) continue;
              if (((x + y) & 1) === 0 && hash(x, y, 7) > fall * 0.9 + edge * 0.5) emit[y * W + x] = k < 6 ? NL.beam : nightAdd(buf[y * W + x]);
            }
          }
        }
      }
      box(x0 + 0.04, j + 0.36, x1 - 0.04, j + 0.64, z + 1, z + 5, mat('#ffe08a', 0.1, 0.25));
      { const lx0 = x0 + 0.04, lx1 = x1 - 0.04, ly0 = j + 0.36, ly1 = j + 0.64;
        emitPoly([P(lx0, ly1, z + 1), P(lx1, ly1, z + 1), P(lx1, ly1, z + 5), P(lx0, ly1, z + 5)], NL.warm2);
        emitPoly([P(lx1, ly0, z + 1), P(lx1, ly1, z + 1), P(lx1, ly1, z + 5), P(lx1, ly0, z + 5)], NL.warm); }
    }
    function sail(X, Y, r) {
      const hull = mat('#f4f0e8', 0.18, 0.4);
      box(X - 0.25, Y - 0.1, X + 0.25, Y + 0.1, -3, -1, hull);
      const top = P(X, Y, 12), b0 = P(X - 0.02, Y, -1), b1 = P(X + 0.25, Y, -1);
      poly([top, b0, b1], K('#fbfaf5'));
      poly([P(X - 0.02, Y, 10), P(X - 0.22, Y, -1), P(X - 0.02, Y, -1)], r < 0.5 ? PAL.mustard : K('#d2473a'));
      const p = P(X, Y + 0.35, -3); line(p[0] - 2, p[1], p[0] + 3, p[1], PAL.foam);
      if (night) { glow(top[0], top[1] - 1, K('#fbfaf5'), NL.warm2); const h2 = P(X + 0.25, Y, -1); glow(h2[0], h2[1], K('#fbfaf5'), NL.red); }
    }
    function ship(i, j) {
      const hm = mat('#2f3d57', 0.15, 0.35), dm = mat('#c9553d');
      box(i + 0.02, j + 0.3, i + 0.98, j + 0.7, -3, 1, hm);
      box(i + 0.04, j + 0.32, i + 0.96, j + 0.68, 1, 2, dm);
      const cc = ['#d94f3d', '#3f6fd1', '#d6a21e', '#2f9c8a', '#e9e4d8'];
      for (let k = 0; k < 4; k++) box(i + 0.3 + k * 0.15, j + 0.36, i + 0.44 + k * 0.15, j + 0.64, 2, 5 + (k % 2), mat(cc[Math.floor(hash(i, j, 40 + k) * cc.length)]));
      box(i + 0.08, j + 0.36, i + 0.24, j + 0.64, 2, 9, mat('#f4f0e8'));
      for (let a = 0.11; a < 0.24; a += 0.06) { const q = P(a + i, j + 0.64, 7); glow(q[0], q[1], K('#3b4a66'), NL.warm); }
      const bw = P(i + 0.98, j + 0.5, 1); glow(bw[0], bw[1], K('#2f3d57'), NL.warm2); const mt = P(i + 0.16, j + 0.5, 12); glow(mt[0], mt[1], K('#f4f0e8'), NL.red);
      const p = P(i + 1.0, j + 0.5, -3); line(p[0], p[1], p[0] + 4, p[1] + 1, PAL.foam);
    }
    function palm(X, Y) {
      const p = P(X, Y), tr = K('#8a6a44'), lf = K('#4f9a3c'), lh2 = K('#7cc055');
      for (let k = 0; k < 11; k++) put(p[0] + Math.round(Math.sin(k * 0.18) * 2), p[1] - k, tr);
      const tx = p[0] + Math.round(Math.sin(10 * 0.18) * 2), ty = p[1] - 11;
      for (const [dx, dy] of [[-5, 2], [5, 2], [-4, -2], [4, -2], [0, -4]]) { line(tx, ty, tx + dx, ty + dy, lf); put(tx + Math.round(dx / 2), ty + Math.round(dy / 2) - 1, lh2); }
    }
    function umbrella(x, y, r) {
      const c = r < 0.33 ? K('#d2473a') : r < 0.66 ? PAL.mustard : K('#3f6fd1');
      line(x, y, x, y - 6, K('#6b4a2f'));
      line(x - 3, y - 6, x + 3, y - 6, c); line(x - 2, y - 7, x + 2, y - 7, c); put(x, y - 8, c);
      put(x + 3, y, K('#f4f0e8')); put(x + 4, y, K('#f4f0e8'));
    }

    // ---------- night: tone everything down, then lay the lights on top ----------
    if (night) {
      for (let o = 0; o < W * H; o++) {
        if (emit[o]) { buf[o] = emit[o]; continue; }
        const v = buf[o]; buf[o] = pack(toneNight([v & 255, (v >> 8) & 255, (v >> 16) & 255]));
      }
    }
    // ---------- top fade (ordered dither) ----------
    if (opt.fade) {
      const bg = K(opt.fade.color), B = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
      const band = (y, r) => r ? Math.max(0, Math.min(1, (r[1] - y) / (r[1] - r[0]))) : 0;
      for (let y = 0; y < H; y++) {
        const a = Math.max(band(y, opt.fade.top), opt.fade.bottom ? band(H - 1 - y, opt.fade.bottom) : 0);
        if (a <= 0) continue;
        for (let x = 0; x < W; x++) if (B[(y & 3) * 4 + (x & 3)] < a * 16) { buf[y * W + x] = bg; tag[y * W + x] = 0; }
      }
    }
    if (animate) {
      const tone = (v) => pack(toneNight([v & 255, (v >> 8) & 255, (v >> 16) & 255]));
      const px = items.map(() => []);
      for (let o = 0; o < W * H; o++) if (tag[o]) px[tag[o] - 1].push(o);
      const live = [];
      items.forEach((it, k) => {
        if (it.k === 'turbine') { if (night) { it.w = tone(it.w); it.g = tone(it.g); } live.push(it); return; }
        if (!px[k].length) return;
        it.px = px[k];
        if (night) { it.on = it.nOn || tone(it.on); it.off = tone(it.off); }
        else if (it.nightOnly) return;
        if (it.k === 'wave' || it.k === 'surf') { const o = it.px[0]; it.x = o % W; it.y = (o / W) | 0; }
        if (it.k === 'blink' && !night) return;
        live.push(it);
      });
      buf.anim = { items: live, night };
    }
    return buf;
  }

  // ---------- animation: a frame = the still picture + the items at time t (seconds) ----------
  function frame(out, base, W, H, anim, t, dt) {
    out.set(base);
    const set = (x, y, c) => { if (x >= 0 && y >= 0 && x < W && y < H) out[y * W + x] = c; };
    for (const it of anim.items) {
      switch (it.k) {
        case 'wave': {
          // a swell rolls towards the shore (left): full dash, its middle pixel, then calm water
          const v = Math.sin(t * 1.6 + it.x * 0.11 - it.y * 0.04 + it.ph * 0.35);
          const n = it.px.length;
          for (let a = 0; a < n; a++) {
            const mid = a === (n >> 1);
            out[it.px[a]] = v > 0.35 || (mid && v > -0.2) ? it.on : it.off;
          }
          break;
        }
        case 'surf': {
          const v = Math.sin(t * 2.1 + (it.x + it.y) * 0.35 + it.ph);
          out[it.px[0]] = v > -0.1 ? it.on : it.off;
          break;
        }
        case 'win': {
          if (Math.random() < dt / (anim.night ? 25 : 45)) it.state = !it.state;
          const c = it.state ? it.on : it.off;
          for (const o of it.px) out[o] = c;
          break;
        }
        case 'blink': {
          const c = (t + it.ph) % 2 < 0.25 ? it.on : it.off;
          for (const o of it.px) out[o] = c;
          break;
        }
        case 'turbine': {
          const a0 = it.a0 + t * it.speed;
          for (let k = 0; k < 3; k++) {
            const a = a0 + k * 2.094;
            line(set, it.hx, it.hy, it.hx + Math.cos(a) * 14, it.hy + Math.sin(a) * 14, it.w);
            line(set, it.hx, it.hy, it.hx + Math.cos(a + 0.12) * 6, it.hy + Math.sin(a + 0.12) * 6, it.g);
          }
          break;
        }
      }
    }
  }
  function line(set, x0, y0, x1, y1, c) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let e = dx + dy;
    for (;;) { set(x0, y0, c); if (x0 === x1 && y0 === y1) break; const e2 = 2 * e; if (e2 >= dy) { e += dy; x0 += sx; } if (e2 <= dx) { e += dx; y0 += sy; } }
  }

  // Draws the scene; with opt.animate returns { step(t, dt) } that redraws the canvas at time t.
  function drawIso(canvas, W, H, opt) {
    canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext('2d');
    const img = ctx.createImageData(W, H), out = new Uint32Array(img.data.buffer);
    const base = isoScene(W, H, opt);
    if (!base.anim) { out.set(base); ctx.putImageData(img, 0, 0); return null; }
    const anim = base.anim;
    const step = (t, dt) => { frame(out, base, W, H, anim, t, dt); ctx.putImageData(img, 0, 0); };
    step(0, 0);
    return { step, canvas };
  }
  global.isoScene = isoScene; global.drawIso = drawIso; global.isoFrame = frame;
})(typeof window !== 'undefined' ? window : globalThis);
