"""Migrate the location tree from the old 日本 / 海外 roots to the global ontology:

    大州 > 国 > 地方・州 > 都道府県・主要都市 > 市区町村 > 町名 > 施設 (> 詳細)

Idempotent: data already rooted in continents is left alone. The editor server applies it
automatically when it loads old-format data; run this file to migrate and save the dataset:

    python3 scripts/migrate_continents.py
"""

import json
import sys

CONTINENTS = ["アジア", "ヨーロッパ", "北アメリカ", "南アメリカ", "アフリカ", "オセアニア"]
CONTINENT_OF = {
    "日本": "アジア", "中国": "アジア", "台湾": "アジア", "朝鮮": "アジア", "韓国": "アジア", "インド": "アジア", "ベトナム": "アジア",
    "イギリス": "ヨーロッパ", "フランス": "ヨーロッパ", "ドイツ": "ヨーロッパ", "ロシア": "ヨーロッパ", "オランダ": "ヨーロッパ",
    "ポルトガル": "ヨーロッパ", "イタリア": "ヨーロッパ", "スペイン": "ヨーロッパ", "ベルギー": "ヨーロッパ", "スイス": "ヨーロッパ",
    "オーストリア": "ヨーロッパ", "アメリカ": "北アメリカ", "カナダ": "北アメリカ", "ブラジル": "南アメリカ",
    "エジプト": "アフリカ", "オーストラリア": "オセアニア",
}
# Old overseas cities sat directly under their country; give them their 地方・州 level.
REGION_OF_CITY = {
    "ロンドン": "イングランド", "パリ": "イル＝ド＝フランス", "サンフランシスコ": "カリフォルニア州",
    "ライプツィヒ": "ザクセン州", "ドレスデン": "ザクセン州", "ミュンヘン": "バイエルン州", "ベルリン": "ベルリン州",
    "ユトレヒト": "ユトレヒト州", "リスボン": "リスボン県", "大連": "遼寧省", "奉天": "遼寧省", "香港": "香港特別行政区",
}
# Nodes that were filed under the wrong parent: name -> new parent name.
REHOME = {"清国公使館": "北京市", "北海道から東京都": "日本"}
CONTAINERS = {"海外", "欧州"}  # old grouping nodes, removed once emptied


def needs_migration(data):
    names = {loc["id"]: loc["name"] for loc in data["locations"]}
    return any(names.get(child["id"]) not in CONTINENTS for child in data["locationTree"].get("children", []))


def migrate(data):
    """Rewrite data["locationTree"] / data["locations"] in place; returns a list of change notes."""
    if not needs_migration(data):
        return []
    notes = []
    names = {loc["id"]: loc["name"] for loc in data["locations"]}
    root = data["locationTree"]

    def new_node(name):
        loc_id = max(names) + 1
        names[loc_id] = name
        data["locations"].append({"id": loc_id, "name": name})
        return {"id": loc_id, "children": []}

    def child(parent, name):
        found = next((c for c in parent["children"] if names[c["id"]] == name), None)
        if found is None:
            found = new_node(name)
            parent["children"].append(found)
            notes.append(f"追加: {names[parent['id']] if parent is not root else 'ルート'} > {name}")
        return found

    # 1. Collect every country-level node: 日本, 海外's children, and the children of containers (欧州).
    old_roots, countries, leftovers = root["children"], [], []
    root["children"] = []
    queue = list(old_roots)
    while queue:
        node = queue.pop(0)
        name = names[node["id"]]
        if name in CONTAINERS:
            queue.extend(node["children"])
        elif name in CONTINENT_OF:
            countries.append(node)
        else:
            leftovers.append(node)
    for country in countries:
        child(root, CONTINENT_OF[names[country["id"]]])["children"].append(country)
        notes.append(f"移動: {names[country['id']]} → {CONTINENT_OF[names[country['id']]]}")

    def find(name, node=root):
        if node is not root and names[node["id"]] == name:
            return node
        return next((hit for c in node["children"] for hit in [find(name, c)] if hit), None)

    def parent_of(target, node=root):
        if any(c is target for c in node["children"]):
            return node
        return next((hit for c in node["children"] for hit in [parent_of(target, c)] if hit), None)

    # 2. Nodes that were not countries (e.g. a route filed under 海外) and known misfiled nodes.
    used = ({s["location"] for s in data["sessions"]} | {e.get("location") for e in data.get("events", [])}
            | {e.get("location") for e in data.get("locationEvidence", [])})

    def subtree(node):
        return [node["id"]] + [i for c in node["children"] for i in subtree(c)]
    for node in leftovers + [n for n in (find(name) for name in REHOME) if n]:
        target = find(REHOME.get(names[node["id"]], ""))
        if target is None and not used & set(subtree(node)):  # an unused leftover such as 北米・欧州 > 米欧旅行
            data["locations"] = [loc for loc in data["locations"] if loc["id"] not in subtree(node)]
            notes.append(f"削除: {'、'.join(names[i] for i in subtree(node))}")
            continue
        if target is None:
            raise ValueError(f"移行先が分からない場所があります: {names[node['id']]}")
        old_parent = parent_of(node)
        if old_parent is not None:
            old_parent["children"].remove(node)
        target["children"].append(node)
        notes.append(f"移動: {names[node['id']]} → {names[target['id']]}")

    # 3. Missing 地方・州 level for overseas cities that hang directly off their country.
    for city, region in REGION_OF_CITY.items():
        node = find(city)
        country = parent_of(node) if node else None
        if country is None or names[country["id"]] not in CONTINENT_OF:
            continue
        country["children"].remove(node)
        child(country, region)["children"].append(node)

    # 4. The emptied containers (海外, 欧州) are no longer in the tree: drop their records.
    in_tree = set(tree_paths(data))
    for loc in [loc for loc in data["locations"] if loc["id"] not in in_tree]:
        data["locations"].remove(loc)
        notes.append(f"削除: {loc['name']}")

    refresh_paths(data)
    return notes


def tree_paths(data):
    """location id -> list of names from the continent down to that node."""
    names = {loc["id"]: loc["name"] for loc in data["locations"]}
    paths = {}

    def walk(node, path):
        for c in node.get("children", []):
            paths[c["id"]] = path + [names[c["id"]]]
            walk(c, paths[c["id"]])
    walk(data["locationTree"], [])
    return paths


# Bridge node for a facility whose 町字 (slot 5) is unknown, named after its 市区町村: 港区（町字不明）.
NO_DISTRICT = "（町字不明）"


def formatted_link(historical_name, path):
    """江戸芝中門前町 = 東京都港区芝大門: the modern side runs from 都道府県・主要都市 to 町名 (levels 4-6);
    abroad it starts at the country (ドイツ・バイエルン州・ミュンヘン・シュヴァービング). Bridge nodes are left out."""
    path = [name for name in path if not name.endswith(NO_DISTRICT)]
    if len(path) > 1 and path[1] == "日本":
        return f"{historical_name} = {''.join(path[3:6])}"
    return f"{historical_name} = {'・'.join(path[1:6])}"


def refresh_paths(data):
    """Keep modernPath / formattedLink in step with where each node now sits in the tree."""
    paths = tree_paths(data)
    for loc in data["locations"]:
        if "modernPath" in loc and loc["id"] in paths:
            loc["modernPath"] = paths[loc["id"]]
        if loc.get("historicalName") and loc["id"] in paths:
            loc["formattedLink"] = formatted_link(loc["historicalName"], paths[loc["id"]])


if __name__ == "__main__":
    from storyline_editor_server import BASE, data_version, save_dataset

    raw = BASE.read_bytes()
    data = json.loads(raw)
    notes = migrate(data)
    if not notes:
        print("移行済みです（変更なし）。")
        sys.exit(0)
    print("\n".join(notes))
    errors = save_dataset(data, data_version(raw))
    if errors:
        print("保存できませんでした:\n  " + "\n  ".join(errors), file=sys.stderr)
        sys.exit(1)
    print(f"保存しました: {BASE}")
