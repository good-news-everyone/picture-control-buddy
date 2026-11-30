// The photo strip of the desktop profile editor (spec/ui-pages.md "Photo strip"), modelled on the
// wizard's pair strip (lib/compare-view.js): a row of up to MAX_PHOTOS RAW thumbnails along the
// bottom of the viewer. A click shows a photo, × removes it, the "+ RAW" tile opens the picker; RAWs dropped
// anywhere on the page land here (lib/editor-app.js routes them). One profile for every photo: a
// switch keeps the profile, the strength and the edit history (applyEditorFrame keepHistory).
//
// Decoding: one RAW at a time through the core's loader (an open() makes the previous one stale,
// so the queue never overlaps), tagged "photo" so the core leaves the frames to this module
// (hooks.onLoaderUpdate). A decoded frame is kept with its photo ({w, h, rgb}, ~20 MB at 1600 px):
// a switch re-applies it without decoding. The first photo of every added batch is shown as soon
// as it is decoded (the last dropped RAW wins, as before); a RAW that fails stays as an error
// tile and leaves the shown frame alone. The 100% zoom re-reads the File of the shown photo:
// fileOf(gen) maps a loader generation to it.
//
// Exposure preview (spec/ui-pages.md "Exposure preview"): every photo has its own exposure in EV
// (thirds, ±3; 0 = as shot), set in the panel group "Exposure & ADL (for preview only)" right under
// Profile (built here, shown while a photo is) and drawn by the renderer (renderer.setExposure: 2^ev before the neutral). Preview only: the NP3 has no exposure,
// so it is never part of the profile, the history, the share link or the export (the export and
// link statuses say so while the shown photo is not at 0). A tile off 0 carries an EV badge.
//
// ADL preview (spec/ui-pages.md "ADL preview"), in the same group: every photo has an Active D-Lighting choice —
// "as shot" (the default: the camera's level from the NEF's MakerNote, lib/nef-adl.js; Auto or unknown is shown as
// Off) or Off / Low / Normal / High / Extra high — drawn by renderer.setAdl over the neutral (NX's ADL Off render).
// Preview only, like the exposure: ADL is a camera setting, never part of the NP3.
import { t } from "./i18n.js";
import { rawThumb } from "./raw-thumb.js";
import { rawErrorText } from "./editor-core.js";
import { resetButton, setChanged } from "./mark.js";
import { adlLevelOfCamera, cameraAdlOfFile } from "./nef-adl.js";

// the ADL levels as NX's sidecar values (sweep.ADL_LEVELS), with their names (translated)
export const ADL_NAMES = { 1: "Off", 2: "Low", 3: "Normal", 4: "High", 7: "Extra high" };

/** "+0.7 EV", "−1.0 EV", "0 EV" — an exposure in thirds of a stop. */
export function evText(ev) {
  if (Math.abs(ev) < 1e-9) return "0 EV";
  return `${ev > 0 ? "+" : "−"}${Math.abs(ev).toFixed(1)} EV`;
}

export const MAX_PHOTOS = 6;
export const isRawFile = (f) => /\.(nef|dng)$/i.test(f.name);

const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};

/** core: the editor core API; hooks: its hooks object; zoom: the desktop zoom (or null). */
export function createPhotoStrip({ core, hooks, zoom = null }) {
  const { loader, setStatus, applyEditorFrame, clearFrame, renderer, renderCurrent } = core;
  const stripEl = document.getElementById("strip");
  if (!stripEl) return null;
  const tilesEl = document.getElementById("strip-tiles") ?? stripEl;
  const { box: expBox, input: expInput, val: expVal, reset: expReset, adl: adlSelect } = buildExposureGroup();
  const picker = document.getElementById("file");
  const empty = document.getElementById("empty-drop");
  // { id, file, name, gen, status: "queued" | "decoding" | "ready" | "error", st, error }
  const photos = [];
  let seq = 0;
  let selectedId = null;      // the shown photo
  let wantId = null;          // the photo to show once it is decoded (a new batch, a click on a pending tile)
  let queue = Promise.resolve();

  // ---------- adding ----------
  /** Adds RAW files (others are ignored) up to MAX_PHOTOS; returns the decode queue's promise. */
  function add(files) {
    // a file already in the strip (same name, size and date) is not added twice
    const key = (f) => `${f.name}|${f.size}|${f.lastModified}`;
    const have = new Set(photos.map((p) => key(p.file)));
    const raws = [...files].filter(isRawFile);
    const dups = raws.filter((f) => have.has(key(f)));
    const fresh = raws.filter((f) => !have.has(key(f)));
    const take = fresh.slice(0, Math.max(0, MAX_PHOTOS - photos.length));
    const skipped = fresh.length - take.length;
    // the note goes after the decodes, or their "unpacking…" lines would hide it at once
    const note = skipped ? t("Up to {n} photos: {count} not added", { n: MAX_PHOTOS, count: skipped })
               : dups.length ? t("Already in the strip: {name}", { name: dups.map((f) => f.name).join(", ") }) : null;
    if (!take.length) { if (note) setStatus(note, "error"); return queue; }
    const added = take.map((file) => ({ id: ++seq, file, name: file.name, gen: null, status: "queued", st: null, error: null,
                                        ev: 0, adl: "shot", camAdl: undefined }));
    photos.push(...added);
    // the camera's ADL (MakerNote 0x0022) for the "as shot" choice; usually known long before the decode ends
    for (const p of added) cameraAdlOfFile(p.file).then((c) => { p.camAdl = c; if (p.id === selectedId) applyAdl(); });
    wantId = added[0].id;
    for (const p of added) queue = queue.then(() => decode(p));
    if (note) queue = queue.then(() => setStatus(note, "error"));
    render();
    return queue;
  }

  async function decode(p) {
    if (!photos.includes(p)) return;          // removed while queued
    p.status = "decoding";
    const done = loader.open(p.file, { tag: "photo" });
    p.gen = loader.generation;                // open() bumps the generation synchronously
    zoom?.decodeStarted(done);                // the zoom's decoder jobs wait for this decode
    render();
    await done;
  }

  hooks.onLoaderUpdate = (st) => {
    if (st.tag !== "photo") return false;
    if (st.type === "busy") { setStatus(t("unpacking {name}…", { name: st.name }), "progress"); return true; }
    const p = photos.find((x) => x.gen === st.gen);
    if (!p) return true;                      // removed while decoding
    if (st.type === "error") {
      p.status = "error";
      p.error = `${rawErrorText(st.code)}${st.detail ? " — " + st.detail : ""}`;
      if (wantId === p.id) wantId = null;
      setStatus(`${st.name}: ${p.error}`, "error");
      render();
    } else if (st.type === "ready") {
      p.status = "ready";
      p.st = st;
      if (wantId === p.id || selectedId === null) { wantId = null; show(p); }
      else { setStatus(t("Ready")); render(); }
    }
    return true;
  };

  // ---------- showing, removing ----------
  function show(p) {
    selectedId = p.id;
    renderer.setExposure(p.ev);               // the photo's own exposure and ADL previews, before the frame is drawn
    renderer.setAdl(levelOf(p));
    applyEditorFrame(p.st, { keepHistory: true });
    syncExposure();
    render();
  }

  // ---------- the exposure preview of the shown photo ----------
  const shown = () => photos.find((x) => x.id === selectedId) ?? null;
  function syncExposure() {
    const p = shown();
    if (!expBox) return;
    expBox.hidden = !p;
    const ev = p?.ev ?? 0;
    // the group's changed mark and its reset, as the profile groups: off 0 EV or off the ADL as shot
    setChanged(expBox, ev !== 0 || (p?.adl ?? "shot") !== "shot", expReset);
    if (adlSelect) {
      const cam = p ? adlLevelOfCamera(p.camAdl) : null;
      const shotOpt = adlSelect.querySelector('option[value="shot"]');
      const vars = { level: cam ? t(ADL_NAMES[cam]) : t("unknown, shown as Off") };
      shotOpt.textContent = t("As shot ({level})", vars);
      shotOpt.dataset.i18nVars = JSON.stringify({ level: cam ? ADL_NAMES[cam] : "unknown, shown as Off" });
      adlSelect.value = String(p?.adl ?? "shot");
    }
    expInput.value = String(Math.round(ev * 3));
    // the track fill up to the value, as the panel sliders (--fill, css/common.css)
    expInput.style.setProperty("--fill", `${(100 * (Number(expInput.value) + 9) / 18).toFixed(1)}%`);
    expVal.textContent = evText(ev);
    expVal.classList.toggle("on", ev !== 0);
  }
  let expRaf = 0;
  function setExposure(ev, { final = true } = {}) {
    const p = shown();
    if (!p) return;
    p.ev = Math.round(ev * 3) / 3;
    syncExposure();
    if (renderer.setExposure(p.ev)) {
      if (final) { cancelAnimationFrame(expRaf); expRaf = 0; renderCurrent(); }
      else if (!expRaf) expRaf = requestAnimationFrame(() => { expRaf = 0; renderCurrent(); });
    }
    if (final) render();                      // the tile's EV badge
  }
  // the ADL choice of the shown photo: "shot" or a level (1 Off, 2, 3, 4, 7)
  const levelOf = (p) => (p.adl === "shot" ? adlLevelOfCamera(p.camAdl) ?? 1 : p.adl);
  function applyAdl() {
    const p = shown();
    syncExposure();
    if (p && renderer.setAdl(levelOf(p))) renderCurrent();
  }
  function setAdl(choice) {
    const p = shown();
    if (!p) return;
    p.adl = choice === "shot" ? "shot" : Number(choice);
    applyAdl();
    render();
  }
  adlSelect?.addEventListener("change", () => { setAdl(adlSelect.value); adlSelect.blur(); });
  // the "as shot (<level>)" option names a translated level: rebuilt on a language switch
  new MutationObserver(() => syncExposure()).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  function resetPreview() { setAdl("shot"); setExposure(0); }
  if (expInput) {
    expInput.addEventListener("input", () => setExposure(Number(expInput.value) / 3, { final: false }));
    expInput.addEventListener("change", () => setExposure(Number(expInput.value) / 3));
    expInput.addEventListener("dblclick", () => setExposure(0));
  }
  // The panel group right under Profile: the slider, its value and the note that it is not in the NP3.
  function buildExposureGroup() {
    const mk = (tag, attrs = {}, text = null) => {
      const e = document.createElement(tag);
      for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
      if (text != null) e.textContent = text;
      return e;
    };
    const box = mk("details", { class: "grp", "data-group": "exposure", hidden: "" });
    box.open = true;
    const summary = mk("summary", {});
    summary.append(mk("span", { "data-i18n": "Exposure & ADL (for preview only)" }, t("Exposure & ADL (for preview only)")));
    const reset = resetButton("Reset group", () => resetPreview());
    summary.append(reset);
    const input = mk("input", { type: "range", id: "exp", min: "-9", max: "9", step: "1", value: "0",
      title: t("Double-click: back to the exposure as shot"), "data-i18n-title": "Double-click: back to the exposure as shot" });
    const val = mk("span", { id: "exp-val" }, "0 EV");
    const top = mk("div", { class: "top" });
    top.append(mk("label", { class: "lbl", for: "exp", "data-i18n": "Exposure of this photo" }, t("Exposure of this photo")), val);
    const ctl = mk("div", { class: "ctl" });
    ctl.append(top, input);
    // Active D-Lighting: as shot (the camera's level) or a level, as NX Studio offers it
    const adl = mk("select", { id: "adl" });
    const opt = (value, key, vars = null) => {
      const o = mk("option", { value, "data-i18n": key }, t(key, vars ?? undefined));
      if (vars) o.dataset.i18nVars = JSON.stringify(vars);
      return o;
    };
    adl.append(opt("shot", "As shot ({level})", { level: "unknown, shown as Off" }),
      ...[1, 2, 3, 4, 7].map((v) => opt(String(v), ADL_NAMES[v])));
    const adlTop = mk("div", { class: "top" });
    adlTop.append(mk("label", { class: "lbl", for: "adl", "data-i18n": "Active D-Lighting" }, t("Active D-Lighting")));
    const adlRow = mk("div", { class: "ctl adl-row" });
    adlRow.append(adlTop, adl);
    const note = mk("div", { class: "exp-note", "data-i18n": "Preview only. Not saved in the recipe (NP3): set exposure compensation and Active D-Lighting on the camera." },
      t("Preview only. Not saved in the recipe (NP3): set exposure compensation and Active D-Lighting on the camera."));
    box.append(summary, ctl, adlRow, note);
    const profile = document.querySelector('#panel-scroll details.grp[data-group="strength"]');
    if (profile) profile.after(box); else document.getElementById("panel-scroll")?.prepend(box);
    return { box, input, val, reset, adl };
  }

  /** The note for the export / link statuses while the shown photo has a preview set: off 0 EV, or an ADL other than
   *  as shot (lib/transfer.js). */
  function exportNote() {
    const p = shown();
    if (!p) return null;
    const parts = [];
    if (p.ev) parts.push(evText(p.ev));
    if (p.adl !== "shot") parts.push(`ADL ${t(ADL_NAMES[p.adl])}`);
    return parts.length ? t("the preview ({what}) is not in the NP3", { what: parts.join(", ") }) : null;
  }

  function select(p) {
    if (p.status === "ready") { if (p.id !== selectedId) show(p); }
    else if (p.status !== "error") { wantId = p.id; render(); }
  }

  function remove(p) {
    const i = photos.indexOf(p);
    if (i < 0) return;
    photos.splice(i, 1);
    if (wantId === p.id) wantId = null;
    if (selectedId === p.id) {
      selectedId = null;
      // the neighbour takes its place: the next decoded photo, else the previous one
      const next = [...photos.slice(i), ...photos.slice(0, i).reverse()].find((x) => x.status === "ready");
      if (next) { show(next); return; }
      renderer.setExposure(0);
      renderer.setAdl(1);
      syncExposure();
      clearFrame();
      setStatus(t("Open a RAW to see the profile"));
    }
    render();
  }

  // ---------- the tiles ----------
  function tile(p) {
    const box = el("div", "ph-th");
    box.dataset.photoId = String(p.id);
    box.dataset.state = p.status;
    if (p.status !== "ready") box.classList.add("inactive");
    if (p.status === "error") box.classList.add("bad");
    if (p.id === selectedId) box.classList.add("selected");
    if (p.id === wantId) box.classList.add("wanted");
    if (p.st) {
      const src = rawThumb(p.st.image);
      const c = document.createElement("canvas");
      c.width = src.width; c.height = src.height;
      c.getContext("2d").drawImage(src, 0, 0);
      box.append(c);
    } else {
      box.append(el("div", "ph-th-empty"));
    }
    const caption = p.status === "error" ? t("RAW error") : p.status === "ready" ? null : t("decoding…");
    if (caption) box.append(el("span", `ph-th-badge${p.status === "error" ? " bad" : ""}`, caption));
    else if (p.ev) {
      const b = el("span", "ph-th-badge ev", evText(p.ev));
      b.title = t("Exposure preview only, not in the NP3");
      box.append(b);
    }
    box.title = [p.name, p.error].filter(Boolean).join(" — ");
    const rm = el("button", "ph-th-x", "×");
    rm.type = "button";
    rm.title = t("Remove the photo");
    rm.setAttribute("aria-label", `${t("Remove the photo")}: ${p.name}`);
    rm.addEventListener("click", (e) => { e.stopPropagation(); remove(p); });
    box.append(rm);
    if (p.status !== "error") {
      box.tabIndex = 0;
      box.setAttribute("role", "button");
      box.setAttribute("aria-label", `${p.name}${caption ? " — " + caption : ""}`);
      if (p.id === selectedId) box.setAttribute("aria-pressed", "true");
      box.addEventListener("keydown", (e) => {
        if (e.target !== box || (e.key !== "Enter" && e.key !== " ")) return;
        e.preventDefault();
        select(p);
      });
    }
    box.addEventListener("click", () => select(p));
    return box;
  }

  // the add tile at the end of the strip: a click opens the RAW picker; disabled when full
  function addTile() {
    const b = el("button", "ph-add");
    b.type = "button";
    b.id = "strip-add";
    const full = photos.length >= MAX_PHOTOS;
    b.disabled = full;
    b.title = full ? t("Up to {n} photos: remove one to add another", { n: MAX_PHOTOS })
                   : t("Add RAW files (up to {n}) or drop them anywhere on the page", { n: MAX_PHOTOS });
    b.append(el("span", "ph-add-plus", "+"), el("span", "ph-add-text", `${photos.length}/${MAX_PHOTOS}`));
    b.addEventListener("click", () => picker?.click());
    return b;
  }

  function render() {
    // a focused tile keeps the keyboard focus across the rebuild
    const focused = tilesEl.contains(document.activeElement) ? document.activeElement.dataset?.photoId : null;
    tilesEl.replaceChildren(...photos.map(tile), addTile());
    if (focused) tilesEl.querySelector(`.ph-th[data-photo-id="${focused}"]`)?.focus();
    if (empty) empty.hidden = photos.length > 0;
  }
  render();

  return {
    add, remove: (id) => { const p = photos.find((x) => x.id === id); if (p) remove(p); },
    select: (id) => { const p = photos.find((x) => x.id === id); if (p) select(p); },
    fileOf: (gen) => photos.find((x) => x.gen === gen)?.file ?? null,
    setExposure, setAdl, exportNote,
    /** For the tests: the photos as plain records and the decode queue. */
    get photos() {
      return photos.map(({ id, name, status, gen, ev, adl, camAdl }) =>
        ({ id, name, status, gen, ev, adl, camAdl, level: levelOf({ adl, camAdl }), selected: id === selectedId }));
    },
    get idle() { return queue; },
    get selectedId() { return selectedId; },
    el: stripEl,
  };
}
