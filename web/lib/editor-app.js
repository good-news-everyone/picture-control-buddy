// The profile editor (spec/ui-pages.md): the entry of picture-control-editor.html and
// picture-control-editor-mobile.html. Desktop: up to six RAWs in the photo strip along the bottom of the viewer
// (lib/photo-strip.js; the + tile, the empty-state button or a drop anywhere on the page), one
// shown at a time under one profile; mobile: one RAW at a time. All NP3 tools on the editor core (lib/editor-core.js), NP3 import / export /
// share link, resets to the neutral defaults (spec/ui.md decision #2, the standalone
// semantics) or to the chosen starting point (a Fuji recipe, lib/start-point.js). No pairs,
// JPEG targets, fit, report or versions — those live in the fitting wizard
// (picture-control-jpg-fit.html). The page opens straight into the editor; an NP3 can be
// imported and edited before any RAW is opened; a ?np3= share link is applied at start.
import { t, register, initLang, reTranslate } from "./i18n.js";
import { mountLangMenu } from "./lang-select.js";
import { mountInfoPop } from "./info-pop.js";
import DICT_RU from "./i18n-editor-ru.js";
import DICT_DE from "./i18n-editor-de.js";
import DICT_FR from "./i18n-editor-fr.js";
import { createEditorCore, $ } from "./editor-core.js";
import { createEditorZoom } from "./editor-zoom.js";
import { loadRecipes, mountStartPoint } from "./start-point.js";
import { createPhotoStrip, isRawFile } from "./photo-strip.js";

// The editor pages are translated (EN / RU / DE / FR, the landing's languages): the language is
// picked before the core builds the panel, so every widget is created in it. A switch made later
// re-translates the data-i18n* texts in place; the status line follows below.
register("ru", DICT_RU);
register("de", DICT_DE);
register("fr", DICT_FR);
initLang();

const hooks = {};   // the desktop zoom (lib/editor-zoom.js) plugs its onDrawn / onFrame in below
// the Fuji recipes of the starting point load beside the models; without them the select is not shown
const recipesReady = loadRecipes().catch((e) => { console.warn("starting point: no recipes", e); return []; });
// exportNote: the export / link statuses say that the exposure preview of the shown photo is not in the NP3
let strip = null;
const core = await createEditorCore({ extraState: { step: "edit" }, hooks,
                                      transfer: { exportNote: () => strip?.exportNote() ?? null } });
const { state, setStatus, renderer, loader, panel, hist, curveEditor, blendingView, gradingView,
        beforeAfter, transfer, renderCurrent, getBaseline, setBaseline } = core;

// ---------- 100% zoom (desktop page only: spec/ui-zoom-plan.md "Profile editor") ----------
// The loader transfers the RAW bytes to its worker, so the zoom's hold re-reads the File of the shown
// photo: the strip maps a loader generation to it (the frame event carries the generation). The mobile
// page has no zoom markup and no hooks.
const zoom = core.isMobile ? null : createEditorZoom({ core, hooks, getFile: (gen) => strip?.fileOf(gen) ?? null });

// ---------- the photo strip (desktop: spec/ui-pages.md "Photo strip") ----------
// Up to six RAWs, one shown at a time; the profile, the strength and the history are shared.
strip = core.isMobile ? null : createPhotoStrip({ core, hooks, zoom });

// ---------- opening RAWs: the picker, the empty-state button, a drop anywhere on the page ----------
// Desktop: the RAWs join the strip (the first new one is shown when decoded). Mobile: a new RAW
// replaces the frame; the profile and the strength are kept.
function openRaw(file) {
  return strip ? strip.add([file]) : loader.open(file);
}
function openRaws(files) {
  if (!files.length) return;
  if (strip) strip.add(files);
  else for (const f of files) openRaw(f);   // mobile: one at a time, the last one wins
}

$("empty-drop")?.addEventListener("click", () => $("file").click());
$("file")?.addEventListener("change", (ev) => { const fs = [...ev.target.files]; ev.target.value = ""; openRaws(fs); });
const dropTargets = [$("strip"), $("empty-drop")].filter(Boolean);
for (const ev2 of ["dragenter", "dragover"]) document.addEventListener(ev2, (e) => {
  e.preventDefault();
  for (const d of dropTargets) d.classList.add("over");
});
for (const ev2 of ["dragleave", "drop"]) document.addEventListener(ev2, (e) => {
  e.preventDefault();
  if (e.type === "dragleave" && e.relatedTarget) return;   // still inside the page
  for (const d of dropTargets) d.classList.remove("over");
});
// Routing by extension: an NP3 is imported, the RAWs of one drop are opened together; a JPEG
// target belongs to the fitting wizard (spec/ui-pages.md) — a hint, no decode.
document.addEventListener("drop", (e) => {
  const files = [...(e.dataTransfer?.files || [])];
  for (const f of files) if (!isRawFile(f)) routeFile(f);
  openRaws(files.filter(isRawFile));
});

function routeFile(f) {
  const ext = (f.name.split(".").pop() || "").toLowerCase();
  if (ext === "np3") transfer.importFile(f);
  else if (ext === "nef" || ext === "dng") openRaws([f]);
  else if (ext === "jpg" || ext === "jpeg") {
    setStatus(t("{name}: JPEG targets are used by the fitting wizard (picture-control-jpg-fit.html)", { name: f.name }), "error");
  } else {
    setStatus(t("Unsupported file: {name} — drop a NEF, DNG or NP3", { name: f.name }), "error");
  }
}

setStatus(t("Open a RAW to see the profile"));

// ---------- language ----------
// A status written before the switch is re-translated when it is a plain string of the
// dictionaries ("Ready", "Open a RAW to see the profile"); one with a file name or an error
// stays as written until the next status. Written in place, not through setStatus: the mobile
// page would show the same status again as a toast.
let shownLang = document.documentElement.lang;
if ($("lang-btn")) mountLangMenu($("lang-btn"), $("lang-menu"), (lang) => {
  state.status = reTranslate(state.status, shownLang);
  shownLang = lang;
  if ($("status")) $("status").textContent = state.status;
});
// the hotkeys behind the (i) of the icon row (the desktop page; the mobile one has its Info sheet)
if ($("info-btn") && $("hotkeys")) mountInfoPop($("info-btn"), $("hotkeys"));   // the mobile page has #info-btn (its own sheet) but no hotkeys panel
// ---------- the starting point: Neutral or a Fuji recipe (spec/ui-pages.md "Starting point") ----------
// Mounted before the ?np3= import, so a recipe link opens with its recipe selected.
const startPoint = mountStartPoint({ core, hooks, recipes: await recipesReady });
transfer.importFromUrl(); // the ?np3= share parameter, if any

// For the end-to-end tests and lib/mobile.js: the state and the entry points. `mobile` and
// `onStatus` are the core's hooks (mobile.js registers its shell and its toast listener).
window.__np3app = { state, panel, renderer, loader, renderCurrent, curveEditor, blendingView,
                    gradingView, transfer, beforeAfter, hist, getBaseline, setBaseline, routeFile,
                    openRaw, openRaws, shell: core.shell, zoom, startPoint, strip };
Object.defineProperties(window.__np3app, {
  mobile: { get: () => core.mobile, set: (m) => { core.mobile = m; }, enumerable: true },
  onStatus: { get: () => core.onStatus, set: (fn) => { core.onStatus = fn; }, enumerable: true },
});
if (core.isMobile) await import("./mobile.js");
