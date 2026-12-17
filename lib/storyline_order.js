// Line ordering for storylines, written as the objective it minimises:
//
//   J_alpha = (1 - alpha) * C + alpha * K
//
//   C  crossings: pairs present in two neighbouring frames whose up/down order flips
//   K  Kendall distance of each frame's order to a base order B_t (pairs present in both),
//      B_t = the order the coarser granularity gave that frame
//
// Hard constraint in every frame: the lines of a session, and of every location-tree node,
// are contiguous (StoryFlow's relationship tree). alpha = 0 is pure crossing reduction,
// alpha = 1 follows the base order as closely as the constraint allows.
//
// order()       barycenter sweeps whose key mixes the neighbouring frames' positions with the
//               base position by alpha (the thesis' rank blend), then sifting that lowers J_alpha
//               itself; the best J_alpha seen is kept.
// orderLevels() coarse -> fine. "chain": a level's base order is the coarser level's result.
//               "joint": additionally the coarser level's place order is fixed, so two people in
//               different coarse places never swap between levels (only moves inside a place can).
// place()       heights for fixed orders (din inside a session, dout between, isotonic regression).
// scripts/test_storyline_order.js checks these; scripts/eval_order.js re-runs the evaluation.
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.StorylineOrder = factory();
})(this, function () {
  // ---- frames: one relationship tree per time step ----
  // tree node: { key, kids: [...] }, leaf: { id }. Keys: "L:<location node id>", "S:<session id>".
  function frames(ds) {
    var path = {}, synth = 0;
    (function walk(n, pre) {
      (n.children || []).forEach(function (ch) {
        var key = "L:" + (ch.id !== undefined && ch.id !== null ? ch.id : "n" + (synth++));
        var p = pre.concat([key]);
        if (ch.id !== undefined && ch.id !== null) path[ch.id] = p;
        walk(ch, p);
      });
    })(ds.locationTree || {}, []);
    var S = ds.sessions, t0 = Infinity, t1 = -Infinity;
    S.forEach(function (s) { t0 = Math.min(t0, s.start); t1 = Math.max(t1, s.end); });
    var out = [];
    for (var t = t0; t < t1; t++) {
      var root = { key: "root", kids: [] }, seen = {};
      S.forEach(function (s) {
        if (!(s.start <= t && t < s.end)) return;
        var mem = s.members.filter(function (m) { if (seen[m]) return false; seen[m] = true; return true; });
        if (!mem.length) return;
        var n = root;
        (path[s.location] || ["L:" + s.location]).concat(["S:" + s.id]).forEach(function (k) {
          var nx = n.kids.find(function (x) { return x.key === k; });
          if (!nx) { nx = { key: k, kids: [] }; n.kids.push(nx); }
          n = nx;
        });
        mem.forEach(function (m) { n.kids.push({ id: m }); });
      });
      out.push(root);
    }
    return { t0: t0 === Infinity ? 0 : t0, frames: out };
  }

  function leaves(n) { return n.id !== undefined ? [n.id] : [].concat.apply([], n.kids.map(leaves)); }
  function groups(n) { // the line set of every internal node (each must be contiguous)
    if (n.id !== undefined) return [];
    var out = [leaves(n)];
    n.kids.forEach(function (k) { out = out.concat(groups(k)); });
    return out;
  }

  // ---- the two terms ----
  function kendall(a, b) { // pairs present in both whose order differs
    var pb = {}; b.forEach(function (c, i) { pb[c] = i; });
    var common = a.filter(function (c) { return pb[c] !== undefined; }), n = 0;
    for (var i = 0; i < common.length; i++) for (var j = i + 1; j < common.length; j++) if (pb[common[i]] > pb[common[j]]) n++;
    return n;
  }
  function crossings(orders) { var n = 0; for (var t = 1; t < orders.length; t++) n += kendall(orders[t - 1], orders[t]); return n; }
  function baseDistance(orders, base) { var n = 0; if (base) orders.forEach(function (o, t) { if (base[t]) n += kendall(o, base[t]); }); return n; }
  function objective(orders, base, alpha) {
    var C = crossings(orders), K = baseDistance(orders, base);
    return { C: C, K: K, J: (1 - alpha) * C + alpha * K };
  }

  // contiguity of every session and tree node, and the same people as the frame
  function check(fr, orders) {
    return fr.every(function (f, t) {
      var o = orders[t], pos = {};
      o.forEach(function (c, i) { pos[c] = i; });
      if (o.length !== leaves(f).length || leaves(f).some(function (c) { return pos[c] === undefined; })) return false;
      return groups(f).every(function (g) {
        var idx = g.map(function (c) { return pos[c]; }).sort(function (a, b) { return a - b; });
        return idx[idx.length - 1] - idx[0] + 1 === idx.length;
      });
    });
  }

  // ---- arrange one frame's tree by per-line keys; fixedRank(t, key) orders nodes it ranks first ----
  // Ties keep the tree's own order (n is never the tree being sifted unless mutate is set).
  function arrangeTree(n, key, fixedRank, t, mutate) {
    if (n.id !== undefined) return { order: [n.id], k: key(n.id) };
    var parts = n.kids.map(function (ch) { var r = arrangeTree(ch, key, fixedRank, t, mutate); r.fix = fixedRank ? fixedRank(t, ch.key) : undefined; r.node = ch; return r; });
    parts.sort(function (a, b) {
      var fa = a.fix !== undefined, fb = b.fix !== undefined;
      if (fa && fb && a.fix !== b.fix) return a.fix - b.fix;
      if (fa !== fb) return fa ? -1 : 1;
      // positions are normalised fractions: treat float noise as a tie, so ties keep the tree's order
      return Math.abs(a.k - b.k) < 1e-9 ? 0 : a.k - b.k;
    });
    if (mutate) n.kids = parts.map(function (p) { return p.node; }); // sifting starts from this order
    var order = [].concat.apply([], parts.map(function (p) { return p.order; }));
    var ks = order.map(key);
    return { order: order, k: ks.reduce(function (s, x) { return s + x; }, 0) / ks.length };
  }

  function order(fr, opts) {
    opts = opts || {};
    var alpha = opts.alpha || 0, base = opts.base || null, fixedRank = opts.fixedRank || null, T = fr.length;
    var trees = fr.map(function (f) { return JSON.parse(JSON.stringify(f)); });
    var orders = trees.map(function (f, t) {
      if (opts.seed && opts.seed[t]) return arrangeByRef(t, [opts.seed[t]]);
      return leaves(f);
    });
    function posOf(o) { var p = {}; o.forEach(function (c, i) { p[c] = o.length > 1 ? i / (o.length - 1) : 0.5; }); return p; }
    function arrangeByRef(t, refs) {
      var cur = posOf(orders && orders[t] ? orders[t] : leaves(trees[t])), rp = refs.map(posOf), bp = base && base[t] ? posOf(base[t]) : null;
      var key = function (c) {
        var v = rp.filter(function (p) { return p[c] !== undefined; }).map(function (p) { return p[c]; });
        var nb = v.length ? v.reduce(function (s, x) { return s + x; }, 0) / v.length : cur[c];
        var b = bp && bp[c] !== undefined ? bp[c] : nb;
        return (1 - alpha) * nb + alpha * b; // the rank blend
      };
      return arrangeTree(fr[t], key, fixedRank, t, false).order;
    }
    var score = function () { return objective(orders, base, alpha).J; };
    var best = orders.map(function (o) { return o.slice(); }), bestJ = score();
    var keep = function () { var j = score(); if (j < bestJ - 1e-9) { bestJ = j; best = orders.map(function (o) { return o.slice(); }); } };
    for (var it = 0; it < (opts.iters === undefined ? 8 : opts.iters); it++) {
      for (var t = 1; t < T; t++) orders[t] = arrangeByRef(t, [orders[t - 1]]);
      for (t = T - 2; t >= 0; t--) orders[t] = arrangeByRef(t, [orders[t + 1]]);
      keep();
    }
    orders = best.map(function (o) { return o.slice(); });
    trees.forEach(function (f, t) { arrangeTree(f, (function (p) { return function (c) { return p[c]; }; })(posOf(orders[t])), fixedRank, t, true); });
    if (opts.sift !== false) { sift(trees, orders, base, alpha, fixedRank, opts.budget || 400000); keep(); }
    var r = objective(best, base, alpha);
    return { orders: best, C: r.C, K: r.K, J: r.J };
  }

  // Sifting on J_alpha: in each frame, at each node, move one child to the slot among its siblings
  // that lowers the frame's share of J_alpha; fixed-rank siblings are not moved.
  function sift(trees, orders, base, alpha, fixedRank, budget) {
    var T = trees.length;
    var cost = function (t, o) {
      var c = (t > 0 ? kendall(orders[t - 1], o) : 0) + (t + 1 < T ? kendall(o, orders[t + 1]) : 0);
      return (1 - alpha) * c + alpha * (base && base[t] ? kendall(o, base[t]) : 0);
    };
    for (var round = 0; round < 20 && budget > 0; round++) {
      var improved = false;
      for (var t = 0; t < T; t++) {
        var cur = cost(t, orders[t]);
        (function visit(n) {
          if (n.id !== undefined) return;
          var kids = n.kids, frozen = fixedRank && kids.some(function (k) { return fixedRank(t, k.key) !== undefined; });
          if (!frozen) for (var i = 0; i < kids.length && budget > 0; i++) {
            for (var j = 0; j < kids.length; j++) {
              if (i === j) continue;
              var saved = kids.slice(), k = kids.splice(i, 1)[0]; kids.splice(j, 0, k);
              var o = leaves(trees[t]), c = cost(t, o); budget--;
              if (c < cur - 1e-9) { cur = c; orders[t] = o; improved = true; break; }
              kids.length = 0; Array.prototype.push.apply(kids, saved);
            }
          }
          kids.forEach(visit);
        })(trees[t]);
      }
      if (!improved) break;
    }
  }

  // ---- several granularities, coarse -> fine ----
  // levels: [{t0, frames}] built by frames() from the same story at each granularity.
  function orderLevels(levels, opts) {
    opts = opts || {};
    var alpha = opts.alpha === undefined ? 0.4 : opts.alpha, mode = opts.mode || "chain", out = [];
    levels.forEach(function (lv, g) {
      var prev = out[g - 1], base = null, fixedRank = null;
      if (prev) {
        var shift = lv.t0 - levels[g - 1].t0;
        base = lv.frames.map(function (_, t) { return prev.orders[t + shift] || null; });
        if (mode === "joint") {
          // rank of each coarse place (its key in the shared location tree) in the coarse order
          var placeRank = levels[g - 1].frames.map(function (f, t) {
            var pos = {}; (prev.orders[t] || []).forEach(function (c, i) { pos[c] = i; });
            var rank = {};
            (function walk(n) { if (n.id !== undefined) return; if (n.key.indexOf("L:") === 0) rank[n.key] = Math.min.apply(null, leaves(n).map(function (c) { return pos[c]; })); n.kids.forEach(walk); })(f);
            return rank;
          });
          fixedRank = function (t, key) { var r = placeRank[t + shift]; return r ? r[key] : undefined; };
        }
      }
      var res = order(lv.frames, { alpha: prev ? alpha : 0, base: base, fixedRank: fixedRank, iters: opts.iters, sift: opts.sift, seed: base });
      res.base = base;
      out.push(res);
    });
    return out;
  }

  // ---- heights for fixed orders ----
  // groupOf(t, id) -> session key; lines of one session are din apart, sessions at least dout apart
  // (samePlaceGap between sessions under one place, when given). Each line is pulled toward its
  // height in the neighbouring frames; the order and the gaps hold (isotonic regression, PAV).
  function place(fr, orders, opts) {
    opts = opts || {};
    var DIN = opts.din || 34, DOUT = opts.dout || 76, T = fr.length;
    var sessionOf = fr.map(function (f) { var m = {}; (function walk(n, s) { if (n.id !== undefined) { m[n.id] = s; return; } n.kids.forEach(function (k) { walk(k, k.key && k.key.indexOf("S:") === 0 ? k.key : s); }); })(f, null); return m; });
    var blocks = orders.map(function (o, t) {
      var list = [];
      o.forEach(function (c) { var last = list[list.length - 1]; if (last && last.s === sessionOf[t][c]) last.mem.push(c); else list.push({ s: sessionOf[t][c], mem: [c] }); });
      list.forEach(function (b, i) { b.after = i + 1 < list.length ? DOUT : 0; });
      return list;
    });
    var y = blocks.map(function (bl) { var r = {}, acc = 0; bl.forEach(function (b) { b.mem.forEach(function (c, k) { if (k) acc += DIN; r[c] = acc; }); acc += b.after; }); return r; });
    for (var it = 0; it < (opts.iters || 80); it++) {
      for (var t = 0; t < T; t++) {
        var bl = blocks[t]; if (!bl.length) continue;
        var z = [], w = [], shift = 0;
        bl.forEach(function (b) {
          var sum = 0, n = 0;
          b.mem.forEach(function (c, k) { [t - 1, t + 1].forEach(function (u) { if (u >= 0 && u < T && y[u][c] !== undefined) { sum += y[u][c] - k * DIN; n++; } }); });
          z.push((n ? sum / n : y[t][b.mem[0]]) - shift); w.push(b.mem.length);
          shift += (b.mem.length - 1) * DIN + b.after;
        });
        var st = [];
        z.forEach(function (v, i) { st.push({ v: v, w: w[i], n: 1 }); while (st.length > 1 && st[st.length - 2].v > st[st.length - 1].v) { var a = st.pop(), p = st.pop(); st.push({ v: (a.v * a.w + p.v * p.w) / (a.w + p.w), w: a.w + p.w, n: a.n + p.n }); } });
        var fit = []; st.forEach(function (g) { for (var k = 0; k < g.n; k++) fit.push(g.v); });
        shift = 0;
        bl.forEach(function (b, i) { var top = fit[i] + shift; b.mem.forEach(function (c, k) { y[t][c] = top + k * DIN; }); shift += (b.mem.length - 1) * DIN + b.after; });
      }
    }
    return y;
  }

  return { frames: frames, leaves: leaves, kendall: kendall, crossings: crossings, objective: objective, check: check,
    order: order, orderLevels: orderLevels, place: place };
});
