// Re-runs the thesis evaluation (crossings vs consistency across granularities) with
// lib/storyline_order.js: for alpha 0..1 and both modes, crossings summed over the levels and
// Kendall distance between neighbouring levels (pairs present in both, summed over frames).
//   node scripts/eval_order.js            -> table for the alt and alpha_demo datasets
const fs = require("fs");
const path = require("path");
const O = require("../lib/storyline_order.js");

const read = f => JSON.parse(fs.readFileSync(path.join(__dirname, "..", "dataset", f), "utf8"));
const alphas = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1];

for (const v of ["alt", "alpha_demo"]) {
  const levels = ["region", "prefecture", "municipality"].map(l => O.frames(read(`${l}_sessions_${v}.json`)));
  console.log(`\n${v}: region -> prefecture -> municipality`);
  console.log("alpha | chain: crossings  kendall | joint: crossings  kendall");
  for (const alpha of alphas) {
    const row = [alpha.toFixed(1).padStart(5)];
    for (const mode of ["chain", "joint"]) {
      const res = O.orderLevels(levels, { alpha, mode });
      const C = res.reduce((s, r) => s + O.crossings(r.orders), 0);
      let K = 0;
      for (let g = 1; g < res.length; g++) {
        const shift = levels[g].t0 - levels[g - 1].t0;
        res[g].orders.forEach((o, t) => { const b = res[g - 1].orders[t + shift]; if (b) K += O.kendall(b, o); });
      }
      row.push(`${String(C).padStart(9)} ${String(K).padStart(8)}`);
    }
    console.log(row.join(" | "));
  }
}
