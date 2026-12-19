import copy
import json
from pathlib import Path

import deep_ingest
from storyline_editor_server import validate

base = json.loads((Path(__file__).resolve().parents[1] / "dataset" / "bungo_relationships.json").read_text(encoding="utf-8"))

# html_text keeps headings, table cells and the chronology, and drops reference sections.
text = deep_ingest.html_text('<h2 id="a">生涯</h2><p>明治元年<sup>[1]</sup>に養子。</p><table><tr><td>1896年</td><td>熊本</td></tr></table>'
                             '<h2>脚注</h2><p>出典の本</p><h2>略年譜</h2><ul><li>1900年 渡英</li></ul>')
assert text.splitlines() == ["【生涯】", "明治元年に養子。", "1896年 | 熊本", "【略年譜】", "1900年 渡英"], text

# Pass 1 (verbatim) and pass 2 (place resolution) replies for a fictional person.
pass1 = {"entity": {"name": "試験太郎", "birth": "慶応3年1月5日（1867年2月9日）", "death": "1916年12月9日"},
         "stays": [
             {"category": "residence", "subtype": "生家", "name": "生家", "start": "慶応3年1月5日", "end": None, "place": "牛込馬場下横町", "source": "S1", "quote": "生まれる"},
             {"category": "residence", "subtype": "里子", "name": "里子先", "start": "1867年2月15日頃", "end": "1867年5月頃", "place": "四谷", "source": "S1", "quote": "里子"},
             {"category": "residence", "subtype": "養家", "name": "養家", "start": "明治元年11月1日", "end": None, "place": "内藤新宿北町裏16番地", "source": "S2", "quote": "養子"},
             {"category": "education", "subtype": "通学", "name": "戸田学校", "start": "1874年4月", "end": "1876年4月", "place": "浅草松清町", "source": "S1"},
             {"category": "travel_retreat", "subtype": "航路", "name": "プロイセン号", "start": "1900年9月8日", "end": "1900年10月28日", "place": "横浜港〜ジェノヴァ", "source": "S1"},
             {"category": "residence", "subtype": "自宅", "name": "読めない", "start": "不明", "end": None, "place": "?", "source": "S1"}],
         "events": [{"type": "work", "title": "試作", "date": "明治38年1月", "description": "発表"}]}
calls = []


def fake_llm(prompt, system):
    calls.append((prompt, system))
    if system == deep_ingest.PASS1_SYSTEM:
        return copy.deepcopy(pass1), "fake"
    asked = [json.loads(line) for line in prompt.splitlines() if line.startswith('{"i"')]
    paths = {"生家": ["アジア", "日本", "東京都", "新宿区", "喜久井町", "生家"], "里子先": ["アジア", "日本", "東京都", "新宿区", "四谷", "里子先"],
             "養家": ["アジア", "日本", "東京都", "新宿区", "新宿", "養家"], "戸田学校": ["アジア", "日本", "東京都", "台東区", "西浅草", "戸田学校"]}
    return {"places": [{"i": a["i"], "historicalAddress": "大日本帝国 東京府 " + a["place"], "modernAddress": "東京都" + a["name"],
                        "modernPath": paths.get(a["name"], []), "confidence": 0.7} for a in asked]}, "fake"


deep_ingest.collect_sources = lambda query, extra=(): ("試験太郎", [{"id": "S1", "title": "試験太郎", "url": "https://ja.wikipedia.org/wiki/試験太郎", "text": "…"},
                                                                {"id": "S2", "title": "試験太郎の妻", "url": "https://ja.wikipedia.org/wiki/試験太郎の妻", "text": "…"}])
deep_ingest.geocode = lambda address, domestic, cache, prefecture=None: {"lat": 35.7, "lon": 139.7, "label": address, "source": "test"}
deep_ingest.GEOCODE_CACHE = Path("/dev/null")
data = copy.deepcopy(base)
events = list(deep_ingest.run("試験太郎", data, llm=fake_llm))
result = events[-1]["result"]
assert [e["step"] for e in events[:-1] if e["status"] == "done"] == ["fetch", "extract", "resolve", "tree"]
assert calls[0][1] == deep_ingest.PASS1_SYSTEM and "表記のまま" in calls[0][0] and calls[1][1] == deep_ingest.PASS2_SYSTEM
pid = result["personId"]
sessions = sorted((s for s in data["sessions"] if pid in s["members"]), key=lambda s: s["startYear"])
names = {l["id"]: l["name"] for l in data["locations"]}
homes = [s for s in sessions if s["category"] == "residence"]
# 里子 inside the open-ended 生家 splits it: 生家 -> 里子先 -> 生家 (again) -> 養家, contiguous.
assert [names[s["location"]] for s in homes] == ["生家", "里子先", "生家", "養家"], [names[s["location"]] for s in homes]
assert all(abs(a["endYear"] - b["startYear"]) < 1e-6 for a, b in zip(homes, homes[1:]))
yoka = homes[3]
# 明治元年11月1日 is 1868-12-14 (天保暦), not 1868-11-01; the text, precision, calendar and provenance are kept.
assert (yoka["startDate"], yoka["startPrecision"], yoka["calendar"]) == ("1868-12-14", "day", "tenpo")
assert yoka["dateText"]["start"] == "明治元年11月1日" and yoka["sources"][0]["url"].endswith("試験太郎の妻")
assert yoka["historicalAddress"] == "大日本帝国 東京府 内藤新宿北町裏16番地" and yoka["geo"]["lat"] == 35.7 and yoka["placeText"] == "内藤新宿北町裏16番地"
satogo = homes[1]
assert satogo["estimated"] and satogo["startPrecision"] == "day" and satogo["subtype"] == "里子"
school = next(s for s in sessions if s["category"] == "education")
assert (school["startDate"], school["startPrecision"], school["endDate"]) == ("1874-04", "month", "1876-04")
# The at-sea voyage has no land path and the undated stay no start: both reported, not filed somewhere wrong.
assert not any(names[s["location"]] == "プロイセン号" for s in sessions)
assert any("読めない" in w for w in result["warnings"])
assert "https://ja.wikipedia.org/wiki/試験太郎の妻" in data["sources"]
deep_ingest.auto_sessions.prepare_time_indices(data)
assert validate(data) == [], validate(data)
print("deep ingest: ok")
