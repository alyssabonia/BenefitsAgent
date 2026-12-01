// Start-screen animation (Figma 01 / D01): the agent filling in a program's form,
// field by field, from what she already told us. Shared by the app and the preview.
// It looks for <div data-demo></div>, builds the card inside it, and loops through a few
// sample forms. With "reduce motion" on, it shows the first form already filled.
(function () {
  "use strict";
  var SCENES = [
    { site: "MyChildCareMA", prog: "Child care help", fields: [
      ["Provider name", "Little Oaks Learning Center"],
      ["Provider address", "1180 Gorham St, Lowell, MA"],
      ["Days and hours", "Mon–Fri, 8:00am–5:30pm"]] },
    { site: "DTA Connect", prog: "SNAP", fields: [
      ["People in your household", "3"],
      ["Monthly income", "$2,140 · cash and tips"],
      ["Rent and utilities", "$1,250 a month"]] },
    { site: "Massachusetts WIC", prog: "WIC", fields: [
      ["Children under 5", "Mia, age 3"],
      ["Gets MassHealth or SNAP", "Applying for SNAP"],
      ["Best time to call", "Weekdays after 6pm"]] },
  ];
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }

  function build(root, scene) {
    root.textContent = "";
    var head = el("div", "dhead");
    head.appendChild(el("span", "chip navy", scene.site + " · " + scene.prog));
    var status = el("span", "chip dstatus", "Starting…");
    head.appendChild(status);
    root.appendChild(head);
    var rows = scene.fields.map(function (f) {
      var wrap = el("div", "drow");
      wrap.appendChild(el("div", "dlab", f[0]));
      var box = el("div", "dfield");
      var val = el("span", "dval");
      var tag = el("span", "dtag", "✓ Filled");
      box.appendChild(val); box.appendChild(tag);
      wrap.appendChild(box);
      root.appendChild(wrap);
      return { box: box, val: val, tag: tag, text: f[1] };
    });
    var foot = el("div", "dfoot", "Filling in what you already told us…");
    root.appendChild(foot);
    return { status: status, rows: rows, foot: foot };
  }

  function finish(ui) {
    ui.status.textContent = "Ready for you to check";
    ui.status.classList.add("ok");
    ui.foot.textContent = "All set. You check it and submit.";
    ui.foot.classList.add("done");
  }

  function run(root) {
    if (root.__demo) return;
    root.__demo = true;
    root.setAttribute("aria-hidden", "true");
    if (reduce) {
      var ui0 = build(root, SCENES[0]);
      ui0.rows.forEach(function (r) { r.val.textContent = r.text; r.tag.classList.add("on"); });
      finish(ui0);
      return;
    }
    var s = 0, timer = null;
    function alive() { return document.body.contains(root); }
    function later(fn, ms) { timer = setTimeout(function () { if (alive()) fn(); }, ms); }
    function scene() {
      var ui = build(root, SCENES[s]);
      root.classList.remove("fade");
      var i = 0;
      later(function () { ui.status.textContent = "Filling…"; field(); }, 700);
      function field() {
        if (i > 0) ui.rows[i - 1].box.classList.remove("on");
        if (i >= ui.rows.length) {
          finish(ui);
          later(function () { root.classList.add("fade"); later(function () { s = (s + 1) % SCENES.length; scene(); }, 450); }, 2200);
          return;
        }
        var r = ui.rows[i], n = 0;
        r.box.classList.add("on");
        (function type() {
          n += 1;
          r.val.textContent = r.text.slice(0, n);
          if (n < r.text.length) later(type, 38);
          else { r.tag.classList.add("on"); i += 1; later(field, 380); }
        })();
      }
    }
    scene();
  }

  function scan() {
    var nodes = document.querySelectorAll("[data-demo]");
    for (var k = 0; k < nodes.length; k++) run(nodes[k]);
  }
  // Screens are redrawn by the app (React) and the preview (innerHTML), so keep looking.
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", scan); else scan();
  setInterval(scan, 400);
})();
