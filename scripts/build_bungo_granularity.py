import json
import re
from copy import deepcopy
from pathlib import Path

from auto_sessions import PREF_REGION, REGIONS


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "dataset" / "bungo_relationships.json"

# One view per slot of the tree 大州 > 国 > 都道府県・州 > 市区町村 > 町字 > 施設 > 部局, plus 地方
# (derived from the prefecture): a view shows each place as its ancestor at that slot.
LEVELS = [
    ("continent", "大州", "bungo_continent.json", "storyline_continent.html"),
    ("country", "国", "bungo_country.json", "storyline_country.html"),
    ("region", "地方・州", "bungo_region.json", "storyline_region.html"),
    ("prefecture", "都道府県・主要都市", "bungo_prefecture.json", "storyline_prefecture.html"),
    ("city", "市区町村", "bungo_city.json", "storyline_city.html"),
    ("district", "町丁・地区", "bungo_district.json", "storyline_district.html"),
    ("facility", "施設・拠点", "bungo_facility.json", "storyline_facility.html"),
    ("subfacility", "詳細部局", "bungo_subfacility.json", "storyline_subfacility.html"),
]
# Slot of each view in the place path (auto_sessions.SLOTS); "region" has none (see level_location).
LEVEL_DEPTH = {"continent": 0, "country": 1, "prefecture": 2, "city": 3, "district": 4, "facility": 5, "subfacility": 6}
# A unique name's suffix that is only there to tell same-named places apart: 町田（鹿足郡津和野町） under
# 鹿足郡津和野町, or the 文京区（町字不明） placeholder. Views show the plain name.
NAME_SUFFIX = re.compile(r"^(.+)（(.+)）$")

def walk_tree(node, parent=None, depth=0, meta=None):
    if meta is None:
        meta = {}
    node_id = node.get("id")
    if isinstance(node_id, int):
        meta[node_id] = {"parent": parent, "depth": depth, "children": [c.get("id") for c in node.get("children", [])]}
    for child in node.get("children", []):
        walk_tree(child, node_id if isinstance(node_id, int) else parent, depth + 1, meta)
    return meta


def path_to_root(loc_id, meta):
    path = []
    cur = loc_id
    seen = set()
    while isinstance(cur, int) and cur not in seen:
        seen.add(cur)
        path.append(cur)
        cur = meta.get(cur, {}).get("parent")
    path.reverse()
    return path


def level_location(loc_id, level, names, meta):
    """The place's ancestor (or itself) at the view's depth; a place shallower than that stands for itself.
    地方 is not a tree slot: a Japanese prefecture maps to its 地方 place (add_region_places), abroad the state stands."""
    path = path_to_root(loc_id, meta)
    if level == "region":
        prefecture = names.get(path[2]) if len(path) > 2 else None
        if prefecture in PREF_REGION:
            return next(i for i, name in names.items() if name == PREF_REGION[prefecture])
        level = "prefecture"
    depth = LEVEL_DEPTH[level]
    return path[depth] if len(path) > depth else path[-1]


def interval_index_for_year(labels, year):
    if year <= labels[0]:
        return 0
    for idx in range(len(labels) - 1):
        if labels[idx] <= year < labels[idx + 1]:
            return idx
    return len(labels) - 2


def session_start_year(session, labels):
    return session.get("startYear", labels[session["start"]])


def session_end_year(session, labels):
    return session.get("endYear", labels[session["end"]] if session["end"] < len(labels) else labels[-1])


def build_simple_tree(location_ids):
    return {
        "id": "root",
        "name": "所在地",
        "children": [{"id": loc_id, "children": []} for loc_id in location_ids],
    }


# StoryFlow 5.1: locations are grouped under their parent (wards under
# 東京都), so the ordering keeps each group in one contiguous corridor and an
# unrelated place can never sit between siblings. Groups and their members are
# laid out heaviest-in-the-middle (by session count), so rare/outlying places
# end up at the top/bottom edges; inside a group, places people move between
# most often are neighbours, so ward-to-ward moves stay short. The front end
# freezes this order in every frame (enforceLocationGroups).
# Facility is left flat: grouping its many small places by city cost crossings.
PARENT_LEVEL = {"city": "prefecture"}


def center_out(items, weight):
    out = []
    for i, item in enumerate(sorted(items, key=lambda x: -weight(x))):
        if i % 2:
            out.insert(0, item)
        else:
            out.append(item)
    return out


def chain_by_moves(items, sessions):
    """Greedy linear arrangement: add the place with most moves to the placed
    ones, at the end (top/bottom) it has more moves with."""
    members = {}
    for session in sorted(sessions, key=lambda x: x["start"]):
        for cid in session["members"]:
            members.setdefault(cid, []).append(session["location"])
    moves = {}
    for path in members.values():
        for a, b in zip(path, path[1:]):
            if a != b and a in items and b in items:
                moves[(a, b)] = moves.get((a, b), 0) + 1
                moves[(b, a)] = moves.get((b, a), 0) + 1
    w = lambda a, b: moves.get((a, b), 0)
    rest = sorted(items, key=lambda i: -sum(w(i, j) for j in items))
    out = [rest.pop(0)] if rest else []
    while rest:
        nxt = max(rest, key=lambda i: sum(w(i, j) for j in out))
        rest.remove(nxt)
        if w(nxt, out[0]) > w(nxt, out[-1]):
            out.insert(0, nxt)
        else:
            out.append(nxt)
    return out


def build_grouped_tree(locations, sessions, level, names, meta):
    parent_level = PARENT_LEVEL.get(level)
    if not parent_level:
        return build_simple_tree([loc["id"] for loc in locations])
    load = {}
    for session in sessions:
        load[session["location"]] = load.get(session["location"], 0) + 1
    groups = {}
    for loc in locations:
        groups.setdefault(level_location(loc["sourceId"], parent_level, names, meta), []).append(loc["id"])
    group_load = lambda parent: sum(load.get(loc_id, 0) for loc_id in groups[parent])
    return {
        "id": "root",
        "name": "所在地",
        "children": [
            {
                "id": f"group-{parent}",
                "name": names.get(parent, ""),
                "children": [{"id": loc_id, "children": []} for loc_id in chain_by_moves(groups[parent], sessions)],
            }
            for parent in center_out(list(groups), group_load)
        ],
    }


def reindex_locations(base, sessions):
    used = sorted(
        {s["location"] for s in sessions},
        key=lambda loc_id: base["locations_by_id"][loc_id]["name"],
    )
    remap = {old_id: new_id for new_id, old_id in enumerate(used)}
    locations = []
    for old_id in used:
      loc = deepcopy(base["locations_by_id"][old_id])
      loc["sourceId"] = old_id
      loc["id"] = remap[old_id]
      locations.append(loc)

    reindexed_sessions = []
    for idx, session in enumerate(sessions):
        item = deepcopy(session)
        item["id"] = idx
        item["sourceLocation"] = item["location"]
        item["location"] = remap[item["location"]]
        reindexed_sessions.append(item)

    return locations, reindexed_sessions


def explicit_location_by_member_and_time(base, level, names, meta, labels, time_values):
    by_member = {character["id"]: {} for character in base["characters"]}
    for t_idx, year in enumerate(time_values):
        for session in base["sessions"]:
            session_start = session_start_year(session, labels)
            session_end = session_end_year(session, labels)
            if not (session_start <= year < session_end):
                continue
            loc = level_location(session["location"], level, names, meta)
            group = loc
            duration = session_end - session_start
            # The main (solid) line follows the residence; with no category, the shortest stay wins as before.
            priority = (0 if session.get("category") == "residence" else 1, duration, -session["id"])
            for member in session["members"]:
                by_member.setdefault(member, {}).setdefault(t_idx, []).append(
                    {"loc": loc, "group": group, "priority": priority, "residence": session.get("category") in (None, "residence")})
    for member in by_member.values():
        for entries in member.values():
            entries.sort(key=lambda entry: entry["priority"])
    return by_member


def infer_member_location_at_time(t, explicit_by_time):
    if t in explicit_by_time:
        return explicit_by_time[t][0]

    previous_times = [time for time in explicit_by_time if time < t]
    if previous_times:
        return explicit_by_time[max(previous_times)][0]

    next_times = [time for time in explicit_by_time if time > t]
    if next_times:
        return explicit_by_time[min(next_times)][0]

    return None


def branch_characters(base, explicit, time_values, names, meta):
    """Ubiquitous actors (Di Giacomo et al., GD 2020): while a member is in several
    places at once, every location other than the main line's becomes a sub-actor
    (dashed branch) that is a member of real sessions at that location, so the
    layout gives it a slot and a session band like any other line."""
    by_id = {character["id"]: character for character in base["characters"]}
    next_id = max(by_id) + 1
    branches = []
    for member, times_by_index in explicit.items():
        life_start, life_end = by_id[member]["birthYear"], by_id[member]["deathYear"]
        open_runs = {}
        for t_idx, year in enumerate(time_values):
            entries = times_by_index.get(t_idx) or []
            active = set()
            if life_start <= year < life_end and entries:
                active = {(e["loc"], e["group"]) for e in entries[1:] if e["loc"] != entries[0]["loc"]}
            for key in [k for k in open_runs if k not in active]:
                branches.append((member, key, open_runs.pop(key), t_idx))
            for key in active - set(open_runs):
                open_runs[key] = t_idx
        for key, start in open_runs.items():
            branches.append((member, key, start, len(time_values) - 1))
    characters = []
    for member, (loc, group), start, end in sorted(branches, key=lambda b: (b[0], b[2], names.get(b[1][0], ""))):
        if start >= end:
            continue
        characters.append({
            "id": next_id, "name": f"{by_id[member]['name']}（{display_name(loc, names, meta) if loc in names else ''}）", "branchOf": member,
            "birthYear": time_values[start], "deathYear": time_values[end],
            "branchLocation": loc, "branchGroup": group, "startIndex": start, "endIndex": end,
        })
        next_id += 1
    return characters


def non_residence_spans(base, explicit, branches, time_values):
    """{line id: [[start year, end year], ...]} where a drawn line stands for a stay that is not a residence
    (school, work, travel, hospital): the views draw those stretches dashed and thin, homes solid and thick.
    A session without a category counts as a residence (older data)."""
    def spans(ts, dashed):
        out, run = [], None
        for t in ts:
            if dashed(t) and run is None:
                run = t
            elif not dashed(t) and run is not None:
                out.append([time_values[run], time_values[t]])
                run = None
        if run is not None:
            out.append([time_values[run], time_values[min(ts[-1] + 1, len(time_values) - 1)]])
        return out

    result = {}
    for character in base["characters"]:
        by_time = explicit.get(character["id"], {})
        ts = [t for t, year in enumerate(time_values) if character["birthYear"] <= year < character["deathYear"]]
        main = lambda t: (infer_member_location_at_time(t, by_time) or {"residence": True})["residence"] is False
        result[character["id"]] = spans(ts, main) if ts else []
    for branch in branches:
        by_time = explicit.get(branch["branchOf"], {})
        home = lambda t: any(e["loc"] == branch["branchLocation"] and e["residence"] for e in by_time.get(t, []))
        result[branch["id"]] = spans(list(range(branch["startIndex"], branch["endIndex"])), lambda t: not home(t))
    return {cid: runs for cid, runs in result.items() if runs}


def merge_sessions(base, level, names, meta):
    labels = [int(label) for label in base["timeLabels"]]
    time_values = set(labels)
    for character in base["characters"]:
        time_values.add(character["birthYear"])
        time_values.add(character["deathYear"])
    for session in base["sessions"]:
        time_values.add(session_start_year(session, labels))
        time_values.add(session_end_year(session, labels))
    for evidence in base.get("locationEvidence", []):
        time_values.add(evidence["year"])
    time_values = sorted(time_values)

    start = min(i for i, year in enumerate(time_values) if any(character["birthYear"] <= year < character["deathYear"] for character in base["characters"]))
    end = max(i for i, year in enumerate(time_values) if any(character["birthYear"] <= year < character["deathYear"] for character in base["characters"])) + 1
    explicit = explicit_location_by_member_and_time(base, level, names, meta, labels, time_values)
    branches = branch_characters(base, explicit, time_values, names, meta)
    life_windows = {
        character["id"]: (
            character["birthYear"],
            character["deathYear"],
        )
        for character in base["characters"]
    }

    frames = []
    for t in range(start, end):
        year = time_values[t]
        by_location = {}
        for character in base["characters"]:
            member = character["id"]
            life_start_year, life_end_year = life_windows[member]
            if not (life_start_year <= year < life_end_year):
                continue
            loc = infer_member_location_at_time(t, explicit.get(member, {}))
            if loc is None:
                continue
            by_location.setdefault((loc["loc"], loc.get("group", loc["loc"])), set()).add(member)
        for branch in branches:
            if branch["startIndex"] <= t < branch["endIndex"]:
                by_location.setdefault((branch["branchLocation"], branch["branchGroup"]), set()).add(branch["id"])

        frames.append({
            loc: tuple(sorted(members))
            for loc, members in by_location.items()
            if members
        })

    open_sessions = {}
    sessions = []

    def close_session(loc, group, members, session_start, session_end):
        if not members or session_start >= session_end:
            return
        item = {
            "id": len(sessions),
            "location": loc,
            "members": list(members),
            "start": session_start,
            "end": session_end,
            "startYear": time_values[session_start],
            "endYear": time_values[session_end] if session_end < len(time_values) else time_values[-1],
        }
        if group != loc:
            item["groupLocation"] = group
        sessions.append(item)

    for offset, frame in enumerate(frames):
        t = start + offset
        next_open = {}
        for loc, members in sorted(frame.items()):
            key = (loc, members)
            if key in open_sessions:
                next_open[key] = open_sessions[key]
            else:
                next_open[key] = t

        for key, session_start in open_sessions.items():
            if key not in next_open:
                loc_key, members = key
                close_session(loc_key[0], loc_key[1], members, session_start, t)

        open_sessions = next_open

    for key, session_start in open_sessions.items():
        loc_key, members = key
        close_session(loc_key[0], loc_key[1], members, session_start, end)

    return sessions, time_values, branches


# Per-page option defaults (patched into the page's `options` object).
# City has ~100 frames, many lines and often more than 7 locations per frame:
#  - consistencyWeight (alpha) 0.3 adds inertia to the location order where the
#    exhaustive search doesn't run (fewest cliff drops/crossings in a sweep);
#  - a wider canvas gives each frame room, so moves aren't squeezed into cliffs;
#  - soft alignment + stronger whitespace term + smaller dout let the QP close
#    the gaps hard-aligned lines held open (vertical span ~1660 -> ~850 px).
# Prefecture uses the same soft alignment/whitespace: hard (5b) equalities
# carried the dense 1860s spacing back into the sparse 1835-50 frames
# (initial span 1082 -> 170 px, merge drops into 東京都 675 -> 160 px).
# Other pages keep the paper's defaults.
PAGE_OPTIONS = {
    "storyline_city.html": {"consistencyWeight": 0.3, "width": 7500, "alignmentHard": "false", "lambdaWhite": 1, "dout": 60},
    "storyline_prefecture.html": {"alignmentHard": "false", "lambdaWhite": 1, "dout": 60},
    # Same compaction for 地方: brief visits to a region whose slot sat far above the
    # bundle drew 300-500px spikes; the whitespace term pulls those slots down
    # (humps over 120px 75 -> 30, crossings unchanged, layout 6.2s -> 2.2s).
    "storyline_region.html": {"alignmentHard": "false", "lambdaWhite": 1, "dout": 60},
    # 300+ branch lines: with whitespace this weak the optimum is nearly flat and
    # OSQP ran out its 6000 iterations (10-25s). A firmer whitespace term and a
    # 0.01px tolerance converge in ~1s with the same humps/crossings.
    "storyline_district.html": {"lambdaWhite": 0.2, "epsAbs": "1e-2", "epsRel": "1e-2"},
    "storyline_facility.html": {"lambdaWhite": 0.2, "epsAbs": "1e-2", "epsRel": "1e-2"},
    "storyline_subfacility.html": {"lambdaWhite": 0.2, "epsAbs": "1e-2", "epsRel": "1e-2"},
    # hard alignment leaves OSQP at max iterations here (27s to converge with 40000)
    "storyline_continent.html": {"alignmentHard": "false"},
}
OPTION_DEFAULTS = {
    "consistencyWeight": ("consistencyWeight: 0.0,   //", 'id="consistencyWeight" min="0" max="1" step="0.05" value="0"'),
    "width": ("        width: 3000,", None),
    "dout": ("        dout: 76,", None),
    "lambdaWhite": ("        lambdaWhite: 0.02,", None),
    "alignmentHard": ("        alignmentHard: true,", None),
    "epsAbs": ("        epsAbs: 1e-3,", None),
    "epsRel": ("        epsRel: 1e-3,", None),
}


def write_html(filename, data_file, title):
    src = (ROOT / "index_region_alpha_demo.html").read_text(encoding="utf-8")
    for key, value in PAGE_OPTIONS.get(filename, {}).items():
        option, slider = OPTION_DEFAULTS[key]
        assert option in src, option
        src = src.replace(option, option.replace(option.split(":")[1].split(",")[0].strip(), str(value)), 1)
        if slider:
            src = src.replace(slider, slider.replace('value="0"', f'value="{value}"'), 1)
    src = src.replace(
        'var DATASET = { path: "dataset/bungo_relationships.json", name: "日本近現代文学史: 啓蒙期・翻訳文学・政治小説" };',
        f'var DATASET = {{ path: "dataset/{data_file}", name: "日本近現代文学史: {title}" }};',
    )
    src = src.replace("<title>文豪の関係性 Storyline</title>", f"<title>日本近現代文学史: {title}</title>")
    (ROOT / filename).write_text(src, encoding="utf-8")


def add_region_places(base, names):
    """The 地方 view's places (関東地方 ...), which are not in the tree: give each a location id."""
    for region in REGIONS:
        if region not in names.values():
            loc_id = max(names) + 1
            names[loc_id] = region
            base["locations_by_id"][loc_id] = {"id": loc_id, "name": region}


def display_name(loc_id, names, meta):
    """The plain name of a place: 町田（鹿足郡津和野町） -> 町田, 文京区（町字不明） -> 文京区. A place shallower
    than the view (a stay known only down to 金沢市 in the facility view) also shows just its name."""
    match = NAME_SUFFIX.match(names[loc_id])
    if match and (match.group(2) == "町字不明" or match.group(2) in {names.get(i) for i in path_to_root(loc_id, meta)}):
        return match.group(1)
    return names[loc_id]


def clean_labels(locations, names, meta):
    for loc in locations:
        if loc["sourceId"] in names:
            loc["name"] = display_name(loc["sourceId"], names, meta)


def write_views_meta():
    """The constants the browser-side view builder (lib/storyline_derive.js, used by
    storyline_drilldown.html) needs, so it never keeps its own copy of them."""
    meta = {
        "levels": [{"key": level, "label": label} for level, label, _, _ in LEVELS],
        "levelDepth": LEVEL_DEPTH,
        "regions": REGIONS,
        "prefRegion": PREF_REGION,
        "parentLevel": PARENT_LEVEL,
        "pageOptions": {level: PAGE_OPTIONS.get(html_file, {}) for level, _, _, html_file in LEVELS},
    }
    (ROOT / "dataset" / "bungo_views.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    write_views_meta()
    base = json.loads(BASE.read_text(encoding="utf-8"))
    names = {loc["id"]: loc["name"] for loc in base["locations"]}
    base["locations_by_id"] = {loc["id"]: loc for loc in base["locations"]}
    meta = walk_tree(base["locationTree"])
    add_region_places(base, names)

    for level, label, data_file, html_file in LEVELS:
        sessions, time_values, branches = merge_sessions(base, level, names, meta)
        labels = [int(label) for label in base["timeLabels"]]
        explicit = explicit_location_by_member_and_time(base, level, names, meta, labels, time_values)
        dashed = non_residence_spans(base, explicit, branches, time_values)
        locations, sessions = reindex_locations(base, sessions)
        clean_labels(locations, names, meta)
        out = deepcopy(base)
        out.pop("locations_by_id", None)
        out["title"] = f"日本近現代文学史: {label}粒度"
        out["description"] = base["description"] + f" セッション粒度: {label}。"
        out["granularity"] = label
        out["locations"] = locations
        out["sessions"] = sessions
        out["characters"] = base["characters"] + [
            {k: v for k, v in branch.items() if k in {"id", "name", "branchOf", "birthYear", "deathYear"}} for branch in branches
        ]
        for character in out["characters"]:
            if character["id"] in dashed:
                character["nonResidence"] = dashed[character["id"]]
        out["timeValues"] = time_values
        out["locationTree"] = build_grouped_tree(locations, sessions, level, names, meta)
        (ROOT / "dataset" / data_file).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_html(html_file, data_file, f"{label}粒度")


if __name__ == "__main__":
    main()
