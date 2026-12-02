// Checks dataset/bungo_context.json against the people in bungo_relationships.json:
// known ids, spans within each person's life, at most one movement per person
// at a time (Layer 4 colours one hue per moment), and eras in order.
const fs = require("fs");
const path = require("path");
const assert = require("assert");

const root = path.join(__dirname, "..");
const ctx = JSON.parse(fs.readFileSync(path.join(root, "dataset/bungo_context.json"), "utf8"));
const people = {};
JSON.parse(fs.readFileSync(path.join(root, "dataset/bungo_relationships.json"), "utf8")).characters
  .forEach(c => { people[c.id] = c; });

function within(id, from, to, what) {
  const p = people[id];
  assert(p, `${what}: unknown person ${id}`);
  assert(from <= to, `${what}: from > to`);
  // an integer year only says "some time that year"
  const end = Number.isInteger(p.deathYear) ? p.deathYear + 1 : p.deathYear;
  assert(from >= Math.floor(p.birthYear) && to <= end, `${what}: ${p.name} ${from}-${to} outside ${p.birthYear}-${p.deathYear}`);
}

ctx.eras.forEach((e, i) => {
  assert(e.from < e.to, `era ${e.name}`);
  if (i) assert.strictEqual(e.from, ctx.eras[i - 1].to, `era ${e.name} does not follow ${ctx.eras[i - 1].name}`);
});
const spans = {};
ctx.movements.forEach(m => m.members.forEach(s => {
  within(s.id, s.from, s.to, m.name);
  (spans[s.id] = spans[s.id] || []).push({ ...s, name: m.name });
}));
Object.values(spans).forEach(list => {
  list.sort((a, b) => a.from - b.from);
  for (let i = 1; i < list.length; i++) {
    assert(list[i].from >= list[i - 1].to, `${people[list[i].id].name}: ${list[i - 1].name} overlaps ${list[i].name}`);
  }
});
ctx.jointEvents.forEach(e => e.participants.forEach(s => within(s.id, s.from, s.to, e.name)));
ctx.interactions.forEach(x => {
  within(x.a, x.from, x.to, x.name);
  within(x.b, x.from, x.to, x.name);
  assert(["dispute", "collaboration", "mentorship", "friendship"].includes(x.kind), `${x.name}: kind ${x.kind}`);
});
console.log("storyline context: ok");
