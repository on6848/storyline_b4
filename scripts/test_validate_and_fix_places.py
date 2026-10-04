import copy
import json
from pathlib import Path

import migrate_continents
import validate_and_fix_places as fixer
from auto_sessions import attach_place, slot_problems
from storyline_editor_server import validate

base = json.loads((Path(__file__).resolve().parents[1] / "dataset" / "bungo_relationships.json").read_text(encoding="utf-8"))
data = copy.deepcopy(base)
migrate_continents.migrate(data)
names = lambda: {loc["id"]: loc["name"] for loc in data["locations"]}
by_name = lambda n: next(i for i, m in names().items() if m == n)
# Misfilings the old pipeline produced: a facility in the 市区町村 slot, a designated city's ward a tier down.
pref = next(n for n in migrate_continents.tree_paths(data) if names()[n] == "東京都")
node = lambda tree, i: tree if tree.get("id") == i else next((r for c in tree.get("children", []) for r in [node(c, i)] if r), None)
stray = max(names()) + 1
data["locations"].append({"id": stray, "name": "東京大学（東京都）"})
node(data["locationTree"], pref)["children"].append({"id": stray, "children": []})
data["sessions"][0]["location"] = stray
ward = attach_place(data, ["アジア", "日本", "近畿地方", "大阪府", "大阪市", "東区（大阪市）"])  # ward under its city, as old data had it
attach_place(data, ["アジア", "日本", "近畿地方", "大阪府", "大阪市", "東区（大阪市）", "道修町"])

changes, before, after = fixer.fix(data)
paths = migrate_continents.tree_paths(data)
assert data["sessions"][0]["location"] == by_name("東京大学"), "the stray leaf is merged into the clean branch"
assert paths[by_name("東京大学")] == ["アジア", "日本", "関東地方", "東京都", "文京区", "本郷", "東京大学"]
assert stray not in names() and any(c.startswith("統合:") and "東京大学" in c for c in changes)
assert paths[ward] == ["アジア", "日本", "近畿地方", "大阪府", "大阪市東区"] and names()[ward] == "大阪市東区"  # node id kept, renamed
assert paths[by_name("道修町")][-2:] == ["大阪市東区", "道修町"]
assert paths[by_name("松江市")] == ["アジア", "日本", "中国地方", "島根県", "松江市"]  # a city stays at slot 4
assert not any(slot_problems(p) for p in paths.values()) and after == []
assert paths[by_name("私立吉川学校")][4:] == ["文京区", "文京区（町字不明）", "私立吉川学校"]
assert "北海道から東京都" not in names().values()  # a route: folded into its endpoint 東京都
assert validate(data) == [], validate(data)
assert fixer.fix(data)[0] == []  # idempotent
print("validate_and_fix_places: ok")
