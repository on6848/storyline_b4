// Context layers over a drawn storyline (storyline_drilldown.html), from
// dataset/bungo_context.json:
//   eras         shaded columns behind everything (Layer 1)
//   movements    a halo in the movement's hue under each member's line for
//                the span of the affiliation (Layer 4)
//   events       a capsule around the participants of a salon / magazine
//                for as long as they take part (Layer 5)
//   interactions marks on both people at the time; hovering one draws the
//                Bezier chord between them (Layer 6)
// Lines are read from what drawStoryFlow drew (path.line data, 2px samples),
// so the layers follow whatever layout is on screen. Elements that belong to
// one person carry data-owner, so focus/pinning dims them with the line.
var StorylineLayers = (function () {
  var KIND_COLORS = { dispute: "#d62728", collaboration: "#1f77b4", mentorship: "#2ca02c", friendship: "#ff7f0e", magazine: "#c9a227", salon: "#8e44ad" };
  var LAYERS = ["eras", "movements", "events", "interactions"];

  function css() {
    if (document.getElementById("storylineLayersStyle")) return;
    var st = document.createElement("style");
    st.id = "storylineLayersStyle";
    st.textContent = [
      ".ctxLayer { pointer-events: none; }",
      ".ctxEra { fill: #64748b; }",
      ".ctxEraLabel { font: 700 12px sans-serif; fill: #475569; }",
      ".ctxMovement { fill: none; stroke-linecap: round; stroke-linejoin: round; opacity: 0.4; }",
      ".ctxEvent { stroke-dasharray: 5 3; stroke-width: 2; }",
      ".ctxEventLabel { font: 700 12px sans-serif; paint-order: stroke; stroke: #fff; stroke-width: 3px; }",
      ".ctxInteraction { pointer-events: all; cursor: help; }",
      ".ctxInteraction .ctxChord, .ctxInteraction .ctxChordLabel { opacity: 0; transition: opacity 0.15s; pointer-events: none; }",
      ".ctxInteraction:hover .ctxChord, .ctxInteraction:hover .ctxChordLabel { opacity: 1; }",
      ".ctxChord { fill: none; stroke-width: 2.5; }",
      ".ctxChordLabel { font: 700 12px sans-serif; paint-order: stroke; stroke: #fff; stroke-width: 3px; }"
    ].join("\n");
    document.head.appendChild(st);
  }

  // svg: the d3 selection drawStoryFlow drew into; o: { context, xOfYear,
  // step, top, bottom, on: { eras, movements, events, interactions } }.
  function draw(svg, o) {
    css();
    svg.selectAll(".ctxLayer").remove();
    var node = svg.node(), firstLine = node.querySelector("path.line");
    var samples = {};
    svg.selectAll("path.line").each(function (d) {
      var s = d && d.d3 && d.d3.points && d.d3.points._samples;
      if (s && (d.branchOf === undefined || d.branchOf === null)) samples[d.id] = s;
    });
    function yAt(id, x) {
      var s = samples[id];
      if (!s) return undefined;
      var y = s.y[Math.round(x / o.step) - s.i0];
      return y === undefined || isNaN(y) ? undefined : y;
    }
    function layer(name, beforeLines) {
      var g = document.createElementNS("http://www.w3.org/2000/svg", "g");
      g.setAttribute("class", "ctxLayer ctx-" + name);
      node.insertBefore(g, beforeLines ? (name === "eras" ? node.firstChild : firstLine) : null);
      return d3.select(g);
    }
    // x positions (every 2px) from one year to another
    function xsBetween(from, to) {
      var xs = [], x0 = o.xOfYear(from), x1 = o.xOfYear(to);
      for (var x = Math.ceil(x0 / o.step) * o.step; x <= x1; x += o.step) xs.push(x);
      return xs;
    }
    // one person's line between two years, split where it is not drawn
    function linePath(id, from, to) {
      var d = "", pen = false;
      xsBetween(from, to).forEach(function (x) {
        var y = yAt(id, x);
        if (y === undefined) { pen = false; return; }
        d += (pen ? "L" : "M") + x + "," + y.toFixed(1);
        pen = true;
      });
      return d;
    }

    if (o.on.eras) {
      var eras = layer("eras", true);
      o.context.eras.forEach(function (e, i) {
        var x0 = Math.max(0, o.xOfYear(e.from)), x1 = o.xOfYear(e.to);
        if (x1 <= x0) return;
        eras.append("rect").attr("class", "ctxEra").attr("x", x0).attr("width", x1 - x0)
          .attr("y", o.top - 30).attr("height", o.bottom - o.top + 30).attr("opacity", i % 2 ? 0.07 : 0.03);
        eras.append("text").attr("class", "ctxEraLabel").attr("x", x0 + 6).attr("y", o.top - 14).text(e.name);
      });
    }

    if (o.on.movements) {
      var mv = layer("movements", true);
      o.context.movements.forEach(function (m) {
        m.members.forEach(function (s) {
          var d = linePath(s.id, s.from, s.to);
          if (!d) return;
          mv.append("path").attr("class", "ctxMovement").attr("d", d).attr("data-owner", s.id)
            .attr("stroke", m.color).attr("stroke-width", 13).append("title").text(m.name);
        });
      });
    }

    if (o.on.events) {
      var ev = layer("events", true), evLabels = layer("eventLabels", false); // labels above the lines
      o.context.jointEvents.forEach(function (e) {
        var color = KIND_COLORS[e.kind] || "#888";
        var from = d3.min(e.participants, function (p) { return p.from; }), to = d3.max(e.participants, function (p) { return p.to; });
        // per x: the span of the participants taking part then, in runs
        var runs = [], run = null;
        xsBetween(from, to).forEach(function (x) {
          var year = o.yearOfX(x), ys = [];
          e.participants.forEach(function (p) {
            var y = p.from <= year && year <= p.to ? yAt(p.id, x) : undefined;
            if (y !== undefined) ys.push(y);
          });
          if (!ys.length) { run = null; return; }
          if (!run) runs.push(run = []);
          run.push({ x: x, top: d3.min(ys) - 14, bottom: d3.max(ys) + 14 });
        });
        var area = d3.svg.area().x(function (p) { return p.x; }).y0(function (p) { return p.bottom; }).y1(function (p) { return p.top; }).interpolate("basis");
        runs.forEach(function (r, i) {
          if (r.length < 2) return;
          ev.append("path").attr("class", "ctxEvent").attr("d", area(r))
            .attr("fill", color).attr("fill-opacity", 0.16).attr("stroke", color)
            .append("title").text(e.name + (e.note ? "\n" + e.note : ""));
          if (!i) evLabels.append("text").attr("class", "ctxEventLabel").attr("x", r[0].x + 4).attr("y", r[0].top - 4).attr("fill", color).text(e.name);
        });
      });
    }

    if (o.on.interactions) {
      var ix = layer("interactions", false);
      o.context.interactions.forEach(function (it) {
        var color = KIND_COLORS[it.kind] || "#555";
        var x = Math.round(o.xOfYear((it.from + it.to) / 2) / o.step) * o.step, ya = yAt(it.a, x), yb = yAt(it.b, x);
        if (ya === undefined || yb === undefined) return;
        var g = ix.append("g").attr("class", "ctxInteraction");
        g.append("title").text(it.name + (it.note ? "\n" + it.note : ""));
        // the chord bows out to the right, more for people further apart
        var k = Math.max(40, Math.min(160, Math.abs(yb - ya) / 2));
        g.append("path").attr("class", "ctxChord").attr("stroke", color)
          .attr("d", "M" + x + "," + ya + "C" + (x + k) + "," + ya + " " + (x + k) + "," + yb + " " + x + "," + yb);
        if (it.to > it.from) { // a dispute over months: its span as a bar on both lines
          [it.a, it.b].forEach(function (id) {
            var d = linePath(id, it.from, it.to);
            if (d) g.append("path").attr("d", d).attr("fill", "none").attr("stroke", color).attr("stroke-width", 4).attr("opacity", 0.8);
          });
        }
        [ya, yb].forEach(function (y) {
          g.append("path").attr("d", "M" + x + "," + (y - 7) + "l7,7l-7,7l-7,-7z").attr("fill", color).attr("stroke", "#fff").attr("stroke-width", 1.5);
        });
        g.append("text").attr("class", "ctxChordLabel").attr("x", x + k * 0.75 + 6).attr("y", (ya + yb) / 2 + 4).attr("fill", color).text(it.name);
      });
    }
  }

  // Legend chips (movement hues, event/interaction kinds) for a container element.
  function legend(el, context) {
    el.innerHTML = "";
    context.movements.forEach(function (m) {
      var chip = document.createElement("span");
      chip.className = "ctxChip";
      chip.innerHTML = '<i style="background:' + m.color + '"></i>';
      chip.appendChild(document.createTextNode(m.name));
      chip.title = m.note || "";
      el.appendChild(chip);
    });
  }

  return { draw: draw, legend: legend, LAYERS: LAYERS, KIND_COLORS: KIND_COLORS };
})();
