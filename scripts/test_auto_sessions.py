import copy
import json
import os
from pathlib import Path

import article_import
import auto_sessions
import migrate_continents
from auto_sessions import attach_place, parse_date, wiki_url
from storyline_editor_server import validate


base = json.loads((Path(__file__).resolve().parents[1] / "dataset" / "bungo_relationships.json").read_text(encoding="utf-8"))
migrate_continents.migrate(base)  # tests run on the continent-rooted tree whether or not the saved file is migrated yet
names = lambda data: {loc["id"]: loc["name"] for loc in data["locations"]}

assert wiki_url("尾崎紅葉 / Ozaki Koyo") == "https://ja.wikipedia.org/wiki/%E5%B0%BE%E5%B4%8E%E7%B4%85%E8%91%89"
assert parse_date("1885") == 1885.0 and parse_date("1885-05") == round(1885 + 4 / 12, 5) and parse_date("1885-13") is None

# Existing branch is reused; a facility under it is created once.
data = copy.deepcopy(base)
shiba = attach_place(data, ["東京都", "港区", "芝大門", "梅泉堂"], "江戸芝中門前町")
assert attach_place(data, ["東京都", "港区", "芝大門", "梅泉堂"]) == shiba
leaf = next(loc for loc in data["locations"] if loc["id"] == shiba)
assert leaf["formattedLink"] == "江戸芝中門前町 = 東京都港区芝大門"
assert leaf["modernPath"] == ["アジア", "日本", "関東地方", "東京都", "港区", "芝大門", "梅泉堂"]
assert len(data["locations"]) == len(base["locations"]) + 1
# Existing ward, new town; "東京" is normalized to the prefecture.
yokodera = attach_place(data, ["東京", "新宿区", "横寺町"], "牛込区横寺町")
assert names(data)[yokodera] == "横寺町"
# New prefecture gets its region; new region is created under 日本.
sendai = attach_place(data, ["宮城県", "仙台市"])
# Overseas reuses intermediate nodes (欧州) found anywhere under 海外.
assert attach_place(data, ["イギリス", "ロンドン"]) == next(i for i, n in names(base).items() if n == "ロンドン")
# null levels from the LLM are dropped, never turned into "None" nodes.
assert names(data)[attach_place(data, ["栃木県", None, "null", "塩原"])] == "塩原"
assert "None" not in str(names(data).values())
# Continent-first paths, and the short forms older prompts or pasted JSON use.
cp = lambda path: auto_sessions.canonical_path(data, path)
assert cp(["東京", "港区"]) == ["アジア", "日本", "関東地方", "東京都", "港区"]
assert cp(["日本", "栃木県", "那須塩原市"]) == ["アジア", "日本", "関東地方", "栃木県", "那須塩原市"]
assert cp(["北海道", "札幌市"]) == ["アジア", "日本", "北海道地方", "北海道", "札幌市"]
assert cp(["イギリス", "ロンドン"]) == ["ヨーロッパ", "イギリス", "イングランド", "ロンドン"]  # state bridged
# 7 slots: a skipped tier is filled from the place's known branch; a facility never lands in 市区町村.
tokyo_univ = ["アジア", "日本", "関東地方", "東京都", "文京区", "本郷", "東京大学"]
assert cp(["東京都", "東京大学"]) == tokyo_univ and cp(["日本", "東京大学"]) == tokyo_univ
assert cp(["島根県", "松江市"]) == ["アジア", "日本", "中国地方", "島根県", "松江市"]
assert cp(["大阪府", "大阪市", "中央区", "北浜", "適塾"]) == ["アジア", "日本", "近畿地方", "大阪府", "大阪市中央区", "北浜", "適塾"]
for bad in (["東京都", "未知の私塾"], ["日本", "未知の私塾"]):
    try:
        cp(bad)
    except ValueError as error:
        assert "未知の私塾" in str(error)
    else:
        raise AssertionError(f"{bad} must not be filed with a skipped tier")
try:
    cp(["ナゾ国", "ナゾ市"])
except ValueError:
    pass
else:
    raise AssertionError("a country without a known continent must be rejected")
# Overseas study, 6 levels deep: reuses ドイツ > バイエルン州 > ミュンヘン and links the old name country-first.
munich = attach_place(data, ["ヨーロッパ", "ドイツ", "バイエルン州", "ミュンヘン", "シュヴァービング", "ミュンヘン大学 衛生学研究所"], "ミュンヘン大学衛生学研究所")
paths = migrate_continents.tree_paths(data)
assert paths[munich] == ["ヨーロッパ", "ドイツ", "バイエルン州", "ミュンヘン", "シュヴァービング", "シュヴァービング（町字不明）", "ミュンヘン大学 衛生学研究所"]
assert next(l for l in data["locations"] if l["id"] == munich)["formattedLink"] == "ミュンヘン大学衛生学研究所 = ドイツ・バイエルン州・ミュンヘン・シュヴァービング・ミュンヘン大学 衛生学研究所"
# A name already used elsewhere is disambiguated, not duplicated.
kyoto = attach_place(data, ["大阪府", "大阪市", "京都"])
assert names(data)[kyoto] == "京都（大阪市）"

# Work titles are reduced to the plain name.
for raw, plain in [("小説「半日」発表", "半日"), ("史伝「渋江抽斎」連載開始 - 森鴎外 死去", "渋江抽斎"), ("『金色夜叉』連載開始", "金色夜叉"),
                   ("雁", "雁"), ("興津弥五右衛門の遺書 発表", "興津弥五右衛門の遺書"), ("戯曲 仮面", "仮面"),
                   ("翻訳 即興詩人 刊行", "即興詩人"), ("【舞姫】", "舞姫"), ("小説", "小説"), ("連載", "連載"),
                   ("小説神髄", "小説神髄"), ("小説総論", "小説総論"), ("小説：浮雲", "浮雲"), ("訳詩集「於母影」発表", "於母影")]:
    assert auto_sessions.clean_title(raw) == plain, (raw, auto_sessions.clean_title(raw))

# End-to-end with the single Codex CLI call and the article fetch mocked.
reply = {
    "entity": {"name": "尾崎紅葉", "birth": "1868-01-10", "death": "1903-10-30"},
    "sessions": [
        {"category": "residence", "name": "出生", "startDate": "1868-01-10", "endDate": "1890", "modernPath": ["東京都", "港区", "芝大門"], "historicalName": "江戸芝中門前町"},
        {"category": "residence", "name": "転居", "startDate": "1890", "endDate": None, "modernPath": ["東京都", "新宿区", "横寺町"], "historicalName": "牛込区横寺町"},
        {"category": "education", "name": "帝国大学 中退", "startDate": "1888", "endDate": "1890", "modernPath": ["東京都", "文京区", "本郷", "東京大学"], "historicalName": "帝国大学"},
        {"category": "travel_retreat", "name": "塩原療養", "startDate": "1899-06", "endDate": "1899-06", "modernPath": ["栃木県", "那須塩原市", "塩原"], "description": "6月に塩原"},
        {"category": "bogus", "name": "x", "startDate": "1890", "endDate": "1891", "modernPath": ["東京都"]},
        {"category": "employment", "name": "no path", "startDate": "1890"},
    ],
    "events": [
        {"id": "event_work_konjiki_yasha", "type": "work", "title": "『金色夜叉』連載開始", "date": "1897-01", "description": "読売新聞にて連載開始"},
        {"id": "event_work_konjiki_yasha", "type": "publication", "title": "『金色夜叉』前編刊行", "date": "1898"},
        {"id": "bad date", "type": "work", "title": "x", "date": "unknown"},
        {"type": "odd", "title": "『夏小袖』", "date": "1892-09"},
    ],
}
calls = []
auto_sessions.call_codex_cli = lambda prompt: (calls.append(prompt), copy.deepcopy(reply))[1]
auto_sessions.fetch_article = lambda url: ("尾崎紅葉", "https://ja.wikipedia.org/wiki/尾崎紅葉", ["江戸芝中門前町（現・東京都港区芝大門）に生まれる"])
data = copy.deepcopy(base)
koyo = next(p for p in data["characters"] if p["name"] == "尾崎紅葉")
manual_other = [e for e in data["events"] if e["character"] != koyo["id"]]
events = list(auto_sessions.run("尾崎紅葉 / Ozaki Koyo", data))
assert len(calls) == 1 and "現・東京都港区芝大門" in calls[0]  # one Codex call, grounded in the article text
assert [e.get("step") for e in events[:-1]] == ["fetch", "fetch", "extract", "extract", "tree", "tree"]
assert events[-1]["result"]["personId"] == koyo["id"]
mine = [s for s in data["sessions"] if koyo["id"] in s["members"]]
assert sorted(s["category"] for s in mine) == ["education", "residence", "residence", "travel_retreat"]
travel = next(s for s in mine if s["category"] == "travel_retreat")
assert (travel["startYear"], travel["endYear"]) == (parse_date("1899-06"), parse_date("1899-07")) and "6月に塩原" in travel["dateNote"]
assert max(s["endYear"] for s in mine if s["category"] == "residence") == koyo["deathYear"]
assert any(s["category"] == "education" and s["startYear"] < 1890 for s in mine)  # concurrent with residence
assert next(l for l in data["locations"] if l["name"] == "横寺町")["formattedLink"].endswith(" = 東京都新宿区横寺町")
works = [e for e in data["events"] if e["character"] == koyo["id"]]
assert [(e["id"], e["type"], e["title"]) for e in works] == [
    ("event_work_konjiki_yasha", "work", "金色夜叉"),
    ("event_work_konjiki_yasha_2", "publication", "金色夜叉"),
    (f"event_{koyo['id']}_2", "work", "夏小袖"),
]
assert works[0]["year"] == parse_date("1897-01")
# The stripped label survives in the description, so nothing is lost.
assert works[0]["description"] == "『金色夜叉』連載開始。読売新聞にて連載開始" and works[1]["description"] == "『金色夜叉』前編刊行"
assert "description" not in works[2]  # only brackets were removed: nothing worth keeping
assert [e for e in data["events"] if e["character"] != koyo["id"]] == manual_other  # other people's works untouched
assert not any(s["members"] == [] for s in data["sessions"])
assert validate(data) == [], validate(data)
bad = copy.deepcopy(data); bad["events"][-1]["id"] = bad["events"][-2]["id"]
assert any("ID" in e for e in validate(bad))

# Fallback chain: Codex CLI fails (quota) -> Claude Code CLI answers.
def quota(prompt):
    raise ValueError("codex: You exceeded your current quota")
auto_sessions.call_codex_cli = quota
auto_sessions.call_claude_cli = lambda prompt: copy.deepcopy(reply)
events = list(auto_sessions.run("尾崎紅葉", copy.deepcopy(base)))
assert events[3]["detail"].startswith("Claude Code CLI:") and "result" in events[-1]

# Both fail -> a hand-off carrying the full prompt (system + article), no error.
def no_cli(prompt):
    raise ValueError("claude コマンドが見つかりません。")
auto_sessions.call_claude_cli = no_cli
events = list(auto_sessions.run("尾崎紅葉", copy.deepcopy(base)))
handoff = events[-1]["handoff"]
assert "quota" in handoff["reason"] and "claude" in handoff["reason"]
assert handoff["prompt"].startswith(auto_sessions.SYSTEM) and "現・東京都港区芝大門" in handoff["prompt"]
assert (handoff["name"], handoff["url"]) == ("尾崎紅葉", "https://ja.wikipedia.org/wiki/尾崎紅葉")

# The pasted JSON goes through the same apply step.
data = copy.deepcopy(base)
person_id, summary = auto_sessions.apply_extraction(data, auto_sessions.parse_json_text("```json\n" + json.dumps(reply, ensure_ascii=False) + "\n```"), handoff["name"], handoff["url"])
assert person_id == koyo["id"] and "セッション 4件" in summary
try:
    auto_sessions.apply_extraction(copy.deepcopy(base), {"sessions": []}, "尾崎紅葉", "u")
except ValueError:
    pass
else:
    raise AssertionError("empty JSON must be rejected")

# AUTO_SESSIONS_LLM=claude skips Codex entirely; Gemini is never called.
os.environ["AUTO_SESSIONS_LLM"] = "claude"
auto_sessions.call_codex_cli = lambda prompt: (_ for _ in ()).throw(AssertionError("Codex must not be called"))
article_import.call_gemini_json = lambda system, prompt: (_ for _ in ()).throw(AssertionError("Gemini must not be called"))
auto_sessions.call_claude_cli = lambda prompt: copy.deepcopy(reply)
assert auto_sessions.extract("p")[1] == "Claude Code CLI"
del os.environ["AUTO_SESSIONS_LLM"]

# Python twin of the editor's prepareTimeIndices(): indices valid, labels widened for a new early person.
data["characters"].append({"id": 99, "name": "x", "birthYear": 1801, "deathYear": 1820})
data["sessions"].append({"id": 999, "location": data["sessions"][0]["location"], "members": [99], "start": 0, "end": 1, "startYear": 1801, "endYear": 1820})
auto_sessions.prepare_time_indices(data)
assert float(data["timeLabels"][0]) <= 1801 and validate(data) == [], validate(data)

# Re-sync an existing person: pinned id wins even when the article title differs from the stored name.
data = copy.deepcopy(base)
koyo = next(p for p in data["characters"] if p["name"] == "尾崎紅葉")
koyo_before = {k: v for k, v in koyo.items() if k != "wikipediaUrl"}
first = copy.deepcopy(reply)
first["sessions"].append({"category": "travel_retreat", "name": "旧い旅", "startDate": "1895-08", "endDate": "1895-09",
                          "modernPath": ["アジア", "テスト国", "テスト市", "テスト温泉"]})
pid, summary = auto_sessions.apply_extraction(data, first, "尾崎紅葉", "https://ja.wikipedia.org/wiki/尾崎紅葉")
assert pid == koyo["id"] and summary.startswith("既存の人物を更新") and koyo["wikipediaUrl"].endswith("尾崎紅葉")
assert {"テスト温泉", "テスト市", "テスト国"} <= {l["name"] for l in data["locations"]}
# Second run (new URL, different title) drops the trip: its place branch is pruned up to the continent, which stays.
new_url = "https://ja.wikipedia.org/wiki/%E5%B0%BE%E5%B4%8E%E5%BE%B3%E5%A4%AA%E9%83%8E"
pid, summary = auto_sessions.apply_extraction(data, copy.deepcopy(reply), "尾崎徳太郎", new_url, person_id=koyo["id"])
assert pid == koyo["id"] and {k: v for k, v in koyo.items() if k != "wikipediaUrl"} == koyo_before  # id, name, dates, color kept
assert koyo["wikipediaUrl"] == new_url and "3件削除" in summary, summary
assert not {"テスト温泉", "テスト市", "テスト国"} & {l["name"] for l in data["locations"]}
assert {"アジア", "日本", "芝大門"} <= {l["name"] for l in data["locations"]} and validate(data) == [], validate(data)
assert not any(p["name"] == "尾崎徳太郎" for p in data["characters"])
# Without a pinned id, the stored URL finds the person despite the different title.
assert auto_sessions.find_person(data, "別名", new_url)["id"] == koyo["id"]
assert auto_sessions.find_person(data, "別名", "https://ja.wikipedia.org/wiki/尾崎徳太郎")["id"] == koyo["id"]  # decoded form matches too
try:
    auto_sessions.find_person(data, "x", "u", person_id=12345)
except ValueError:
    pass
else:
    raise AssertionError("unknown person id must be rejected")
bad = copy.deepcopy(data); next(p for p in bad["characters"] if p["id"] == koyo["id"])["wikipediaUrl"] = "javascript:alert(1)"
assert any("https://" in e for e in validate(bad))

# Migration from the old 日本 / 海外 roots (a small old-format tree).
old = {"locations": [{"id": i, "name": n} for i, n in enumerate(["日本", "海外", "関東地方", "東京都", "欧州", "イギリス", "ロンドン", "北米・欧州", "米欧旅行", "アメリカ", "中国"])],
       "locationTree": {"id": "root", "children": [
           {"id": 0, "children": [{"id": 2, "children": [{"id": 3, "children": []}]}]},
           {"id": 1, "children": [{"id": 4, "children": [{"id": 5, "children": [{"id": 6, "children": []}]}, {"id": 7, "children": [{"id": 8, "children": []}]}, {"id": 9, "children": []}]},
                                  {"id": 10, "children": []}]}]},
       "sessions": [{"location": 6, "members": [0]}, {"location": 3, "members": [0]}, {"location": 9, "members": [0]}], "events": []}
notes = migrate_continents.migrate(old)
paths = {tuple(p) for p in migrate_continents.tree_paths(old).values()}
assert ("アジア", "日本", "関東地方", "東京都") in paths and ("ヨーロッパ", "イギリス", "イングランド", "ロンドン") in paths
assert ("北アメリカ", "アメリカ") in paths and ("アジア", "中国") in paths
assert not {"海外", "欧州", "北米・欧州", "米欧旅行"} & {l["name"] for l in old["locations"]}  # containers and unused leftovers dropped
assert {s["location"] for s in old["sessions"]} <= {l["id"] for l in old["locations"]}  # session ids untouched
assert migrate_continents.migrate(old) == []  # idempotent

print("auto sessions: ok")
