// Active D-Lighting preview on GPU (spec/ui-pages.md "ADL preview"): NX's ADL over the Off render, which is what our
// neutral development is (spec/memory/adl-as-shot.md). The model (model/adl.json, research/adl/export.py): per level
// (2 Low, 3 Normal, 4 High, 7 Extra high) an N x N table of the log2 luma gain over (log2 Y, log2 B) — Y the
// luminance of the linearized neutral, B Y's log blurred with a Gaussian of sigma = model.sigma x the frame's long
// side; read bilinearly between bin centres (clamped), linear RGB x 2^gain, clipped to 1. Fitted on 13 NX frames;
// against NX, leave one frame out: dE2000 0.55 / 0.78 / 1.08 / 1.31 (two identical NX exports differ by ~0.5).
//
// Passes (own programs, framebuffer and textures; units 4-6, 2D only — unit 1 keeps the dev LUT's 3D binding):
//   base(src, w, h): log2 Y averaged over d x d blocks (d = max(1, floor(sigma_px / 4))), then a separable Gaussian
//                    of sigma_px / d with edge clamping -> a small R32F texture (cached per source and size);
//   apply(src, dst, w, h, level, base, map): dst = the ADL'd sRGB; map [a b c d e f] takes an output pixel centre
//                    to the base frame's continuous pixel coordinates (identity for the main frame, the region's
//                    affine for the 100% zoom), so a region uses the main frame's base.
import { program, texture } from "./neutral.js";

export const ADL_LEVELS = [2, 3, 4, 7];      // the NX sidecar values: Low, Normal, High, Extra high (Off is 1)

/** model/adl.json, or null when it is missing (the preview is then off). */
export async function fetchAdl(base = "") {
  try {
    const r = await fetch(`${base}model/adl.json`);
    return r.ok ? await r.json() : null;
  } catch { return null; }
}

const SRGB = `
float toLin(float c) { return c <= 0.04045 ? c / 12.92 : pow((max(c, 0.0) + 0.055) / 1.055, 2.4); }
float toSrgb(float c) { return c <= 0.0031308 ? c * 12.92 : 1.055 * pow(max(c, 1e-12), 1.0 / 2.4) - 0.055; }
float logY(vec3 s) {
  vec3 l = vec3(toLin(s.r), toLin(s.g), toLin(s.b));
  return log2(max(dot(l, vec3(0.2126, 0.7152, 0.0722)), exp2(-14.0)));
}`;

const LOGY_FRAG = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform sampler2D uSrc; uniform ivec2 uSize; uniform int uD;
out vec4 o;
${SRGB}
void main() {
  ivec2 q = ivec2(gl_FragCoord.xy);
  float s = 0.0; float n = 0.0;
  for (int dy = 0; dy < 64; dy++) {
    if (dy >= uD) break;
    for (int dx = 0; dx < 64; dx++) {
      if (dx >= uD) break;
      ivec2 p = min(q * uD + ivec2(dx, dy), uSize - 1);
      s += logY(texelFetch(uSrc, p, 0).rgb); n += 1.0;
    }
  }
  o = vec4(s / n, 0.0, 0.0, 1.0);
}`;

const BLUR_FRAG = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform sampler2D uSrc; uniform ivec2 uSize; uniform ivec2 uDir; uniform float uSigma; uniform int uR;
out vec4 o;
void main() {
  ivec2 q = ivec2(gl_FragCoord.xy);
  float s = 0.0, wsum = 0.0;
  for (int k = -128; k <= 128; k++) {
    if (k < -uR || k > uR) continue;
    float w = exp(-float(k * k) / (2.0 * uSigma * uSigma));
    s += w * texelFetch(uSrc, clamp(q + uDir * k, ivec2(0), uSize - 1), 0).r; wsum += w;
  }
  o = vec4(s / wsum, 0.0, 0.0, 1.0);
}`;

const APPLY_FRAG = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform sampler2D uSrc; uniform sampler2D uBase; uniform sampler2D uTab;
uniform ivec2 uBaseSize; uniform float uD; uniform float uMap[6];
uniform float uLo; uniform int uN;
out vec4 o;
${SRGB}
float baseAt(vec2 m) {                       // m: base-frame continuous pixel coords -> bilinear on the small base
  vec2 u = clamp(m / uD - 0.5, vec2(0.0), vec2(uBaseSize - 1));
  ivec2 i = min(ivec2(u), uBaseSize - 2); vec2 f = u - vec2(i);
  if (uBaseSize.x < 2 || uBaseSize.y < 2) return texelFetch(uBase, ivec2(0), 0).r;
  float a = texelFetch(uBase, i, 0).r, b = texelFetch(uBase, i + ivec2(1, 0), 0).r;
  float c = texelFetch(uBase, i + ivec2(0, 1), 0).r, d = texelFetch(uBase, i + ivec2(1, 1), 0).r;
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float gainAt(float x, float b) {             // the table: row = log2 Y bin, column = log2 B bin; bilinear between centres
  float n = float(uN);
  float u = clamp((x - uLo) / -uLo * n - 0.5, 0.0, n - 1.0), v = clamp((b - uLo) / -uLo * n - 0.5, 0.0, n - 1.0);
  int i = min(int(u), uN - 2), j = min(int(v), uN - 2); float fu = u - float(i), fv = v - float(j);
  float t00 = texelFetch(uTab, ivec2(j, i), 0).r, t10 = texelFetch(uTab, ivec2(j, i + 1), 0).r;
  float t01 = texelFetch(uTab, ivec2(j + 1, i), 0).r, t11 = texelFetch(uTab, ivec2(j + 1, i + 1), 0).r;
  return mix(mix(t00, t10, fu), mix(t01, t11, fu), fv);
}
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy);
  vec4 s = texelFetch(uSrc, p, 0);
  vec2 c = vec2(p) + 0.5;
  vec2 m = vec2(uMap[0] * c.x + uMap[1] * c.y + uMap[2], uMap[3] * c.x + uMap[4] * c.y + uMap[5]);
  float g = gainAt(logY(s.rgb), baseAt(m));
  vec3 l = min(vec3(toLin(s.r), toLin(s.g), toLin(s.b)) * exp2(g), vec3(1.0));
  o = vec4(toSrgb(l.r), toSrgb(l.g), toSrgb(l.b), s.a);
}`;

export class AdlPass {
  constructor(gl, model) {
    this.gl = gl;
    this.model = model;
    this.logyProg = program(gl, LOGY_FRAG);
    this.blurProg = program(gl, BLUR_FRAG);
    this.applyProg = program(gl, APPLY_FRAG);
    this.fbo = gl.createFramebuffer();
    this.tabs = new Map();
    for (const lv of ADL_LEVELS) {
      const vals = model.levels[String(lv)];
      if (!vals) continue;
      const t = texture(gl, 4, gl.TEXTURE_2D);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, model.n, model.n, 0, gl.RED, gl.FLOAT, new Float32Array(vals));
      this.tabs.set(lv, t);
    }
    this._base = null;          // { key, tex, w, h, d } — the base of the last source
    this._tmp = [];
  }

  has(level) { return this.tabs.has(level); }

  _draw(dst, w, h) {
    const gl = this.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, dst, 0);
    gl.viewport(0, 0, w, h);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  _small(i, w, h) {
    const gl = this.gl;
    let t = this._tmp[i];
    if (!t || t.w !== w || t.h !== h) {
      if (t) gl.deleteTexture(t.tex);
      const tex = texture(gl, 6, gl.TEXTURE_2D);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, w, h, 0, gl.RED, gl.FLOAT, null);
      t = this._tmp[i] = { tex, w, h };
    }
    return t.tex;
  }

  /** The blurred log2 luma of a w x h sRGB texture (the main frame's neutral); key — the caller's cache key. */
  base(src, w, h, key) {
    if (this._base && this._base.key === key) return this._base;
    const gl = this.gl;
    const sigmaPx = this.model.sigma * Math.max(w, h);
    const d = Math.max(1, Math.min(64, Math.floor(sigmaPx / 4)));
    const sw = Math.max(1, Math.ceil(w / d)), sh = Math.max(1, Math.ceil(h / d));
    const sig = sigmaPx / d, r = Math.min(128, Math.ceil(3 * sig));
    const a = this._small(0, sw, sh), b = this._small(1, sw, sh);
    let p = this.logyProg;
    gl.useProgram(p);
    gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, src);
    gl.uniform1i(gl.getUniformLocation(p, "uSrc"), 4);
    gl.uniform2i(gl.getUniformLocation(p, "uSize"), w, h);
    gl.uniform1i(gl.getUniformLocation(p, "uD"), d);
    this._draw(a, sw, sh);
    p = this.blurProg;
    gl.useProgram(p);
    gl.uniform1i(gl.getUniformLocation(p, "uSrc"), 5);
    gl.uniform2i(gl.getUniformLocation(p, "uSize"), sw, sh);
    gl.uniform1f(gl.getUniformLocation(p, "uSigma"), sig);
    gl.uniform1i(gl.getUniformLocation(p, "uR"), r);
    gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, a);
    gl.uniform2i(gl.getUniformLocation(p, "uDir"), 1, 0);
    this._draw(b, sw, sh);
    gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, b);
    gl.uniform2i(gl.getUniformLocation(p, "uDir"), 0, 1);
    this._draw(a, sw, sh);
    this._base = { key, tex: a, w: sw, h: sh, d, mainW: w, mainH: h };
    return this._base;
  }

  /** dst = ADL `level` of src (both w x h RGBA32F sRGB); base from base(); map — output px centre -> base frame px. */
  apply(src, dst, w, h, level, base, map = [1, 0, 0, 0, 1, 0]) {
    const gl = this.gl, p = this.applyProg;
    gl.useProgram(p);
    gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, src);
    gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, base.tex);
    gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, this.tabs.get(level));
    gl.uniform1i(gl.getUniformLocation(p, "uSrc"), 4);
    gl.uniform1i(gl.getUniformLocation(p, "uBase"), 5);
    gl.uniform1i(gl.getUniformLocation(p, "uTab"), 6);
    gl.uniform2i(gl.getUniformLocation(p, "uBaseSize"), base.w, base.h);
    gl.uniform1f(gl.getUniformLocation(p, "uD"), base.d);
    gl.uniform1fv(gl.getUniformLocation(p, "uMap"), new Float32Array(map));
    gl.uniform1f(gl.getUniformLocation(p, "uLo"), this.model.lo);
    gl.uniform1i(gl.getUniformLocation(p, "uN"), this.model.n);
    this._draw(dst, w, h);
  }
}
