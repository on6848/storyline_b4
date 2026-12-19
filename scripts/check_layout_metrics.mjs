#!/usr/bin/env node
// Cross-view placement consistency check for storyline_drilldown.html.
//
// Drives the drill-down page in headless Chrome through fixed navigation
// chains, once with every view laid out on its own (baseline) and once
// anchored to the view on screen (ANCHOR.on), and compares what is drawn
// before/after each step (screen y of every frame point):
//   orderKendall       mean per-frame normalised Kendall distance of the real
//                      people's vertical order (drill/roll-up <= 0.23, level switch <= 0.25)
//   yShift p50/p90     |dy| of real people's frame points / canvas height (p90 <= 0.28)
//   outsideStability   orderKendall over people outside the changed subtree (<= 0.05)
//   anchorContainment  share of the changed subtree's people whose new y lies
//                      in their old y interval, widened on both sides by the
//                      subtree's own growth (new span - old span, if positive)
//                      plus one gap: it may grow either way, not move away (>= 0.8)
// plus guards on the anchored view: crossings <= 1.1 x baseline, max slope
// <= 2.5, solo frame point <= 180px from the nearest other line.
// Exits 1 when an anchored step breaks a threshold.
//
//   node scripts/check_layout_metrics.mjs           # baseline vs anchored
//   node scripts/check_layout_metrics.mjs --only=country --only='prefecture>city'   # some chains
//   node scripts/check_layout_metrics.mjs --hash [page.html ...]  # layout hashes (default: static pages)
//   node scripts/check_layout_metrics.mjs --gaps [page.html ...]  # no two lines outside one session run
//                      side by side (< 30px apart) for 150px+, where they'd read as a session
// CHROME=/path/to/chrome overrides the browser (default: Playwright's Chromium);
// ANCHOR_JSON='{"muOutside":20}' overrides the page's ANCHOR settings.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
// yShift p90 0.28: lines below a drilled place must move down by its growth
// while lines above stay; Kendall 0.23 for drill/roll-up (merged/split
// sessions reorder their own members), 0.25 for a level switch.
const LIMITS = { kendallDrill: 0.23, kendallLevel: 0.25, yShiftP90: 0.28, outside: 0.05, containment: 0.8, crossings: 1.1, slope: 2.5, outlier: 180, gap: 76 };
// Per-step calibrations (accepted baseline, 2026-10): a step's `limits`
// override LIMITS for that step only.
const CHAINS = [
  { start: 'prefecture', steps: [{ type: 'expand', name: '東京都' }, { type: 'collapse', name: '関東地方' }] },
  // 日本 is one session in the country view: splitting it into 地方 regroups
  // its people by region, which no anchor can avoid
  { start: 'country', steps: [{ type: 'expand', name: '日本', limits: { containment: 0.70 } }] },
  { start: 'region', steps: [{ level: 'prefecture' }] },
  // City is 35% taller with other places: the lower lines must move further
  { start: 'prefecture', steps: [{ level: 'city', limits: { yShiftP90: 0.32 } }] }
];
const STATIC = ['continent', 'country', 'region', 'prefecture', 'city'];

function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const base = path.join(process.env.HOME, '.cache/ms-playwright');
  const dir = fs.existsSync(base) && fs.readdirSync(base).filter(d => d.startsWith('chromium-')).sort().pop();
  const exe = dir && path.join(base, dir, 'chrome-linux64/chrome');
  if (!exe || !fs.existsSync(exe)) throw new Error('Chrome not found; set CHROME=/path/to/chrome');
  return exe;
}

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.png': 'image/png' };
function serve() {
  const server = http.createServer((req, res) => {
    const file = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!file.startsWith(ROOT) || !fs.existsSync(file) || !fs.statSync(file).isFile()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise(r => server.listen(0, '127.0.0.1', () => r(server)));
}

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function browser() {
  const port = 9400 + Math.floor(Math.random() * 500);
  const chrome = spawn(findChrome(), ['--headless', '--no-sandbox', '--disable-gpu', `--remote-debugging-port=${port}`, '--window-size=2400,1400', 'about:blank'], { stdio: 'ignore' });
  let targets;
  for (let i = 0; i < 100 && !targets; i++) { await sleep(200); try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch {} }
  if (!targets) throw new Error('Chrome did not start');
  const ws = new WebSocket(targets.find(t => t.type === 'page').webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);
  let id = 0; const pending = {}; const errors = [];
  ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.id && pending[m.id]) { pending[m.id](m); delete pending[m.id]; }
    if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  };
  const send = (method, params = {}) => new Promise(r => { const i = ++id; pending[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
  await send('Runtime.enable');
  const evaluate = async expression => {
    const m = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (m.result?.exceptionDetails) throw new Error(m.result.exceptionDetails.exception?.description || m.result.exceptionDetails.text);
    return m.result?.result?.value;
  };
  const until = async (expression, ms = 600000) => {
    const t0 = Date.now();
    while (!(await evaluate(expression))) {
      if (errors.length) throw new Error(errors[0]);
      if (Date.now() - t0 > ms) throw new Error('timeout waiting for ' + expression);
      await sleep(150);
    }
  };
  return { send, evaluate, until, close: () => { ws.close(); chrome.kill(); } };
}

// In the page: what is drawn now, keyed by line and absolute frame.
const SNAP = `(() => {
  const e = current.entry, ts = e.annotated.d3.timeStart, lines = {}, L = [];
  document.querySelectorAll('#canvases path.line').forEach(el => {
    const d = el.__data__;
    if (!d || !d.d3 || !d.d3.points) return;
    const ys = {};
    d.d3.points.forEach(p => { if (p.frame != null) ys[ts + p.frame] = p.y; });
    lines[lineKey(d, e.branchKeys)] = ys;
    if (d.d3.points._samples) L.push(d.d3.points);
  });
  let slope = 0, outlier = 0;
  L.forEach(pts => { const y = pts._samples.y; for (let j = 1; j < y.length; j++) slope = Math.max(slope, Math.abs(y[j] - y[j - 1]) / 2); });
  const byFrame = {};
  L.forEach(pts => pts.forEach(p => { if (p.frame != null) (byFrame[p.frame] = byFrame[p.frame] || []).push(p); }));
  Object.values(byFrame).forEach(list => list.forEach(a => {
    if (a.sid >= 0) return;
    let dmin = Infinity;
    list.forEach(b => { if (b !== a) dmin = Math.min(dmin, Math.abs(b.y - a.y)); });
    if (dmin < Infinity) outlier = Math.max(outlier, dmin);
  }));
  const inside = {};
  (e.inside || []).forEach((ins, t) => { inside[ts + t] = Object.keys(ins); });
  return JSON.stringify({ lines, inside, height: +document.querySelector('#canvases svg').getAttribute('height'),
    crossings: e.annotated.d3.metrics.crossingsTotal, ms: Math.round(e.ms), slope, outlier, anchored: e.anchored });
})()`;

function kendall(keys, ya, yb) {
  let disc = 0, pairs = 0;
  for (let i = 0; i < keys.length; i++) for (let j = i + 1; j < keys.length; j++) {
    const a = ya[keys[i]] - ya[keys[j]], b = yb[keys[i]] - yb[keys[j]];
    if (!a || !b) continue;
    pairs++;
    if (a * b < 0) disc++;
  }
  return pairs ? disc / pairs : null;
}
const mean = xs => xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null;
const quantile = (xs, q) => { if (!xs.length) return null; const s = xs.slice().sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(q * s.length))]; };

// Metrics between two snapshots (prev drawn, next drawn).
function compare(prev, next, isLevel) {
  const frames = new Set();
  Object.values(next.lines).forEach(ys => Object.keys(ys).forEach(f => frames.add(f)));
  const real = Object.keys(next.lines).filter(k => k[0] === 'p' && prev.lines[k]);
  const ks = [], kout = [], shifts = [], signed = [], contained = [];
  const height = Math.max(prev.height, next.height);
  frames.forEach(f => {
    const ya = {}, yb = {};
    real.forEach(k => { if (prev.lines[k][f] != null && next.lines[k][f] != null) { ya[k] = prev.lines[k][f]; yb[k] = next.lines[k][f]; } });
    const keys = Object.keys(ya);
    const inF = new Set(isLevel ? [] : next.inside[f] || []);
    keys.forEach(k => { shifts.push(Math.abs(yb[k] - ya[k]) / height); if (!inF.has(k)) signed.push(yb[k] - ya[k]); });
    const k1 = kendall(keys, ya, yb);
    if (k1 !== null) ks.push(k1);
    if (isLevel) return;
    const inside = new Set(next.inside[f] || []);
    const out = keys.filter(k => !inside.has(k)), ins = keys.filter(k => inside.has(k));
    const k2 = kendall(out, ya, yb);
    if (k2 !== null) kout.push(k2);
    if (ins.length) {
      const span = ys => Math.max(...ys) - Math.min(...ys);
      const grow = Math.max(0, span(ins.map(k => yb[k])) - span(ins.map(k => ya[k]))) + LIMITS.gap;
      const lo = Math.min(...ins.map(k => ya[k])) - grow, hi = Math.max(...ins.map(k => ya[k])) + grow;
      ins.forEach(k => contained.push(yb[k] >= lo && yb[k] <= hi ? 1 : 0));
    }
  });
  return {
    orderKendall: mean(ks), yShiftP50: quantile(shifts, 0.5), yShiftP90: quantile(shifts, 0.9),
    outsideStability: isLevel ? null : mean(kout), anchorContainment: isLevel ? null : mean(contained),
    crossings: next.crossings, slope: next.slope, outlier: next.outlier, ms: next.ms,
    drift: quantile(signed, 0.5), heights: prev.height + '→' + next.height
  };
}

async function runChains(page, on) {
  const out = [];
  const only = process.argv.filter(a => a.startsWith('--only=')).map(a => a.slice(7));
  for (const chain of CHAINS.filter((c, i) => !only.length || only.includes(c.start + (c.steps[0].level ? '>' + c.steps[0].level : '')))) {
    let prev = JSON.parse(await page.evaluate(`(async () => { Object.assign(ANCHOR, ${process.env.ANCHOR_JSON || '{}'}, { on: ${on} }); cache.clear(); current = null;
      state = { level: ${JSON.stringify(chain.start)}, ops: [] }; await render(); return ${SNAP}; })()`));
    let label = chain.start;
    for (const step of chain.steps) {
      // place ids change when the data is edited: look them up by name
      const act = step.level ? `state = { level: ${JSON.stringify(step.level)}, ops: [] };`
        : `state.ops.push({ type: ${JSON.stringify(step.type)}, name: ${JSON.stringify(step.name)}, id: ctx.firstIdOfName[${JSON.stringify(step.name)}] });`;
      const next = JSON.parse(await page.evaluate(`(async () => { ${act} await render(); return ${SNAP}; })()`));
      const name = label + (step.level ? ' → ' + step.level : (step.type === 'expand' ? ' ▸' : ' ▴') + step.name);
      out.push({ name, isLevel: !!step.level, limits: { ...LIMITS, ...step.limits }, ...compare(prev, next, !!step.level) });
      console.error(`  ${on ? 'anchor' : 'base'} ${name}: ${next.ms} ms`);
      prev = next; label = name;
    }
  }
  return out;
}

function violations(row, base) {
  const v = [], LIMITS = row.limits;
  const kmax = row.isLevel ? LIMITS.kendallLevel : LIMITS.kendallDrill;
  if (row.orderKendall > kmax) v.push(`orderKendall ${row.orderKendall.toFixed(3)} > ${kmax}`);
  if (row.yShiftP90 > LIMITS.yShiftP90) v.push(`yShift p90 ${row.yShiftP90.toFixed(3)} > ${LIMITS.yShiftP90}`);
  if (row.outsideStability !== null && row.outsideStability > LIMITS.outside) v.push(`outsideStability ${row.outsideStability.toFixed(3)} > ${LIMITS.outside}`);
  if (row.anchorContainment !== null && row.anchorContainment < LIMITS.containment) v.push(`anchorContainment ${row.anchorContainment.toFixed(2)} < ${LIMITS.containment}`);
  if (base && row.crossings > base.crossings * LIMITS.crossings) v.push(`crossings ${row.crossings} > ${LIMITS.crossings} x ${base.crossings}`);
  if (row.slope > LIMITS.slope + 0.01) v.push(`slope ${row.slope.toFixed(2)} > ${LIMITS.slope}`);
  if (row.outlier > LIMITS.outlier + 0.5) v.push(`outlier ${Math.round(row.outlier)}px > ${LIMITS.outlier}`);
  return v;
}

const fmt = x => x === null || x === undefined ? '   –  ' : x.toFixed(3);
const server = await serve();
const base = `http://127.0.0.1:${server.address().port}/`;
const page = await browser();
let failed = false;
try {
  if (process.argv.includes('--gaps')) {
    const pages = process.argv.slice(2).filter(a => !a.startsWith('--'));
    for (const lv of pages.length ? pages : STATIC.map(l => `storyline_${l}.html`)) {
      await page.send('Page.navigate', { url: base + lv });
      await sleep(300);
      await page.until('!!document.querySelector(".nameRail")');
      // Longest run (drawn samples, 2px apart) of each adjacent pair of lines
      // not in one session closer than 30px; branches of one person excluded.
      const runs = JSON.parse(await page.evaluate(`JSON.stringify((() => {
        const seen = new Set(), L = [];
        d3.selectAll(".line").data().forEach(c => { const s = c.d3 && c.d3.points && c.d3.points._samples; if (s && !seen.has(s)) { seen.add(s); L.push({ name: c.name, s }); } });
        const at = (l, c) => c < l.s.i0 || c >= l.s.i0 + l.s.y.length ? undefined : l.s.y[c - l.s.i0];
        const lo = Math.min(...L.map(l => l.s.i0)), hi = Math.max(...L.map(l => l.s.i0 + l.s.y.length - 1)), run = {}, best = {};
        for (let c = lo; c <= hi; c++) {
          const act = L.filter(l => at(l, c) !== undefined).sort((a, b) => at(a, c) - at(b, c)), hit = new Set();
          for (let k = 0; k + 1 < act.length; k++) {
            const A = act[k], B = act[k + 1], ga = A.s.grp[c - A.s.i0];
            if (A.name.split('（')[0] === B.name.split('（')[0] || (ga >= 0 && ga === B.s.grp[c - B.s.i0]) || at(B, c) - at(A, c) >= 30) continue;
            const key = A.name + '/' + B.name; hit.add(key);
            run[key] = (run[key] || 0) + 1; best[key] = Math.max(best[key] || 0, run[key] * 2);
          }
          Object.keys(run).forEach(k => { if (!hit.has(k)) delete run[k]; });
        }
        return Object.entries(best).filter(([, px]) => px >= 150);
      })())`));
      if (runs.length) failed = true;
      console.log(lv, runs.length ? 'FAIL: ' + runs.map(([k, px]) => `${k} ${px}px`).join(', ') : 'ok');
    }
  } else if (process.argv.includes('--hash')) {
    const pages = process.argv.slice(2).filter(a => !a.startsWith('--'));
    for (const lv of pages.length ? pages : STATIC.map(l => `storyline_${l}.html`)) {
      await page.send('Page.navigate', { url: base + lv });
      await sleep(300);
      await page.until('!!document.querySelector(".nameRail")');
      console.log(lv, await page.evaluate('Array.from(document.querySelectorAll("svg path")).map(p => p.getAttribute("d") || "").join("|").split("").reduce((a, c) => (a * 31 + c.charCodeAt(0)) | 0, 0)'));
    }
  } else {
    await page.send('Page.navigate', { url: base + 'storyline_drilldown.html' });
    await page.until('typeof current !== "undefined" && !!current');
    const baseline = await runChains(page, false), anchored = await runChains(page, true);
    console.log('step'.padEnd(34), 'mode    kendall  yS p50  yS p90  outside contain  cross slope outl   ms  drift height');
    anchored.forEach((row, i) => {
      [['base', baseline[i]], ['anchor', row]].forEach(([mode, r]) => {
        console.log((mode === 'base' ? r.name : '').padEnd(34), mode.padEnd(7), fmt(r.orderKendall), ' ', fmt(r.yShiftP50), ' ', fmt(r.yShiftP90), ' ',
          fmt(r.outsideStability), ' ', fmt(r.anchorContainment), String(r.crossings).padStart(6), r.slope.toFixed(2).padStart(5), String(Math.round(r.outlier)).padStart(5), String(r.ms).padStart(5), String(Math.round(r.drift)).padStart(6), r.heights);
      });
      const v = violations(row, baseline[i]);
      if (v.length) { failed = true; console.log('  FAIL:', v.join('; ')); }
    });
    console.log(failed ? 'check_layout_metrics: FAIL' : 'check_layout_metrics: ok');
  }
} finally {
  page.close();
  server.close();
}
process.exit(failed ? 1 : 0);
