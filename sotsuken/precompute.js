// Runs the thesis engine (index_region_alpha_demo.html, unchanged) once for every condition the page shows
// and writes layouts.json. One layout takes 1–3 s (OSQP falls back to ADMM), too slow to run on each slider move.
// Two versions: "thesis" = the engine as published; "fixed" = engine_fixed.html (made by fix_alignment.py), whose
// script replaces the engine's functions in the same page before the second run.
// The engine page and its lib/ and dataset/ sit at the root of the storyline_b4 gh-pages branch:
//   (repo root) python3 -m http.server 8765 &
//   cd sotsuken && NODE_PATH=<dir with playwright> node precompute.js   # writes sotsuken/layouts.json
// Run from this folder alone (engine and lib/ beside it): FIXED=engine_fixed.html node precompute.js
// Other data: DATA=mixed OUT=layouts_mixed.json reads dataset/<scale>_sessions_mixed.json (made by gen_dataset.py).
// α on the page is the slide's α: S(t) = (1−α)·K(cand, R) + α·K(cand, H). The engine's consistencyWeight
// runs the other way (larger = follow the reference order), so the engine gets consistencyWeight = 1 − α.
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.route(/googleapis|gstatic/, r => r.abort());
  await p.goto('http://localhost:8765/index_region_alpha_demo.html', { waitUntil: 'commit' });
  await p.waitForFunction(() => typeof annotateDataset === 'function' && typeof ensureOSQPReady === 'function', null, { timeout: 120000 });
  p.on('console', m => { if (m.type() === 'warning' && /^PROGRESS/.test(m.text())) console.log(m.text()); });
  const FIXED = process.env.FIXED || 'sotsuken/engine_fixed.html';
  const DATA = process.env.DATA || 'alpha_demo', OUT = process.env.OUT || 'layouts.json';
  const compute = async () => p.evaluate(async (DATA) => {
    await new Promise(r => ensureOSQPReady(r));
    const keys = ['municipality', 'prefecture', 'region'];
    const data = {};
    for (const k of keys) data[k] = await (await fetch('dataset/' + k + '_sessions_' + DATA + '.json')).json();
    const base0 = jQuery.extend(true, {}, options);
    const log = console.log; console.log = () => { };
    function run(json, cw, override) {
      const o = jQuery.extend(true, {}, base0);
      o.characters.toKeep = null; o.algorithm.consistencyWeight = cw; o.algorithm.baseOrderOverride = override || null;
      return annotateDataset(jQuery.extend(true, {}, json), o);
    }
    const slim = a => ({ timeStart: a.d3.timeStart, crossings: a.d3.metrics.crossingsTotal,
      time: a.d3.time.map(m => ({ order: m.sortedCharacters || [], y: m.d3 && m.d3.y ? Object.fromEntries((m.sortedCharacters || []).map(c => [c, m.d3.y[c]])) : null })) });
    // the figures: every α in 0.05 steps, each scale on its own (as the demo's renderAllDatasets)
    const layouts = {};
    for (let i = 0; i <= 20; i++) {
      const alpha = i / 20, key = alpha.toFixed(2);
      layouts[key] = {};
      for (const k of keys) layouts[key][k] = slim(run(data[k], 1 - alpha));
      console.warn('PROGRESS figures α=' + key);
    }
    // the trade-off: as the demo's renderTradeoffChart (weights by 0.2, both scales seeded with the finer
    // scale's baseOrder at weight 0, crossings normalised by their maximum over the weights)
    const W = [0, 0.2, 0.4, 0.6, 0.8, 1.0];
    function pair(A, B) {
      const seed = run(A, 0, null), baseOrders = seed.d3.time.map(m => m.d3 && m.d3.baseOrder ? m.d3.baseOrder.slice() : null);
      const pts = W.map(w => {
        const a = run(A, w, baseOrders), b = run(B, w, baseOrders);
        const r = computeCrossScaleComparisons([{ name: 'A', data: a }, { name: 'B', data: b }])[0];
        console.warn('PROGRESS trade-off w=' + w);
        return { alpha: +(1 - w).toFixed(2), cw: w, cross: r.crossingsTotal, k: r.kendallAvg || 0 };
      });
      const mx = Math.max(...pts.map(q => q.cross)) || 1;
      pts.forEach(q => { q.c = q.cross / mx; });
      return pts.sort((x, y) => x.alpha - y.alpha);
    }
    const tradeoff = [pair(data.municipality, data.prefecture), pair(data.prefecture, data.region)];
    console.log = log;
    return { layouts, tradeoff };
  }, DATA);
  const thesis = await compute();
  // swap in the fixed engine: its main script, minus the UI start-up, redefines the same globals
  await p.evaluate(async (path) => {
    const html = await (await fetch(path)).text();
    const doc = new DOMParser().parseFromString(html, 'text/html');
    const src = Array.from(doc.querySelectorAll('script:not([src])')).sort((a, b) => b.textContent.length - a.textContent.length)[0].textContent;
    const a = src.indexOf('$(document).ready('), b = src.indexOf('function ensureOSQPReady');
    const s = document.createElement('script'); s.textContent = src.slice(0, a) + src.slice(b); document.body.append(s);
  }, FIXED);
  const fixed = await compute();
  const out = { note: 'thesis engine index_region_alpha_demo.html (gh-pages 2026-06-18) and engine_fixed.html (fix_alignment.py); alpha = slide alpha, consistencyWeight = 1 - alpha', versions: { fixed, thesis } };
  fs.writeFileSync(OUT, JSON.stringify(out));
  console.log('wrote', OUT, fs.statSync(OUT).size, 'bytes');
  await b.close();
})();
