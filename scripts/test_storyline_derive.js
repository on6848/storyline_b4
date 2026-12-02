// The browser view builder (lib/storyline_derive.js) must reproduce the Python
// builder's JSON for every uniform level, and drill-down / roll-up must map places as described.
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const D = require("../lib/storyline_derive.js");

const root = path.join(__dirname, "..");
const read = f => JSON.parse(fs.readFileSync(path.join(root, "dataset", f), "utf8"));
const base = read("bungo_relationships.json"), views = read("bungo_views.json");
const ctx = D.prepare(base, views);
const files = { continent: "bungo_continent.json", country: "bungo_country.json", region: "bungo_region.json", prefecture: "bungo_prefecture.json",
  city: "bungo_city.json", district: "bungo_district.json", facility: "bungo_facility.json", subfacility: "bungo_subfacility.json" };

for (const { key } of views.levels) {
  const want = read(files[key]), got = D.derive(ctx, { level: key });
  delete got.branchKeys;
  for (const field of ["timeValues", "locations", "sessions", "characters", "locationTree", "title", "granularity"]) {
    assert.deepStrictEqual(got[field], want[field], `${key}.${field}`);
  }
}

// Drill-down: expanding 日本 in the country view shows its 地方; collapsing 日本 in the region view rolls them back up.
const id = name => ctx.order.find(i => ctx.names[i] === name);
const japan = id("日本"), kanto = id("関東地方"), tokyo = id("東京都");
const country = D.derive(ctx, { level: "country" }), drilled = D.derive(ctx, { level: "country", expand: [japan] });
const names = ds => new Set(ds.locations.map(l => l.name));
assert(names(country).has("日本") && !names(country).has("関東地方"));
// (日本 itself stays for stays known only down to the country, e.g. the 北海道から東京都 route.)
assert(names(drilled).has("関東地方") && names(drilled).has("ドイツ"));
assert(drilled.sessions.filter(s => drilled.locations[s.location].name === "日本").every(s => D.viewPath(ctx, s.sourceLocation).length <= 2 || ctx.meta[s.sourceLocation].parent === japan));
const region = D.derive(ctx, { level: "region" }), rolled = D.derive(ctx, { level: "region", collapse: [japan] });
const jpRegions = new Set(Object.keys(views.regions));
assert.deepStrictEqual([...names(rolled)].sort(), [...new Set([...names(region)].filter(n => !jpRegions.has(n)).concat("日本"))].sort());
// Two steps (日本 -> 関東地方 -> 東京都's wards) only touch that branch of the tree.
const deep = D.derive(ctx, { level: "country", expand: [japan, kanto, tokyo] });
assert(names(deep).has("文京区") && names(deep).has("近畿地方") && !names(deep).has("関東地方")); // 東京都 stays for stays known only that far
assert.strictEqual(D.parentOf(ctx, tokyo), kanto);
assert(D.canExpand(ctx, tokyo));
// Every branch line has a stable key and a session.
assert(Object.keys(deep.branchKeys).every(b => deep.sessions.some(s => s.members.includes(+b))));
console.log("storyline derive: ok");
