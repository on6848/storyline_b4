"""Audit the saved place tree against the 7-slot hierarchy and fix the misfilings that are known.

    0 大州 > 1 国 > 2 都道府県・州 > 3 市区町村 > 4 町字 > 5 施設 > 6 部局

    python3 scripts/validate_and_fix_places.py           # audit report only
    python3 scripts/validate_and_fix_places.py --apply   # fix, then save through the versioned save check

Fixes (node ids are kept, so sessions and works stay attached):
  - old 日本 / 海外 roots -> continents (migrate_continents);
  - a designated city's ward pushed one tier down -> one 市区町村 (大阪市 > 中央区 -> 大阪市中央区);
  - REHOME: facilities known to sit in a 町名 that was skipped;
  - a misfiled leaf whose name already exists on a clean branch -> merged into it (東京都 > 東京大学 ->
    東京都 > 文京区 > 本郷 > 東京大学), its sessions/works moved over;
  - a facility straight under its 市区町村 -> bridged to slot 5 under 港区（町字不明）;
  - the 地方 tier is dropped (the 地方 view derives it), typos and composite names are split into slots.
Everything else that breaks the slots is listed for review: an unknown location is not made up.
"""

import argparse
import json
import sys

import auto_sessions as slots
from migrate_continents import migrate, refresh_paths, tree_paths
from storyline_editor_server import BASE, StaleData, data_version, save_dataset

TYPOS = {"横浜正金額行": "横浜正金銀行", "甲府徴典館": "甲府徽典館", "静止学問所": "静岡学問所"}
# Facilities filed straight under their 市区町村: name -> branch from the prefecture down (verified addresses).
REHOME = {
    "御成門小学校": ["東京都", "港区", "芝公園"],      # 港区芝公園3丁目
    "日比谷高等学校": ["東京都", "千代田区", "永田町"],  # 千代田区永田町2丁目
    "富岡製糸場": ["群馬県", "富岡市", "富岡"],          # 富岡市富岡1
    "光永寺": ["長崎県", "長崎市", "桶屋町"],            # 長崎市桶屋町
}
# Places resolved by hand from their sessions: name -> full 7-slot path (an existing path = merged into it).
RESOLVE = {
    # 森鷗外's study: the university's main site (Augustusplatz) is in Leipzig-Mitte.
    "ライプツィヒ大学": ["ヨーロッパ", "ドイツ", "ザクセン州", "ライプツィヒ", "ミッテ区", "ライプツィヒ大学"],
    # 矢野龍渓 as minister to Qing (1897-99): the Japanese legation in Beijing's Legation Quarter.
    "清国公使館": ["アジア", "中国", "北京市", "東城区", "東交民巷", "清国公使館"],
    "北京": ["アジア", "中国", "北京市"],  # 北京市 is already the city (slot 2 like 東京都): fold the duplicate tier
    # 樋口一葉 1877-81, while the family lived in 本郷: the ward is known, the 町字 is not.
    "私立吉川学校": ["アジア", "日本", "東京都", "文京区", "文京区（町字不明）", "私立吉川学校"],
    # 中江兆民・末広鉄腸・矢野龍渓's politics and papers: the government quarter, no single 町字.
    "政府・新聞社周辺": ["アジア", "日本", "東京都", "千代田区", "千代田区（町字不明）", "政府・新聞社周辺"],
    # 幸田露伴's 1887 journey home (突貫紀行): a route, filed at its endpoint.
    "北海道から東京都": ["アジア", "日本", "東京都"],
    # Composite names split into their slots (慶應義塾 alone is the 浜松町 campus, so the 三田 one keeps its suffix).
    "慶應義塾・三田": ["アジア", "日本", "東京都", "港区", "三田", "慶應義塾（三田）"],
    "東京女子専門学校（千代田区）": ["アジア", "日本", "東京都", "千代田区", "千代田区（町字不明）", "東京女子専門学校"],
    "横浜居留地・横浜正金銀行": ["アジア", "日本", "神奈川県", "横浜市", "横浜居留地", "横浜正金銀行"],
}
VAGUE = ("から",)  # 北海道から東京都: a route, not a place


def fixed_path(path):
    """Where a node with this tree path belongs (a pure function of the path, so a subtree moves as one)."""
    path = [TYPOS.get(name, name) for name in path]
    if path[:2] == ["アジア", "日本"] and len(path) > 2 and path[2] in slots.REGIONS:
        path = path[:2] + path[3:]  # 地方 is not a slot: the 地方 view derives it from the prefecture
    path = slots.merge_city_ward(path)
    for i, name in enumerate(path):
        if name in RESOLVE:
            path = RESOLVE[name] + path[i + 1:]
            break
        if slots.strip_note(name) in REHOME:
            path = ["アジア", "日本"] + REHOME[slots.strip_note(name)] + path[i:]
            break
    # A 町字 bridge only belongs at slot 4 (abroad, the city's district already fills it).
    return [name for i, name in enumerate(path) if not name.endswith(slots.NO_DISTRICT) or i == 4]


def issues(path, leaf):
    """Review notes for one place path (after fixing); the facility checks only apply to leaves."""
    notes = slots.slot_problems(path)
    if any(word in path[-1] for word in VAGUE):
        notes.append("地名ではありません（経路・範囲）")
    if leaf and slots.missing_town(path):
        notes.append("町名が抜けています")
    if leaf and path[:2] != ["アジア", "日本"] and len(path) <= 5 and slots.FACILITY.search(slots.strip_note(path[-1])):
        notes.append("施設の上の階層が抜けています")
    return notes


def review(paths):
    parents = {tuple(p[:-1]) for p in paths.values()}
    return [f"{' > '.join(p)}: {'・'.join(issues(p, tuple(p) not in parents))}"
            for p in paths.values() if issues(p, tuple(p) not in parents)]


def rebuild(data, new_paths, merge):
    """Re-create the tree from each node's new path; merge[id] = id it is folded into. Returns removed ids."""
    names = {loc["id"]: loc for loc in data["locations"]}
    root = {"id": "root", "name": data["locationTree"].get("name", "所在地"), "children": []}
    at = {(): root}
    removed = set(merge)
    # parents first; a node keeping its name claims its path before one folded into it; stable = old order
    for loc_id, path in sorted(new_paths.items(), key=lambda kv: (len(kv[1]), kv[1][-1] != names[kv[0]]["name"])):
        if loc_id in merge:
            continue
        parent = ()
        for depth in range(len(path) - 1):  # create missing intermediate tiers (e.g. 京都市左京区)
            key = tuple(path[:depth + 1])
            if key not in at:
                new_id = max(names) + 1
                names[new_id] = {"id": new_id, "name": path[depth]}
                data["locations"].append(names[new_id])
                at[key] = {"id": new_id, "children": []}
                at[parent]["children"].append(at[key])
            parent = key
        key = tuple(path)
        if key in at:  # the branch already exists: fold this node into it
            merge[loc_id] = at[key]["id"]
            removed.add(loc_id)
            continue
        names[loc_id]["name"] = path[-1]
        at[key] = {"id": loc_id, "children": []}
        at[parent]["children"].append(at[key])
    for item in data["sessions"] + data["events"] + data.get("locationEvidence", []):
        while item.get("location") in merge:
            item["location"] = merge[item["location"]]
    data["locations"] = [loc for loc in data["locations"] if loc["id"] not in removed]
    data["locationTree"] = root
    return removed


def fix(data):
    """Fix data in place; returns (change lines, review lines before, review lines after)."""
    changes = [f"移行: {note}" for note in migrate(data)]
    before = tree_paths(data)
    review_before = review(before)
    new_paths = {loc_id: fixed_path(p) for loc_id, p in before.items()}
    clean = {tuple(p): i for i, p in new_paths.items() if not slots.slot_problems(p)}
    merge = {}
    has_children = {tuple(p[:-1]) for p in new_paths.values()}
    for loc_id, path in new_paths.items():
        if slots.slot_problems(path) and tuple(path) not in has_children:
            target = slots.known_path(data, path)
            if target and tuple(target) in clean and clean[tuple(target)] != loc_id:
                merge[loc_id] = clean[tuple(target)]
                new_paths[loc_id] = target
        elif tuple(path) not in has_children:  # a facility whose 町字 was skipped: bridge it down to slot 6
            new_paths[loc_id] = slots.bridge_district(data, path)
    emptied = {before[i][-2] for i in new_paths if new_paths[i][:-1] != before[i][:-1] and len(before[i]) > 1}
    removed = rebuild(data, new_paths, merge)
    names_by = {loc["name"]: loc["id"] for loc in data["locations"]}
    pruned = slots.prune_locations(data, [names_by[n] for n in emptied if n in names_by])  # e.g. an emptied 熊本市
    refresh_paths(data)
    after = tree_paths(data)
    for loc_id, path in before.items():
        target = after.get(merge.get(loc_id, loc_id))
        if target is None:
            continue
        if loc_id in removed:
            changes.append(f"統合: {' > '.join(path)}  ->  {' > '.join(target)}")
        elif target != path:
            changes.append(f"移動: {' > '.join(path)}  ->  {' > '.join(target)}")
    changes += [f"削除（未使用）: {name}" for name in pruned]
    review_after = review(after)
    return changes, review_before, review_after


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="修正して保存する（既定は監査レポートのみ）")
    args = parser.parse_args()
    raw = BASE.read_bytes()
    data, version = json.loads(raw), data_version(raw)
    changes, review_before, review_after = fix(data)
    print(f"監査（修正前）: 階層の問題 {len(review_before)}件")
    print("\n".join("  " + line for line in review_before))
    print(f"\n修正: {len(changes)}件")
    print("\n".join("  " + line for line in changes))
    print(f"\n要確認（自動修正できない・所在地不明）: {len(review_after)}件")
    print("\n".join("  " + line for line in review_after))
    if not args.apply or not changes:
        return 0
    try:
        errors = save_dataset(data, version)
    except StaleData as error:
        print(error, file=sys.stderr)
        return 1
    if errors:
        print("保存できませんでした:\n  " + "\n  ".join(errors), file=sys.stderr)
        return 1
    print(f"\n保存しました: {BASE}（エディタを開いている場合は再読込してください）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
