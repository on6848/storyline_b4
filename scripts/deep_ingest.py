"""One-click high-precision ingestion: several sources -> two LLM passes -> deterministic normalisation.

    sources   the whole ja.wikipedia biography (略年譜 and every 生涯 subsection, tables included), the articles it
              links about the person's homes (…旧居, …記念館, …庵, 夏目漱石の妻 …) and any extra URLs / text files
    pass 1    the LLM copies each stay *verbatim*: date text as written (和暦・旧暦・頃 included), place as written
    dates     wareki.parse: 和暦/天保暦 -> Gregorian, precision, estimated, bounds (no LLM date math)
    pass 2    the LLM maps each written place, as of its date, to the administrative name of the time,
              a modern address and the 7-slot modernPath
    geocode   国土地理院 (Japan) / Nominatim (abroad) -> lat/lon, cached in dataset/geocode_cache.json
    validate  residences are one physical home at a time (overlaps split), gaps reported
    build     auto_sessions.apply_extraction with the metadata per session

Used by the editor's 高精度 mode (/api/autogen with "deep": true) and auto_sessions_cli.py --deep.
"""

import json
import re
import threading
import time
from html import unescape
from pathlib import Path
from urllib.parse import quote, unquote, urlencode, urlsplit

import auto_sessions
import wareki
from article_import import read_url, USER_AGENT

ROOT = Path(__file__).resolve().parents[1]
GEOCODE_CACHE = ROOT / "dataset" / "geocode_cache.json"
MAIN_CHARS, LINKED_CHARS, MAX_LINKED = 120_000, 20_000, 6
GEOCODE_LOCK = threading.Lock()  # batch runs share the cache file and Nominatim's 1 request/second
# Sections that never say where the person was.
SKIP_SECTION = re.compile(r"作品|映像化|演じた|描いた|切手|脚注|注釈|出典|参考文献|外部リンク|オンライン|全集|栄典|評価|表記|造語|漢詩|関連項目|月が綺麗|ゲーム|ドラマ|マンガ")
# Linked articles about a home, a memorial or the family: where the per-house detail lives.
RELATED = re.compile(r"旧居|旧宅|邸跡|住居跡|生家|生誕地|記念館|山房|庵$|年譜")
SUBTYPES = "生家・実家・養家・里子・下宿・借家・寄宿舎・仮寓・自宅・終の棲家 / 通学・聴講・研究 / 勤務・嘱託 / 旅行・航路・入院・静養・湯治・滞在"
PASS1_SYSTEM = (
    "あなたは歴史上の人物の年譜を史料から起こす熟練の史料編纂者です。与えられた資料だけを根拠にし、"
    "日付と地名は資料の表記のまま書き写します（変換・現代化・推測で補わない）。出力は有効なJSONのみ。"
)
PASS2_SYSTEM = (
    "あなたは日本と世界の歴史地理（旧国郡・府県・区・番組制・旧町名と現在の住居表示の対応）に精通した地名比定の専門家です。"
    "一般知識を使ってよいが、分からない番地や町名は創作せず、分かる階層で止めます。出力は有効なJSONのみ。"
)


class DeepError(ValueError):
    pass


# --- sources ------------------------------------------------------------------------------------------

def html_text(html):
    """Readable text of an article: headings kept as 【…】 lines, table cells joined with ' | ', skipped sections dropped."""
    html = re.sub(r"(?is)<(script|style|sup)\b.*?</\1>", "", html)
    html = re.sub(r"(?is)<h[2-4][^>]*>(.*?)</h[2-4]>", lambda m: "\n§§" + re.sub(r"<[^>]+>", "", m.group(1)).strip() + "\n", html)
    html = re.sub(r"(?i)</t[dh]>", " | ", html)
    html = re.sub(r"(?i)<br\s*/?>|</(p|li|tr|dd|dt|div|h\d)>", "\n", html)
    text = unescape(re.sub(r"<[^>]+>", "", html))
    out, skip = [], False
    for line in text.splitlines():
        line = re.sub(r"[ \t　]+", " ", line).strip(" |")
        if line.startswith("§§"):
            heading = line[2:].replace("[編集]", "").strip()
            skip = bool(SKIP_SECTION.search(heading))
            line = f"【{heading}】"
        if line and not skip:
            out.append(line)
    return "\n".join(out)


def wiki_page(title):
    """(title, canonical url, html, linked article titles) via the MediaWiki parse API."""
    api = "https://ja.wikipedia.org/w/api.php?" + urlencode(
        {"action": "parse", "page": title, "prop": "text|links", "format": "json", "formatversion": 2, "redirects": 1})
    page = json.loads(read_url(api))
    if "error" in page:
        raise DeepError(page["error"].get("info", f"{title}: 記事を取得できません。"))
    page = page["parse"]
    links = [l["title"] for l in page.get("links", []) if l.get("ns") == 0 and l.get("exists")]
    return page["title"], "https://ja.wikipedia.org/wiki/" + quote(page["title"].replace(" ", "_")), page["text"], links


def wiki_title(url):
    parts = urlsplit(url)
    return unquote(parts.path.removeprefix("/wiki/")).replace("_", " ") if parts.hostname == "ja.wikipedia.org" and parts.path.startswith("/wiki/") else None


def collect_sources(query, extra=()):
    """[{id, title, url, text}]: the biography first, then linked home/family articles, then extra URLs or local files."""
    title = wiki_title(auto_sessions.wiki_url(query))
    title, url, html, links = wiki_page(title)
    name = re.sub(r"\s*[(（].*[)）]$", "", title)
    sources = [{"title": title, "url": url, "text": html_text(html)[:MAIN_CHARS]}]
    related = [t for t in links if RELATED.search(t) or t.startswith(name + "の")][:MAX_LINKED]
    for linked in related:
        try:
            t, u, h, _ = wiki_page(linked)
        except Exception:  # a missing link must not stop the ingestion
            continue
        sources.append({"title": t, "url": u, "text": html_text(h)[:LINKED_CHARS]})
    for item in extra:
        item = str(item).strip()
        if not item:
            continue
        if item.startswith("https://"):
            if wiki_title(item):
                t, u, h, _ = wiki_page(wiki_title(item))
            else:
                t, u, h = item, item, read_url(item)
            sources.append({"title": t, "url": u, "text": html_text(h)[:MAIN_CHARS]})
        elif Path(item).is_file():
            sources.append({"title": Path(item).name, "url": Path(item).resolve().as_uri(), "text": Path(item).read_text(encoding="utf-8")[:MAIN_CHARS]})
        else:
            raise DeepError(f"資料はhttps://のURLかファイルのパスで指定してください: {item}")
    for i, source in enumerate(sources, 1):
        source["id"] = f"S{i}"
    return name, sources


# --- LLM passes ---------------------------------------------------------------------------------------

def extraction_prompt(name, sources):
    body = "\n\n".join(f"=== {s['id']}: {s['title']} ({s['url']}) ===\n{s['text']}" for s in sources)
    return (
        f"人物: {name}\n\n"
        "下の資料（S1, S2, …）だけを根拠に、この人物が生涯に身を置いた場所を、期間ごとに漏れなく書き出してください。\n"
        "1. stays: 次の category に分けた滞在。期間は重なってよい（居住しながら通学・勤務するなど）。\n"
        "   - residence: 住まい。転居ごと・借家ごと・下宿ごとに別の項目にする（例: 熊本の借家が6軒なら6項目）。出生から死去まで途切れず連続させる。\n"
        "   - education: 通学・入塾・聴講・大学院。 - employment: 勤務・嘱託。 - travel_retreat: 旅行・航路・入院・静養・湯治・一時滞在。\n"
        "   結社・同人・会合は場所ではないので含めない。\n"
        f"   subtype は次から最も近いもの: {SUBTYPES}。\n"
        "2. start / end: 資料の日付表記をそのまま書き写す。元号・旧暦・「頃」「中頃」「上旬」を含め、西暦への換算や月日の推定変換をしない"
        "（例: \"明治元年11月1日\"、\"慶応3年1月5日（1867年2月9日）\"、\"1871年中頃\"）。"
        "資料に日付が無いときだけ前後の記述から年を見積もり \"1873年頃\" のように「頃」を付けて書く。終わりが資料に無ければ null。\n"
        "3. place: 資料の地名表記をそのまま書き写す（例: \"浅草三間町\"、\"内藤新宿北町裏16番地\"、\"85 Priory Road\"）。現在の地名に直さない。"
        "資料に「（現・…）」「（現在の…）」の注記があれば modernNote にそのまま写す（無ければ null）。name は施設名・家の通称（例: \"塩原昌之助邸\"、\"内坪井の借家\"）。\n"
        "4. source は根拠の資料ID、quote は根拠の短い引用（80字以内）。\n"
        "5. entity の birth / death も資料の表記のまま。events は主要作品の発表・刊行（date は表記のまま、title は作品名だけ）。\n\n"
        '出力形式: {"entity": {"name": "…", "birth": "慶応3年1月5日（1867年2月9日）", "death": "…"}, '
        '"stays": [{"category": "residence", "subtype": "養家", "name": "塩原昌之助邸", "start": "明治元年11月1日", "end": null, '
        '"place": "内藤新宿北町裏16番地", "modernNote": null, "source": "S1", "quote": "…"}], '
        '"events": [{"type": "work", "title": "吾輩は猫である", "date": "1905年1月", "description": "ホトトギスに連載開始。"}]}\n\n'
        "資料:\n" + body
    )


def resolution_prompt(name, places):
    rows = "\n".join(json.dumps(p, ensure_ascii=False) for p in places)
    return (
        f"人物: {name}\n\n"
        "次の各行は、この人物の滞在先の資料上の表記と、その時点（asOf, 新暦）です。各行について、"
        "その時点の行政区画での正式な表記と、現在の住所・地理階層を比定してください。\n"
        "- historicalAddress: asOf 時点の表記を国から順に空白区切りで（例: \"大日本帝国 東京府 第四十一番組 浅草三間町\"、"
        "\"大日本帝国 武蔵国 豊島郡 牛込馬場下横町\"、\"英国 ロンドン 85 Priory Road\"）。郡区町村編制・番組制・市制の時期に注意する。\n"
        "- modernAddress: 現在の住所を分かる限り詳しく、ジオコーダーで引ける形で（例: \"東京都新宿区喜久井町1\"、\"熊本県熊本市中央区内坪井町4-22\"、"
        "\"85 Priory Road, West Hampstead, London\"）。範囲や「付近」は付けず代表地点を1つ。\n"
        "- modernPath: 現在の地理階層 [大州, 国, 都道府県・州, 市区町村, 町丁・地区, 施設] "
        "（例: [\"アジア\", \"日本\", \"東京都\", \"新宿区\", \"喜久井町\", \"夏目家生家\"]）。市区町村は区・市・町・村・郡で終わる自治体名。"
        "政令指定都市は「熊本市中央区」のように1要素。外国は国の行政区分（[\"ヨーロッパ\", \"イギリス\", \"イングランド\", \"ロンドン\", \"ウェスト・ハムステッド\", \"ハーバート下宿\"]）。"
        "最後の要素は name（施設・家の名）。\n"
        "- 組織（学校・新聞社・病院）は asOf 時点の所在地にする（移転前後に注意。例: 1907年の東京朝日新聞社は京橋区滝山町）。\n"
        "- 航路・船上など地上の住所が無い行は modernPath を [] にする。\n"
        "- confidence: 比定の確からしさ 0〜1。\n\n"
        '出力形式: {"places": [{"i": 0, "historicalAddress": "…", "modernAddress": "…", "modernPath": […], "confidence": 0.8}]}\n\n'
        + rows
    )


# --- deterministic post-processing --------------------------------------------------------------------

def normalize_stays(stays, sources):
    """Pass-1 stays with parsed dates; stays without a readable start are returned as warnings."""
    by_id = {s["id"]: s for s in sources}
    out, warnings = [], []
    for stay in stays if isinstance(stays, list) else []:
        if not isinstance(stay, dict) or stay.get("category") not in auto_sessions.CATEGORIES:
            continue
        start, end = wareki.parse(stay.get("start")), wareki.parse(stay.get("end"))
        if start is None:
            warnings.append(f"日付を読めない滞在を除外: {stay.get('name')}（{stay.get('start')}）")
            continue
        source = by_id.get(stay.get("source")) or {}
        out.append({**stay, "startParsed": start, "endParsed": end,
                    "sourceRef": {k: v for k, v in (("url", source.get("url")), ("title", source.get("title")), ("quote", str(stay.get("quote") or "")[:200])) if v}})
    out.sort(key=lambda s: s["startParsed"]["decimal"])
    return out, warnings


def chain_residences(stays, death_decimal):
    """One physical home at a time. An open-ended residence runs to the next one and, when that one is a
    temporary stay with its own end (里子, 仮寓), resumes after it; a residence inside another splits the outer one
    around it; a partial overlap ends the earlier one where the later begins."""
    homes = sorted((s for s in stays if s["category"] == "residence"), key=lambda s: s["startParsed"]["decimal"])
    others = [s for s in stays if s["category"] != "residence"]
    for i, home in enumerate(homes):
        if home["endParsed"] is None and i + 1 < len(homes):
            home["endParsed"], home["resumable"] = homes[i + 1]["startParsed"], True
    end_of = lambda s: s["endParsed"]["decimal"] if s["endParsed"] else death_decimal
    result = []
    for home in homes:
        for prev in list(result):
            if prev["startParsed"]["decimal"] < home["startParsed"]["decimal"] < end_of(prev):
                if end_of(home) < end_of(prev):  # contained: the outer home resumes afterwards
                    result.append({**prev, "startParsed": home["endParsed"], "split": True})
                prev["endParsed"] = home["startParsed"]
        result.append(home)
        result.sort(key=lambda s: s["startParsed"]["decimal"])
    for i in range(len(result) - 1, 0, -1):
        prev, temp, following = result[i - 1], result[i], result[i + 1] if i + 1 < len(result) else None
        resume_until = following["startParsed"] if following else None
        if prev.get("resumable") and not temp.get("resumable") and temp["endParsed"] and \
                end_of(temp) < (resume_until["decimal"] if resume_until else death_decimal) - 1 / 365:
            result.insert(i + 1, {**prev, "startParsed": temp["endParsed"], "endParsed": resume_until, "split": True, "resumable": False})
    return sorted(result + others, key=lambda s: s["startParsed"]["decimal"])


def residence_gaps(stays, birth, death):
    """Spans (decimal years) between birth and death covered by no residence, longer than a month."""
    spans = sorted((s["startParsed"]["decimal"], s["endParsed"]["decimal"] if s["endParsed"] else death)
                   for s in stays if s["category"] == "residence")
    gaps, cursor = [], birth
    for a, b in spans:
        if a - cursor > 1 / 12:
            gaps.append((round(cursor, 3), round(a, 3)))
        cursor = max(cursor, b)
    if death - cursor > 1 / 12:
        gaps.append((round(cursor, 3), round(death, 3)))
    return gaps


def load_cache():
    try:
        return json.loads(GEOCODE_CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def geocode(address, domestic, cache, prefecture=None):
    """{"lat", "lon", "label", "source"} or None. 国土地理院 for Japan (checked against the prefecture), Nominatim abroad."""
    query = re.split(r"[〜～（(／/]|付近", str(address or ""))[0].strip()
    if not query:
        return None
    if query not in cache:
        if domestic:
            url = "https://msearch.gsi.go.jp/address-search/AddressSearch?q=" + quote(query)
            hits = json.loads(read_url(url) or "[]")
            cache[query] = {"lon": hits[0]["geometry"]["coordinates"][0], "lat": hits[0]["geometry"]["coordinates"][1],
                            "label": hits[0]["properties"]["title"], "source": "gsi"} if hits else None
        else:
            time.sleep(1)  # Nominatim usage policy: at most 1 request per second
            url = "https://nominatim.openstreetmap.org/search?" + urlencode({"format": "json", "limit": 1, "q": query})
            hits = json.loads(read_url(url) or "[]")
            cache[query] = {"lat": float(hits[0]["lat"]), "lon": float(hits[0]["lon"]), "label": hits[0].get("display_name", "")[:120],
                            "source": "nominatim"} if hits else None
    hit = cache[query]
    if hit and domestic and prefecture and not hit["label"].startswith(prefecture):
        return None  # the geocoder matched a same-named town elsewhere
    return hit


def to_items(stays, places):
    """apply_extraction items: ISO dates for startYear/endYear, everything else as session metadata."""
    items = []
    for stay in stays:
        place = places.get(stay["placeKey"], {})
        start, end = stay["startParsed"], stay["endParsed"]
        meta = {"subtype": stay.get("subtype"), "startPrecision": start["precision"],
                "estimated": bool(start["estimated"] or (end and end["estimated"])),
                "dateText": {"start": start["text"], "end": end["text"] if end else None},
                "dateBounds": {"start": [start["earliest"], start["latest"]], **({"end": [end["earliest"], end["latest"]]} if end else {})},
                "placeText": stay.get("place"), "historicalAddress": place.get("historicalAddress"),
                "modernAddress": place.get("modernAddress"), "geo": place.get("geo"),
                "placeConfidence": place.get("confidence"), "sources": [stay["sourceRef"]] if stay["sourceRef"] else []}
        if end:
            meta["endPrecision"] = end["precision"]
        if "tenpo" in (start["calendar"], end and end["calendar"]):
            meta["calendar"] = "tenpo"
        if stay.get("split"):
            meta["note"] = "内側の居住期間で分割（その後の再開）"
        items.append({"category": stay["category"], "name": stay.get("name") or "", "startDate": start["date"],
                      "endDate": end["date"] if end else None, "modernPath": place.get("modernPath") or [],
                      "historicalName": place.get("historicalAddress") or stay.get("place"), "description": stay.get("quote"),
                      "meta": {k: v for k, v in meta.items() if v not in (None, "", [], {})}})
    return items


def run(query, data, person_id=None, extra_sources=(), llm=auto_sessions.extract):
    """Progress events like auto_sessions.run; the last carries the updated (unsaved) data."""
    yield {"step": "fetch", "status": "active"}
    name, sources = collect_sources(query, extra_sources)
    yield {"step": "fetch", "status": "done", "detail": f"資料 {len(sources)}件: " + "・".join(s["title"] for s in sources)}

    yield {"step": "extract", "status": "active"}
    try:
        extracted, provider = llm(extraction_prompt(name, sources), PASS1_SYSTEM)
    except auto_sessions.HandOff as error:
        raise DeepError(f"高精度モードにはCodex CLIかClaude Code CLIが必要です（{error}）。標準モードなら手動の引き継ぎができます。")
    stays, warnings = normalize_stays(extracted.get("stays"), sources)
    yield {"step": "extract", "status": "done", "detail": f"{provider}: 滞在 {len(stays)}件（原文の日付・地名）"}

    yield {"step": "resolve", "status": "active"}
    entity = extracted.get("entity") if isinstance(extracted.get("entity"), dict) else {}
    birth, death = wareki.parse(entity.get("birth")), wareki.parse(entity.get("death"))
    person = auto_sessions.find_person(data, name, sources[0]["url"], person_id)
    life = (person["birthYear"], person["deathYear"]) if person else (birth and birth["decimal"], death and death["decimal"])
    if None in life:
        raise DeepError("生没年を特定できませんでした。")
    stays = chain_residences(stays, life[1])
    keys = {}
    for stay in stays:
        stay["placeKey"] = keys.setdefault((stay.get("name"), stay.get("place"), stay["startParsed"]["date"][:4]), len(keys))
    asked = [{"i": i, "name": n, "place": p, "modernNote": next((s.get("modernNote") for s in stays if s["placeKey"] == i), None),
              "asOf": next(s["startParsed"]["date"] for s in stays if s["placeKey"] == i)} for (n, p, _), i in keys.items()]
    resolved, _ = llm(resolution_prompt(name, asked), PASS2_SYSTEM)
    places = {p["i"]: p for p in resolved.get("places", []) if isinstance(p, dict) and isinstance(p.get("i"), int)}
    located = 0
    with GEOCODE_LOCK:
        cache = load_cache()
        for place in places.values():
            path = place.get("modernPath") if isinstance(place.get("modernPath"), list) else []
            domestic = path[1:2] == ["日本"]
            try:
                place["geo"] = geocode(place.get("modernAddress"), domestic, cache, path[2] if len(path) > 2 else None)
            except Exception:  # geocoder down: keep the address, no point
                place["geo"] = None
            located += bool(place["geo"])
        GEOCODE_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    gaps = residence_gaps(stays, *life)
    warnings += [f"居住地の空白 {a}〜{b}" for a, b in gaps]
    yield {"step": "resolve", "status": "done", "detail": f"場所 {len(places)}件を比定・座標 {located}件"}

    yield {"step": "tree", "status": "active"}
    events = []
    for event in extracted.get("events") or []:
        parsed = wareki.parse(event.get("date")) if isinstance(event, dict) else None
        if parsed:
            events.append({**event, "date": parsed["date"][:10]})
    result = {"entity": {"name": name, "birth": birth and birth["date"], "death": death and death["date"]},
              "sessions": to_items(stays, places), "events": events}
    result_id, summary = auto_sessions.apply_extraction(data, result, name, sources[0]["url"], person_id)
    for source in sources[1:]:
        if source["url"] not in data["sources"]:
            data["sources"].append(source["url"])
    yield {"step": "tree", "status": "done", "detail": summary + (f"（確認: {' / '.join(warnings[:5])}）" if warnings else "")}
    # The raw replies let the deterministic stages be re-run without the LLM (auto_sessions_cli.py --deep --replay).
    yield {"result": {"data": data, "personId": result_id, "warnings": warnings, "raw": {"pass1": extracted, "pass2": resolved}}}


def replay(raw):
    """An llm stand-in returning saved pass-1 / pass-2 replies."""
    return lambda prompt, system: (raw["pass1"] if system == PASS1_SYSTEM else raw["pass2"], "replay")
