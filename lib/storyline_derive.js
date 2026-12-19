// Browser-side view builder for storyline_drilldown.html: a port of
// scripts/build_bungo_granularity.py (merge_sessions and friends) where the
// granularity is a *view* instead of one fixed level:
//
//   view = { level: "prefecture", expand: [placeId...], collapse: [placeId...] }
//
// Every place is first mapped to its ancestor at the base level (exactly as the
// Python level_location does), then rolled up to its highest collapsed ancestor
// or drilled down one step per expanded node along its path. The path is the
// tree path with the 地方 place (関東地方 ...) slotted in between 日本 and a
// Japanese prefecture, so 日本 drills to its 地方 and a 地方 to its prefectures.
// With no expand/collapse the output equals the builder's JSON for that level
// (scripts/test_storyline_derive.js checks all eight).
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.StorylineDerive = factory();
})(this, function () {
  function cmp(a, b) { return a < b ? -1 : a > b ? 1 : 0; }
  function cmpTuple(a, b) {
    for (var i = 0; i < Math.min(a.length, b.length); i++) {
      var c = Array.isArray(a[i]) ? cmpTuple(a[i], b[i]) : cmp(a[i], b[i]);
      if (c) return c;
    }
    return a.length - b.length;
  }
  function clone(x) { return JSON.parse(JSON.stringify(x)); }
  var NAME_SUFFIX = /^(.+)（(.+)）$/;

  // ---- tree ----
  function walkTree(node, parent, depth, meta) {
    if (typeof node.id === "number") {
      meta[node.id] = { parent: parent, depth: depth, children: (node.children || []).map(function (c) { return c.id; }) };
    }
    (node.children || []).forEach(function (child) {
      walkTree(child, typeof node.id === "number" ? node.id : parent, depth + 1, meta);
    });
    return meta;
  }
  function pathToRoot(ctx, id) {
    var path = [], seen = {}, cur = id;
    while (typeof cur === "number" && !seen[cur]) {
      seen[cur] = true;
      path.push(cur);
      cur = ctx.meta[cur] ? ctx.meta[cur].parent : null;
    }
    return path.reverse();
  }

  function prepare(base, views) {
    var ctx = { base: base, views: views, names: {}, order: [], byId: {}, firstIdOfName: {} };
    base.locations.forEach(function (loc) {
      ctx.names[loc.id] = loc.name;
      ctx.order.push(loc.id);
      ctx.byId[loc.id] = loc;
    });
    ctx.meta = walkTree(base.locationTree, null, 0, {});
    // add_region_places: the 地方 places, not in the tree, get the next free ids.
    Object.keys(views.regions).forEach(function (region) {
      if (ctx.order.some(function (id) { return ctx.names[id] === region; })) return;
      var id = Math.max.apply(null, ctx.order) + 1;
      ctx.names[id] = region;
      ctx.order.push(id);
      ctx.byId[id] = { id: id, name: region };
    });
    ctx.order.forEach(function (id) {
      if (ctx.firstIdOfName[ctx.names[id]] === undefined) ctx.firstIdOfName[ctx.names[id]] = id;
    });
    return ctx;
  }

  function levelLocation(ctx, id, level) {
    var path = pathToRoot(ctx, id);
    if (level === "region") {
      var pref = path.length > 2 ? ctx.names[path[2]] : null;
      if (ctx.views.prefRegion[pref] !== undefined) return ctx.firstIdOfName[ctx.views.prefRegion[pref]];
      level = "prefecture";
    }
    var depth = ctx.views.levelDepth[level];
    return path.length > depth ? path[depth] : path[path.length - 1];
  }

  // The tree path with the 地方 place between 日本 and a Japanese prefecture.
  function viewPath(ctx, id) {
    var path = pathToRoot(ctx, id), pref = path.length > 2 ? ctx.names[path[2]] : null;
    var region = ctx.views.prefRegion[pref];
    if (region === undefined) return path;
    return path.slice(0, 2).concat([ctx.firstIdOfName[region]], path.slice(2));
  }

  function normalizeView(view) {
    return {
      level: view.level,
      expand: new Set((view.expand || []).map(Number)),
      collapse: new Set((view.collapse || []).map(Number))
    };
  }

  function viewLocation(ctx, id, view) {
    var at = levelLocation(ctx, id, view.level);
    if (!view.expand.size && !view.collapse.size) return at;
    var vpath = viewPath(ctx, id), idx = vpath.indexOf(at);
    if (idx < 0) return at;
    for (var i = 0; i <= idx; i++) if (view.collapse.has(vpath[i])) return vpath[i];
    while (view.expand.has(vpath[idx]) && idx + 1 < vpath.length) idx++;
    return vpath[idx];
  }

  // Parent of a shown place in the view path (what a roll-up of it shows), or null.
  function parentOf(ctx, id) {
    var hit = null;
    ctx.base.sessions.some(function (s) {
      var vpath = viewPath(ctx, s.location), idx = vpath.indexOf(id);
      if (idx > 0) hit = vpath[idx - 1];
      return idx >= 0;
    });
    return hit;
  }
  // Whether drilling into a shown place would show anything finer.
  function canExpand(ctx, id) {
    return ctx.base.sessions.some(function (s) {
      var vpath = viewPath(ctx, s.location), idx = vpath.indexOf(id);
      return idx >= 0 && idx + 1 < vpath.length;
    });
  }

  function displayName(ctx, id) {
    var name = ctx.names[id], m = NAME_SUFFIX.exec(name);
    if (m && (m[2] === "町字不明" || pathToRoot(ctx, id).some(function (i) { return ctx.names[i] === m[2]; }))) return m[1];
    return name;
  }

  // ---- merge_sessions ----
  function sessionStartYear(s, labels) { return s.startYear !== undefined ? s.startYear : labels[s.start]; }
  function sessionEndYear(s, labels) {
    return s.endYear !== undefined ? s.endYear : (s.end < labels.length ? labels[s.end] : labels[labels.length - 1]);
  }

  function explicitLocations(ctx, view, labels, timeValues) {
    var base = ctx.base, byMember = {}, memberOrder = [];
    function slot(member) {
      if (!byMember[member]) { byMember[member] = {}; memberOrder.push(member); }
      return byMember[member];
    }
    base.characters.forEach(function (c) { slot(c.id); });
    var where = {};
    base.sessions.forEach(function (s) { where[s.id] = viewLocation(ctx, s.location, view); });
    timeValues.forEach(function (year, t) {
      base.sessions.forEach(function (s) {
        var ss = sessionStartYear(s, labels), se = sessionEndYear(s, labels);
        if (!(ss <= year && year < se)) return;
        var loc = where[s.id];
        var priority = [s.category === "residence" ? 0 : 1, se - ss, -s.id];
        s.members.forEach(function (m) {
          var byT = slot(m);
          (byT[t] = byT[t] || []).push({ loc: loc, group: loc, priority: priority, residence: s.category === undefined || s.category === null || s.category === "residence" });
        });
      });
    });
    memberOrder.forEach(function (m) {
      Object.keys(byMember[m]).forEach(function (t) { byMember[m][t].sort(function (a, b) { return cmpTuple(a.priority, b.priority); }); });
    });
    return { byMember: byMember, memberOrder: memberOrder };
  }

  function inferLocation(t, byTime, times) {
    if (byTime[t]) return byTime[t][0];
    var prev = null, next = null;
    times.forEach(function (k) {
      if (k < t && (prev === null || k > prev)) prev = k;
      if (k > t && (next === null || k < next)) next = k;
    });
    if (prev !== null) return byTime[prev][0];
    if (next !== null) return byTime[next][0];
    return null;
  }

  function branchCharacters(ctx, explicit, timeValues) {
    var byId = {};
    ctx.base.characters.forEach(function (c) { byId[c.id] = c; });
    var nextId = Math.max.apply(null, ctx.base.characters.map(function (c) { return c.id; })) + 1;
    var branches = [];
    explicit.memberOrder.forEach(function (member) {
      var byT = explicit.byMember[member], c = byId[member];
      var open = new Map(); // loc -> start
      timeValues.forEach(function (year, t) {
        var entries = byT[t] || [], active = new Set();
        if (c && c.birthYear <= year && year < c.deathYear && entries.length) {
          entries.slice(1).forEach(function (e) { if (e.loc !== entries[0].loc) active.add(e.loc); });
        }
        Array.from(open.keys()).forEach(function (loc) {
          if (!active.has(loc)) { branches.push([member, loc, open.get(loc), t]); open.delete(loc); }
        });
        active.forEach(function (loc) { if (!open.has(loc)) open.set(loc, t); });
      });
      open.forEach(function (start, loc) { branches.push([member, loc, start, timeValues.length - 1]); });
    });
    branches.sort(function (a, b) {
      return cmp(a[0], b[0]) || cmp(a[2], b[2]) || cmp(ctx.names[a[1]] || "", ctx.names[b[1]] || "");
    });
    var out = [];
    branches.forEach(function (b) {
      var member = b[0], loc = b[1], start = b[2], end = b[3];
      if (start >= end) return;
      out.push({
        id: nextId++, name: byId[member].name + "（" + (ctx.names[loc] !== undefined ? displayName(ctx, loc) : "") + "）", branchOf: member,
        birthYear: timeValues[start], deathYear: timeValues[end],
        branchLocation: loc, branchGroup: loc, startIndex: start, endIndex: end
      });
    });
    return out;
  }

  // Twin of build_bungo_granularity.non_residence_spans: {line id: [[start year, end year], ...]} where a line
  // stands for a school / work / travel stay (drawn dashed); uncategorized sessions count as homes.
  function nonResidenceSpans(ctx, explicit, branches, timeValues) {
    function spans(ts, dashed) {
      var out = [], run = null;
      ts.forEach(function (t) {
        if (dashed(t) && run === null) run = t;
        else if (!dashed(t) && run !== null) { out.push([timeValues[run], timeValues[t]]); run = null; }
      });
      if (run !== null) out.push([timeValues[run], timeValues[Math.min(ts[ts.length - 1] + 1, timeValues.length - 1)]]);
      return out;
    }
    var result = {};
    ctx.base.characters.forEach(function (c) {
      var byT = explicit.byMember[c.id] || {}, times = Object.keys(byT).map(Number), ts = [];
      timeValues.forEach(function (year, t) { if (c.birthYear <= year && year < c.deathYear) ts.push(t); });
      var runs = ts.length ? spans(ts, function (t) { var e = inferLocation(t, byT, times); return !!e && e.residence === false; }) : [];
      if (runs.length) result[c.id] = runs;
    });
    branches.forEach(function (b) {
      var byT = explicit.byMember[b.branchOf] || {}, ts = [];
      for (var t = b.startIndex; t < b.endIndex; t++) ts.push(t);
      var runs = spans(ts, function (t) { return !(byT[t] || []).some(function (e) { return e.loc === b.branchLocation && e.residence; }); });
      if (runs.length) result[b.id] = runs;
    });
    return result;
  }

  function mergeSessions(ctx, view) {
    var base = ctx.base;
    var labels = base.timeLabels.map(function (l) { return Math.trunc(Number(l)); });
    var tv = new Set(labels);
    base.characters.forEach(function (c) { tv.add(c.birthYear); tv.add(c.deathYear); });
    base.sessions.forEach(function (s) { tv.add(sessionStartYear(s, labels)); tv.add(sessionEndYear(s, labels)); });
    (base.locationEvidence || []).forEach(function (e) { tv.add(e.year); });
    var timeValues = Array.from(tv).sort(function (a, b) { return a - b; });

    function alive(year) { return base.characters.some(function (c) { return c.birthYear <= year && year < c.deathYear; }); }
    var start = timeValues.findIndex(alive), end = 0;
    timeValues.forEach(function (y, i) { if (alive(y)) end = i + 1; });

    var explicit = explicitLocations(ctx, view, labels, timeValues);
    var branches = branchCharacters(ctx, explicit, timeValues);
    var timesOf = {};
    explicit.memberOrder.forEach(function (m) { timesOf[m] = Object.keys(explicit.byMember[m]).map(Number); });

    var sessions = [], open = new Map(); // key -> { loc, members, start }
    function close(loc, members, s0, s1) {
      if (!members.length || s0 >= s1) return;
      sessions.push({
        id: sessions.length, location: loc, members: members.slice(), start: s0, end: s1,
        startYear: timeValues[s0], endYear: s1 < timeValues.length ? timeValues[s1] : timeValues[timeValues.length - 1]
      });
    }
    for (var t = start; t < end; t++) {
      var year = timeValues[t], byLoc = new Map();
      base.characters.forEach(function (c) {
        if (!(c.birthYear <= year && year < c.deathYear)) return;
        var loc = inferLocation(t, explicit.byMember[c.id] || {}, timesOf[c.id] || []);
        if (loc === null) return;
        if (!byLoc.has(loc.loc)) byLoc.set(loc.loc, new Set());
        byLoc.get(loc.loc).add(c.id);
      });
      branches.forEach(function (b) {
        if (b.startIndex <= t && t < b.endIndex) {
          if (!byLoc.has(b.branchLocation)) byLoc.set(b.branchLocation, new Set());
          byLoc.get(b.branchLocation).add(b.id);
        }
      });
      var items = Array.from(byLoc.entries()).map(function (e) {
        return { loc: e[0], members: Array.from(e[1]).sort(function (a, b) { return a - b; }) };
      }).filter(function (it) { return it.members.length; });
      items.sort(function (a, b) { return cmpTuple([a.loc, a.loc, a.members], [b.loc, b.loc, b.members]); });
      var next = new Map();
      items.forEach(function (it) {
        var key = it.loc + "|" + it.members.join(",");
        next.set(key, open.has(key) ? open.get(key) : { loc: it.loc, members: it.members, start: t });
      });
      open.forEach(function (s, key) { if (!next.has(key)) close(s.loc, s.members, s.start, t); });
      open = next;
    }
    open.forEach(function (s) { close(s.loc, s.members, s.start, end); });
    return { sessions: sessions, timeValues: timeValues, branches: branches, nonResidence: nonResidenceSpans(ctx, explicit, branches, timeValues) };
  }

  // ---- location tree (StoryFlow 5.1 groups, see build_grouped_tree) ----
  function centerOut(items, weight) {
    var out = [];
    items.map(function (x, i) { return { x: x, i: i }; })
      .sort(function (a, b) { return weight(b.x) - weight(a.x) || a.i - b.i; })
      .forEach(function (o, i) { if (i % 2) out.unshift(o.x); else out.push(o.x); });
    return out;
  }
  function chainByMoves(items, sessions) {
    var members = {}, memberOrder = [];
    sessions.map(function (s, i) { return { s: s, i: i }; })
      .sort(function (a, b) { return a.s.start - b.s.start || a.i - b.i; })
      .forEach(function (o) {
        o.s.members.forEach(function (cid) {
          if (!members[cid]) { members[cid] = []; memberOrder.push(cid); }
          members[cid].push(o.s.location);
        });
      });
    var moves = {}, inItems = new Set(items);
    memberOrder.forEach(function (cid) {
      var p = members[cid];
      for (var k = 0; k + 1 < p.length; k++) {
        var a = p[k], b = p[k + 1];
        if (a !== b && inItems.has(a) && inItems.has(b)) {
          moves[a + "," + b] = (moves[a + "," + b] || 0) + 1;
          moves[b + "," + a] = (moves[b + "," + a] || 0) + 1;
        }
      }
    });
    function w(a, b) { return moves[a + "," + b] || 0; }
    function total(i, set) { return set.reduce(function (acc, j) { return acc + w(i, j); }, 0); }
    var rest = items.map(function (x, i) { return { x: x, i: i }; })
      .sort(function (a, b) { return total(b.x, items) - total(a.x, items) || a.i - b.i; })
      .map(function (o) { return o.x; });
    var out = rest.length ? [rest.shift()] : [];
    while (rest.length) {
      var best = 0;
      for (var k = 1; k < rest.length; k++) if (total(rest[k], out) > total(rest[best], out)) best = k;
      var nxt = rest.splice(best, 1)[0];
      if (w(nxt, out[0]) > w(nxt, out[out.length - 1])) out.unshift(nxt);
      else out.push(nxt);
    }
    return out;
  }
  function buildGroupedTree(ctx, locations, sessions, level) {
    var parentLevel = ctx.views.parentLevel[level];
    if (!parentLevel) {
      return { id: "root", name: "所在地", children: locations.map(function (l) { return { id: l.id, children: [] }; }) };
    }
    var load = {}, groups = new Map();
    sessions.forEach(function (s) { load[s.location] = (load[s.location] || 0) + 1; });
    locations.forEach(function (l) {
      var parent = levelLocation(ctx, l.sourceId, parentLevel);
      if (!groups.has(parent)) groups.set(parent, []);
      groups.get(parent).push(l.id);
    });
    function groupLoad(p) { return groups.get(p).reduce(function (acc, id) { return acc + (load[id] || 0); }, 0); }
    return {
      id: "root", name: "所在地",
      children: centerOut(Array.from(groups.keys()), groupLoad).map(function (p) {
        return {
          id: "group-" + p, name: ctx.names[p] !== undefined ? ctx.names[p] : "",
          children: chainByMoves(groups.get(p), sessions).map(function (id) { return { id: id, children: [] }; })
        };
      })
    };
  }

  // ---- the view dataset (same shape as dataset/bungo_<level>.json) ----
  function derive(ctx, rawView) {
    var view = normalizeView(rawView);
    var merged = mergeSessions(ctx, view);
    var used = Array.from(new Set(merged.sessions.map(function (s) { return s.location; })))
      .sort(function (a, b) { return cmp(ctx.byId[a].name, ctx.byId[b].name); });
    var remap = {};
    used.forEach(function (old, i) { remap[old] = i; });
    var locations = used.map(function (old) {
      var loc = clone(ctx.byId[old]);
      loc.sourceId = old;
      loc.id = remap[old];
      loc.name = displayName(ctx, old);
      return loc;
    });
    var sessions = merged.sessions.map(function (s, i) {
      var item = clone(s);
      item.id = i;
      item.sourceLocation = s.location;
      item.location = remap[s.location];
      return item;
    });
    var label = (ctx.views.levels.filter(function (l) { return l.key === view.level; })[0] || {}).label || view.level;
    var out = clone(ctx.base);
    out.title = "日本近現代文学史: " + label + "粒度";
    out.description = ctx.base.description + " セッション粒度: " + label + "。";
    out.granularity = label;
    out.locations = locations;
    out.sessions = sessions;
    out.characters = ctx.base.characters.concat(merged.branches.map(function (b) {
      return { id: b.id, name: b.name, branchOf: b.branchOf, birthYear: b.birthYear, deathYear: b.deathYear };
    })).map(function (c) { return merged.nonResidence[c.id] ? Object.assign(clone(c), { nonResidence: merged.nonResidence[c.id] }) : c; });
    out.timeValues = merged.timeValues;
    out.locationTree = buildGroupedTree(ctx, locations, sessions, view.level);
    // Stable identity of each branch line across views (its ids are renumbered per view).
    out.branchKeys = {};
    merged.branches.forEach(function (b) { out.branchKeys[b.id] = b.branchOf + ":" + b.branchLocation + ":" + b.startIndex; });
    return out;
  }

  return {
    prepare: prepare, derive: derive, viewLocation: function (ctx, id, view) { return viewLocation(ctx, id, normalizeView(view)); },
    levelLocation: levelLocation, viewPath: viewPath, parentOf: parentOf, canExpand: canExpand, displayName: displayName
  };
});
