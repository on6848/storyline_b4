// Focus + context for storyline pages: hover tracing and up to 7 pinned people.
//
// Every element that belongs to a person carries data-owner="<person id>"
// (branch lines, connectors, work markers, badges and chips use their owner's
// id) and takes its colour from var(--owner-<id>). The root element gets
// data-focus="p3 p7 ..." for the hovered + pinned people; a stylesheet
// generated once per root dims every other owned element and thickens the
// focused lines, so a hover is a single attribute write. Pinning recolours by
// setting one custom property per person: pinned people get a high-contrast
// hue (kept while pinned), everyone else neutral grey (the hovered person
// keeps their own colour); with no pins the page's own colours come back.
var StorylineFocus = (function () {
  // Tableau 10, first seven: distinct hues that stay apart for colour-blind viewers too.
  var PIN_COLORS = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948", "#b07aa1"];
  var MUTED = "#c3c8cf";
  var MAX_PINS = PIN_COLORS.length;
  var DIM = 0.15;

  function ownerOf(el) {
    var hit = el && el.closest ? el.closest("[data-owner]") : null;
    return hit ? hit.getAttribute("data-owner") : null;
  }

  // owners: [{ id, color }] for every real person on the page.
  function attach(root, owners) {
    if (root.__storylineFocus) root.__storylineFocus.destroy();
    var base = {}, pins = [], hover = null; // pins: [{ id, color }]
    owners.forEach(function (o) { base[o.id] = o.color; });

    var sheet = document.createElement("style");
    sheet.textContent = [
      ".focusRoot [data-owner] { transition: opacity 0.15s; }",
      ".focusRoot[data-focus] [data-owner] { opacity: " + DIM + "; }"
    ].concat(owners.map(function (o) {
      var on = '.focusRoot[data-focus~="p' + o.id + '"] ';
      return on + '[data-owner="' + o.id + '"] { opacity: 1; }\n' +
        on + '.line[data-owner="' + o.id + '"], ' + on + '.branchConnector[data-owner="' + o.id + '"] { stroke-width: calc(var(--w, 5px) + 1.5px); }';
    })).join("\n");
    root.appendChild(sheet);
    root.classList.add("focusRoot");

    function apply() {
      var active = pins.map(function (p) { return p.id; });
      if (hover !== null && active.indexOf(hover) < 0) active.push(hover);
      if (active.length) root.setAttribute("data-focus", active.map(function (id) { return "p" + id; }).join(" "));
      else root.removeAttribute("data-focus");
      owners.forEach(function (o) {
        var pin = pins.filter(function (p) { return p.id === String(o.id); })[0];
        var hovered = hover === String(o.id);
        root.style.setProperty("--owner-" + o.id, pins.length && !hovered ? (pin ? pin.color : MUTED) : pin ? pin.color : base[o.id]);
      });
    }

    function toggle(id) {
      id = String(id);
      var at = pins.map(function (p) { return p.id; }).indexOf(id);
      if (at >= 0) { pins.splice(at, 1); apply(); return; }
      if (pins.length >= MAX_PINS) pins.shift(); // the oldest pin makes room
      var used = pins.map(function (p) { return p.color; });
      pins.push({ id: id, color: PIN_COLORS.filter(function (c) { return used.indexOf(c) < 0; })[0] });
      apply();
    }

    function onOver(e) {
      var id = ownerOf(e.target);
      if (id !== hover) { hover = id; apply(); }
    }
    function onLeave() { if (hover !== null) { hover = null; apply(); } }
    function onClick(e) {
      var id = ownerOf(e.target);
      if (id === null) { pins = []; apply(); } else toggle(id);
    }
    root.addEventListener("mouseover", onOver);
    root.addEventListener("mouseleave", onLeave);
    root.addEventListener("click", onClick);
    apply();

    var api = {
      toggle: toggle,
      pins: function () { return pins.map(function (p) { return p.id; }); },
      clear: function () { pins = []; hover = null; apply(); },
      destroy: function () {
        root.removeEventListener("mouseover", onOver);
        root.removeEventListener("mouseleave", onLeave);
        root.removeEventListener("click", onClick);
        sheet.remove();
        root.removeAttribute("data-focus");
        delete root.__storylineFocus;
      }
    };
    root.__storylineFocus = api;
    return api;
  }

  return { attach: attach, PIN_COLORS: PIN_COLORS, MAX_PINS: MAX_PINS };
})();
