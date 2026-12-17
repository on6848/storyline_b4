"""0-6 slot place hierarchy (0 大州 > 1 国 > 2 都道府県・州 > 3 市区町村 > 4 町字 > 5 施設 > 6 部局) and its views.

    python3 scripts/test_location_hierarchy.py      (also collected by pytest if installed)
"""
import copy
import json
from pathlib import Path

import build_bungo_granularity as builder
import migrate_continents
from auto_sessions import attach_place, canonical_path, slot_keys, slot_problems

ROOT = Path(__file__).resolve().parents[1]
base = json.loads((ROOT / "dataset" / "bungo_relationships.json").read_text(encoding="utf-8"))
migrate_continents.migrate(base)


def test_domestic_detailed():
    path = canonical_path(base, ["日本", "関東地方", "東京都", "港区", "芝大門", "増上寺"])  # a 地方 given is dropped
    assert path == ["アジア", "日本", "東京都", "港区", "芝大門", "増上寺"]
    assert slot_keys(path) == {"continent": "アジア", "country": "日本", "prefecture": "東京都", "municipality": "港区",
                               "district": "芝大門", "facility": "増上寺", "subfacility": None}


def test_subfacility():
    keys = slot_keys(canonical_path(base, ["日本", "東京都", "文京区", "本郷", "東京大学", "医学部"]))
    assert (keys["facility"], keys["subfacility"]) == ("東京大学", "医学部")


def test_domestic_coarse():
    keys = slot_keys(canonical_path(base, ["日本", "石川県", "金沢市"]))
    assert (keys["prefecture"], keys["municipality"], keys["district"], keys["facility"]) == ("石川県", "金沢市", None, None)


def test_international():
    keys = slot_keys(canonical_path(base, ["ヨーロッパ", "ドイツ", "ベルリン", "ミッテ区", "シャリテ病院"]))
    assert keys["prefecture"] == "ベルリン州" and keys["municipality"] == "ベルリン"  # state bridged
    assert (keys["district"], keys["facility"]) == ("ミッテ区", "シャリテ病院")


def test_facility_without_district_stays_at_slot_5():
    path = canonical_path(base, ["東京都", "港区", "未知の私塾"])
    assert len(path) == 6 and path[4] == "港区（町字不明）" and slot_keys(path)["district"] is None
    assert canonical_path(base, ["東京都", "東京大学"])[3:] == ["文京区", "本郷", "東京大学"]  # known branch, no bridge


def test_mixed_tree_has_no_slot_misalignment():
    data = copy.deepcopy(base)
    for raw in (["日本", "東京都", "港区", "芝大門", "増上寺"], ["日本", "石川県", "金沢市"], ["東京都", "港区", "未知の私塾"],
                ["ヨーロッパ", "ドイツ", "ベルリン", "ミッテ区", "シャリテ病院"], ["イギリス", "ロンドン"]):
        attach_place(data, raw)
    paths = migrate_continents.tree_paths(data).values()
    assert max(map(len, paths)) <= 7 and not any(slot_problems(p) for p in paths)
    facilities = [p for p in paths if p[-1] in {"増上寺", "未知の私塾", "シャリテ病院"}]
    assert len(facilities) == 3 and all(len(p) - 1 == builder.LEVEL_DEPTH["facility"] for p in facilities)


def test_every_view_clusters_cleanly():
    """Each of the views (7 slots + the derived 地方) built from the saved data: every session points at a
    named place of that view, years are finite, and no 'undefined'/'NaN' reaches the page data."""
    for level, label, data_file, html_file in builder.LEVELS:
        view = json.loads((ROOT / "dataset" / data_file).read_text(encoding="utf-8"))
        places = {loc["id"]: loc["name"] for loc in view["locations"]}
        assert places and all(name.strip() for name in places.values()), label
        assert all(s["location"] in places and s["members"] for s in view["sessions"]), label
        assert all(s["startYear"] < s["endYear"] for s in view["sessions"]), label
        text = json.dumps(view, ensure_ascii=False)
        assert "undefined" not in text and "NaN" not in text and "Infinity" not in text, label
        assert (ROOT / html_file).exists(), html_file
    region = json.loads((ROOT / "dataset" / "bungo_region.json").read_text(encoding="utf-8"))
    assert "関東地方" in {loc["name"] for loc in region["locations"]}  # derived from the prefecture
    facility = json.loads((ROOT / "dataset" / "bungo_facility.json").read_text(encoding="utf-8"))
    # Every view label is the plain place name: no "[...] 滞在" wrapper, no disambiguation suffix.
    for level, label, data_file, html_file in builder.LEVELS:
        view = json.loads((ROOT / "dataset" / data_file).read_text(encoding="utf-8"))
        assert not any("滞在" in loc["name"] or loc["name"].startswith("[") or "町字不明" in loc["name"] for loc in view["locations"]), label
    assert "町田" in {loc["name"] for loc in facility["locations"]}


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
    print("location hierarchy: ok")
