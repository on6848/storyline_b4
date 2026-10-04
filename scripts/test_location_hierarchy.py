"""7-slot place hierarchy (0 大州 > 1 国 > 2 地方・州 > 3 都道府県 > 4 市区町村 > 5 町字 > 6 施設).

    python3 scripts/test_location_hierarchy.py      (also collected by pytest if installed)
"""
import copy
import json
from pathlib import Path

import migrate_continents
from auto_sessions import attach_place, canonical_path, slot_keys, slot_problems
from build_bungo_granularity import LEVEL_DEPTH

base = json.loads((Path(__file__).resolve().parents[1] / "dataset" / "bungo_relationships.json").read_text(encoding="utf-8"))
migrate_continents.migrate(base)


def test_domestic_detailed():
    path = canonical_path(base, ["日本", "東京都", "港区", "芝大門", "増上寺"])
    assert path == ["アジア", "日本", "関東地方", "東京都", "港区", "芝大門", "増上寺"]
    assert slot_keys(path) == {"continent": "アジア", "country": "日本", "region": "関東地方", "prefecture": "東京都",
                               "municipality": "港区", "district": "芝大門", "facility": "増上寺"}


def test_domestic_coarse():
    keys = slot_keys(canonical_path(base, ["日本", "石川県", "金沢市"]))
    assert (keys["region"], keys["prefecture"], keys["municipality"]) == ("中部地方", "石川県", "金沢市")
    assert keys["district"] is None and keys["facility"] is None


def test_international():
    path = canonical_path(base, ["ヨーロッパ", "ドイツ", "ベルリン", "ミッテ区", "シャリテ病院"])
    keys = slot_keys(path)
    assert len(path) == 7 and keys["region"] == "ベルリン州" and keys["prefecture"] == "ベルリン"  # state bridged
    assert (keys["municipality"], keys["district"], keys["facility"]) == ("ミッテ区", None, "シャリテ病院")  # 町字 bridged


def test_facility_without_district_stays_at_slot_6():
    path = canonical_path(base, ["東京都", "港区", "未知の私塾"])
    assert len(path) == 7 and path[5] == "港区（町字不明）" and slot_keys(path)["district"] is None
    assert canonical_path(base, ["東京都", "東京大学"])[4:] == ["文京区", "本郷", "東京大学"]  # known branch, no bridge


def test_mixed_tree_has_no_slot_misalignment():
    data = copy.deepcopy(base)
    for raw in (["日本", "東京都", "港区", "芝大門", "増上寺"], ["日本", "石川県", "金沢市"], ["東京都", "港区", "未知の私塾"],
                ["ヨーロッパ", "ドイツ", "ベルリン", "ミッテ区", "シャリテ病院"], ["イギリス", "ロンドン"]):
        attach_place(data, raw)
    paths = migrate_continents.tree_paths(data).values()
    assert max(map(len, paths)) <= 7
    facilities = [p for p in paths if p[-1] in {"増上寺", "未知の私塾", "シャリテ病院"}]
    assert len(facilities) == 3 and all(len(p) - 1 == LEVEL_DEPTH["facility"] for p in facilities)
    assert not any(slot_problems(p) for p in facilities)
    assert LEVEL_DEPTH == {"continent": 0, "country": 1, "region": 2, "prefecture": 3, "city": 4, "facility": 6}


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
    print("location hierarchy: ok")
