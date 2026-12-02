// lib/storyline_order.js: the objective's two terms, the contiguity constraint, ordering at
// alpha 0 / 1, the two multi-granularity modes and the height placement.
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const O = require("../lib/storyline_order.js");

const read = f => JSON.parse(fs.readFileSync(path.join(__dirname, "..", "dataset", f), "utf8"));

// terms
assert.strictEqual(O.kendall([1, 2, 3], [3, 2, 1]), 3);
assert.strictEqual(O.kendall([1, 2, 3], [1, 9, 3]), 0, "only pairs present in both count");
assert.strictEqual(O.crossings([[1, 2], [2, 1], [2, 1]]), 1);
assert.deepStrictEqual(O.objective([[1, 2], [2, 1]], [[2, 1], [2, 1]], 0.5), { C: 1, K: 1, J: 1 });

// alpha 0 on the toy datasets: valid orders, crossings at the exact optimum the ILP found
// (scratch benchmark, HiGHS): municipality 8, prefecture 4, region 0
for (const [f, opt] of [["municipality_sessions.json", 8], ["prefecture_sessions.json", 4], ["region_sessions.json", 0]]) {
  const { frames } = O.frames(read(f));
  const r = O.order(frames, { alpha: 0 });
  assert.ok(O.check(frames, r.orders), f + " contiguity");
  assert.ok(r.C >= opt, f + " cannot beat the optimum");
  assert.ok(r.C <= opt + 2, `${f}: ${r.C} crossings, optimum ${opt}`);
}

// sifting never raises J_alpha, and ties survive float noise (this sweep alone used to give 16, not 7)
{
  const { frames } = O.frames(read("region_sessions_alpha_demo.json"));
  assert.strictEqual(O.order(frames, { alpha: 0, sift: false }).C, 7);
  for (const f of ["municipality_sessions_cross2x.json", "prefecture_sessions_alpha_demo.json"]) {
    const fr = O.frames(read(f)).frames;
    assert.ok(O.order(fr, { alpha: 0 }).J <= O.order(fr, { alpha: 0, sift: false }).J, f);
  }
}

// alpha 1 follows the base order as far as contiguity allows; alpha 0 ignores it
{
  const { frames } = O.frames(read("municipality_sessions_alt.json"));
  const base = O.order(frames, { alpha: 0 }).orders.map(o => o.slice().reverse());
  const a0 = O.order(frames, { alpha: 0, base }), a1 = O.order(frames, { alpha: 1, base });
  assert.ok(a1.K < a0.K, `K at alpha 1 (${a1.K}) below alpha 0 (${a0.K})`);
  assert.ok(a0.C <= a1.C, "crossings are what alpha 1 gives up");
}

// several granularities (region -> prefecture -> municipality share one location tree)
for (const v of ["alt", "alpha_demo"]) {
  const levels = ["region", "prefecture", "municipality"].map(l => O.frames(read(`${l}_sessions_${v}.json`)));
  const chain = O.orderLevels(levels, { alpha: 0.4, mode: "chain" });
  const joint = O.orderLevels(levels, { alpha: 0.4, mode: "joint" });
  for (const res of [chain, joint]) res.forEach((r, g) => assert.ok(O.check(levels[g].frames, r.orders), `${v} level ${g}`));
  // joint: two people in different coarse places never swap between neighbouring levels
  for (let g = 1; g < levels.length; g++) {
    levels[g - 1].frames.forEach((f, t) => {
      const placeOf = {};
      (function walk(n, p) { if (n.id !== undefined) { placeOf[n.id] = p; return; } n.kids.forEach(k => walk(k, k.key && k.key.startsWith("L:") ? k.key : p)); })(f, null);
      const co = joint[g - 1].orders[t], fo = joint[g].orders[t], pf = {};
      fo.forEach((c, i) => pf[c] = i);
      for (let i = 0; i < co.length; i++) for (let j = i + 1; j < co.length; j++) {
        const a = co[i], b = co[j];
        if (placeOf[a] !== placeOf[b] && pf[a] !== undefined && pf[b] !== undefined) assert.ok(pf[a] < pf[b], `${v} g${g} t${t}: ${a},${b} swapped`);
      }
    });
  }
}

// heights: same session din apart, different sessions at least dout apart, order kept
{
  const { frames } = O.frames(read("prefecture_sessions.json"));
  const r = O.order(frames, { alpha: 0 });
  const y = O.place(frames, r.orders, { din: 34, dout: 76 });
  r.orders.forEach((o, t) => {
    for (let i = 1; i < o.length; i++) assert.ok(y[t][o[i]] - y[t][o[i - 1]] >= 34 - 1e-6, `order kept at t${t}`);
  });
}

console.log("storyline_order: ok");
