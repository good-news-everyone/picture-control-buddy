// Pixel type: font sizes snapped to whole device pixels (index.html and recipes.html).
//
// A pixel font is only even when one of its pixels covers a whole number of screen pixels. Press Start 2P is
// drawn on an 8 px grid, Departure Mono on an 11 px grid. At other sizes the glyph edges land between screen
// pixels and the same letters come out 1 or 2 pixels wide: the text "jumps". So each size role is rounded to
// the nearest whole number of screen pixels per font pixel for the current devicePixelRatio (which also follows
// the browser zoom and the OS scaling). The small UI roles fall back to the system font when no whole-pixel
// size is within 15 % of the design size: on a 1× screen 16.5 px Departure Mono would be 1.5 screen pixels per
// font pixel, and both neighbours (11 and 22 px) are too far off.
//
// Sets on <html>: --ps16 … --ps48 (Press Start 2P sizes), --dm22, --dm16, --dm11 (Departure Mono sizes) and
// --dm16f, --dm11f (their font family: var(--ui) or var(--body)). Also keeps .wrap at a whole-pixel offset.
(function () {
  var root = document.documentElement;
  // name, grid px, design scale (font px → CSS px), may fall back to the system font
  var ROLES = [["ps16", 8, 2], ["ps24", 8, 3], ["ps32", 8, 4], ["ps40", 8, 5], ["ps48", 8, 6],
               ["dm22", 11, 2], ["dm16", 11, 1.5, true], ["dm11", 11, 1, true]];
  var mq = null;
  function snap() {
    var dpr = window.devicePixelRatio || 1;
    for (var i = 0; i < ROLES.length; i++) {
      var r = ROLES[i], want = r[2] * dpr;
      var m = Math.max(1, Math.ceil(want - 0.5 - 1e-9));          // nearest whole screen pixels, ties go down
      var scale = m / dpr, pixel = !r[3] || Math.abs(scale - r[2]) / r[2] <= 0.15;
      root.style.setProperty("--" + r[0], +(r[1] * (pixel ? scale : r[2])).toFixed(3) + "px");
      if (r[3]) root.style.setProperty("--" + r[0] + "f", pixel ? "var(--ui)" : "var(--body)");
    }
    root.setAttribute("data-px-dpr", dpr);
    wrap();
    if (mq) mq.removeEventListener("change", snap);
    mq = matchMedia("(resolution: " + dpr + "dppx)");
    mq.addEventListener("change", snap);
  }
  // A centred .wrap whose left edge falls between screen pixels shifts every glyph by a fraction:
  // narrow it by a pixel or two so that the edge is whole.
  function wrap() {
    var dpr = window.devicePixelRatio || 1, cw = root.clientWidth, w = 1160;
    if (cw > 1160) {
      for (var k = 0; k <= 8; k++) {
        var left = (cw - (1160 - k)) / 2 * dpr;
        if (Math.abs(left - Math.round(left)) < 0.01) { w = 1160 - k; break; }
      }
    }
    root.style.setProperty("--wrap-max", w + "px");
  }
  snap();
  addEventListener("resize", wrap);
  addEventListener("DOMContentLoaded", wrap);
  addEventListener("load", wrap);
})();
