import build_bungo_granularity as builder


def make_base(categories=None):
    sessions = [
        {"id": 0, "location": 2, "members": [0], "start": 0, "end": 1, "startYear": 1900, "endYear": 1910},
        {"id": 1, "location": 3, "members": [0], "start": 0, "end": 1, "startYear": 1903, "endYear": 1905},
        {"id": 2, "location": 4, "members": [0], "start": 0, "end": 1, "startYear": 1904, "endYear": 1904.5},
        {"id": 3, "location": 3, "members": [1], "start": 0, "end": 1, "startYear": 1900, "endYear": 1910},
    ]
    for session, category in zip(sessions, categories or []):
        if category:
            session["category"] = category
    return {
        "timeLabels": ["1900", "1910"],
        "characters": [{"id": 0, "name": "テスト太郎", "birthYear": 1900, "deathYear": 1910},
                       {"id": 1, "name": "同級生", "birthYear": 1900, "deathYear": 1910}],
        "locations": [
            {"id": 0, "name": "日本"},
            {"id": 1, "name": "ヨーロッパ"},
            {"id": 2, "name": "自宅"},
            {"id": 3, "name": "大学"},
            {"id": 4, "name": "温泉"},
            {"id": 5, "name": "港区"},
            {"id": 6, "name": "関東地方"},
            {"id": 7, "name": "東京都"},
            {"id": 8, "name": "アジア"},
        ],
        "locationTree": {
            "id": "root",
            "children": [
                {"id": 8, "children": [{"id": 0, "children": [{"id": 7, "children": [{"id": 5, "children": [
                    {"id": 2, "children": []}, {"id": 3, "children": []}, {"id": 4, "children": []}]}]}]}]},
                {"id": 1, "children": []},
            ],
        },
        "sessions": sessions,
    }


def build(base, level="facility"):
    names = {loc["id"]: loc["name"] for loc in base["locations"]}
    base["locations_by_id"] = {loc["id"]: loc for loc in base["locations"]}
    sessions, time_values, branches = builder.merge_sessions(base, level, names, builder.walk_tree(base["locationTree"]))
    spans = lambda cid: sorted((time_values[s["start"]], time_values[s["end"]], s["location"], tuple(s["members"])) for s in sessions if cid in s["members"])
    return branches, spans


# Uncategorized data keeps the old rule: the shortest concurrent stay takes the main line.
branches, spans = build(make_base())
assert [(t0, t1, loc) for t0, t1, loc, _ in spans(0)] == [(1900, 1903, 2), (1903, 1904, 3), (1904, 1904.5, 4), (1904.5, 1905, 3), (1905, 1910, 2)]

# With categories the residence stays the main line and every other concurrent
# location (here two at once) becomes its own sub-actor with real sessions.
branches, spans = build(make_base(["residence", "education", "travel_retreat"]))
assert [(t0, t1, loc) for t0, t1, loc, _ in spans(0)] == [(1900, 1910, 2)]
assert [(b["name"], b["branchOf"], b["birthYear"], b["deathYear"]) for b in branches] == [
    ("テスト太郎（大学）", 0, 1903, 1905), ("テスト太郎（温泉）", 0, 1904, 1904.5)]
school, spa = branches
# The school branch shares the 大学 session (and its band) with the classmate.
assert [(t0, t1, loc, members) for t0, t1, loc, members in spans(school["id"])] == [(1903, 1905, 3, (1, school["id"]))]
assert [(t0, t1, loc) for t0, t1, loc, _ in spans(spa["id"])] == [(1904, 1904.5, 4)]

# At city level all three places are 港区, so there is nothing to branch to.
branches, _ = build(make_base(["residence", "education", "travel_retreat"]), "city")
assert branches == [], branches

# Reindexing remaps every used location, including branch-only ones.
base = make_base(["residence", "education", "travel_retreat"])
names = {loc["id"]: loc["name"] for loc in base["locations"]}
base["locations_by_id"] = {loc["id"]: loc for loc in base["locations"]}
sessions, _, _ = builder.merge_sessions(base, "facility", names, builder.walk_tree(base["locationTree"]))
locations, _ = builder.reindex_locations(base, sessions)
assert {loc["sourceId"] for loc in locations} == {2, 3, 4}

# Each view takes the ancestor at its slot of アジア > 日本 > 東京都 > 港区 > 大学; 地方 (6, not in the tree)
# is derived from the prefecture.
base = make_base()
meta, names = builder.walk_tree(base["locationTree"]), {loc["id"]: loc["name"] for loc in base["locations"]}
assert [builder.level_location(3, level, names, meta) for level in ("continent", "country", "region", "prefecture", "city", "district", "facility", "subfacility")] == [8, 0, 6, 7, 5, 3, 3, 3]
assert builder.level_location(1, "prefecture", names, meta) == 1  # a place shallower than the view stands for itself
# ... and shows just its plain name in deeper views (港区 in the facility view): no brackets, no 滞在.
places = [{"id": 0, "sourceId": 5, "name": "港区"}, {"id": 1, "sourceId": 3, "name": "大学"}]
builder.clean_labels(places, names, meta)
assert [p["name"] for p in places] == ["港区", "大学"]
# A disambiguation suffix naming an ancestor, or the 町字不明 placeholder, is dropped; other parentheses stay.
assert builder.display_name(3, {**names, 3: "大学（港区）"}, meta) == "大学"
assert builder.display_name(5, {**names, 5: "港区（町字不明）"}, meta) == "港区"
assert builder.display_name(3, {**names, 3: "大学（本館）"}, meta) == "大学（本館）"

# Line style follows the category: the home line stays solid, school and travel branches are dashed over their
# whole span; a main line resting on a non-residence stay is dashed there; uncategorized sessions count as homes.
def dashed_spans(categories):
    base = make_base(categories)
    meta, names = builder.walk_tree(base["locationTree"]), {loc["id"]: loc["name"] for loc in base["locations"]}
    base["locations_by_id"] = {loc["id"]: loc for loc in base["locations"]}
    _, time_values, branches = builder.merge_sessions(base, "facility", names, meta)
    explicit = builder.explicit_location_by_member_and_time(base, "facility", names, meta, [1900, 1910], time_values)
    spans = builder.non_residence_spans(base, explicit, branches, time_values)
    return {next((b["name"] for b in branches if b["id"] == cid), cid): runs for cid, runs in spans.items()}


assert dashed_spans(["residence", "education", "travel_retreat"]) == {"テスト太郎（大学）": [[1903, 1905]], "テスト太郎（温泉）": [[1904, 1904.5]]}
assert dashed_spans(None) == {}
assert dashed_spans(["employment", "residence", None])[0] == [[1900, 1903], [1905, 1910]]  # 大学 is home 1903-05

print("build_bungo_granularity branches: ok")
