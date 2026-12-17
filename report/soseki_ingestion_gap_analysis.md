# Ingestion gap analysis: 夏目漱石 benchmark

Benchmark: `dataset/benchmark/natsume_soseki_locations.csv` (46 rows, 新暦, day-level dates where known).
Scorer: `python3 scripts/benchmark_soseki.py` (against `dataset/bungo_relationships.json`, person 夏目漱石, 69 sessions).

## 1. Scorecard (current pipeline)

| Metric | Result |
|---|---|
| Rows matched to some overlapping session | 46 / 46 |
| Place agrees to 町字 or 施設 | **19** / 46 |
| Place agrees only to 市区町村 | 18 |
| Place agrees only to 都道府県 / 国 | 9 (London lodgings, both voyages, 1903 帰国 stay) |
| Category agrees | 45 / 46 |
| Start **and** end within 7 / 31 / 365 days | **2** / 15 / 25 |
| Median start error | 61 days |
| GT rows with day-precision start / matched sessions stored at day precision | 37 / **5** |

Coverage is fine; resolution isn't. Every period is found at some level, but in 27 of 46 rows the place stops at the city or above, and only 2 rows have both dates within a week.

## 2. Pipeline as it runs today

```
Wikipedia article ─► auto_sessions.build_prompt ─► codex exec / claude -p (one call)
   ─► {"sessions":[{category, startDate, endDate, modernPath[7], historicalName}], "events":[...]}
   ─► build_sessions: parse_date → decimal year float; attach_place → name-unique tree node
   ─► bungo_relationships.json ─► build_bungo_granularity (views; overlaps → branch characters)
```

## 3. Gaps, with evidence and root cause

### G1. Single source; residence detail can't exceed it *(largest recall loss)*
- **Evidence:** Kumamoto has 7 residences (菅虎雄邸, 光琳寺, 合羽町, 大江村, 井川淵, 内坪井, 北千反畑) in the benchmark. The dataset has **one** session, `熊本県 > 熊本市`, 1896-04 → 1900-09, so start errors run up to −1469 days. London has 4 lodgings; the dataset has `イングランド > 大ロンドン`. 愛恵社 and 伊豆橋 are missing.
- **Root cause:** the only input is the ja.wikipedia article ([auto_sessions.py:492](../scripts/auto_sessions.py#L492)), and the prompt correctly forbids residences beyond the text ([auto_sessions.py:97](../scripts/auto_sessions.py#L97)). The article doesn't list these houses. A prompt change can't fix this; it needs more sources (年譜, 記念館 pages, 全集 年譜).

### G2. Lunar calendar (旧暦) dates are converted naively or discarded
- **Evidence:** the adoption on 明治元年11月1日 is 1868-12-14 Gregorian. The dataset stores 1868.833 (1868-11), **43 days early**. Every pre-1873 date carries this risk.
- **Root cause:** the prompt says only 「元号は西暦に変換」 ([auto_sessions.py:83](../scripts/auto_sessions.py#L83)), so the LLM does year arithmetic and keeps the lunar month. The regex path detects 「〜年までは旧暦」 and **drops month and day** ([article_import.py:274](../scripts/article_import.py#L274)). `ERA_BASE` has no 慶応 or earlier eras ([article_import.py:36](../scripts/article_import.py#L36)). Nothing stores the original calendar text, so the error can't be audited later.

### G3. Date precision and uncertainty are lost
- **Evidence:** 37 benchmark starts are day-precise; 5 stored sessions are. "1867-02-15頃", "1871年中頃" and "1873年頃" have no representation.
- **Root cause:** a session is two floats (`startYear`/`endYear`). The prompt asks for `"estimated": true` ([auto_sessions.py:84](../scripts/auto_sessions.py#L84)), but `build_sessions` never copies it ([auto_sessions.py:354](../scripts/auto_sessions.py#L354)). `parse_date` accepts only `YYYY[-MM[-DD]]` ([auto_sessions.py:62](../scripts/auto_sessions.py#L62)). Precision is later *guessed back* from the float's fraction ([dates.js:6](../scripts/dates.js#L6)). No earliest/latest bounds exist.

### G4. Historical place names are per location and set once
- **Evidence:** the 喜久井町 node carries 「江戸牛込馬場下横町」 for every session, including 1876–1895, when the address was 東京府牛込区喜久井町. The benchmark itself records a mid-period change (「1868年7月以降は東京府…」).
- **Root cause:** `historicalName` lives on the location and is written only if absent ([auto_sessions.py:319](../scripts/auto_sessions.py#L319)). The first extraction wins forever. Administrative hierarchy (国/郡/番組/区) is a free-text string, and nothing records when a name was valid.

### G5. Organisations are placed at their modern site (anachronism)
- **Evidence:** 東京朝日新聞社 (1907–1916) is filed at `中央区 > 築地`, its post-1980 site; in 1907 it was at 京橋区滝山町. 大学予備門 is filed at 本郷 for 1884; the school moved there in 1889.
- **Root cause:** the prompt tells the model to fill organisation addresses from general knowledge ([auto_sessions.py:98](../scripts/auto_sessions.py#L98)) without saying *as of when*. Places are unique **by name** ([auto_sessions.py:303](../scripts/auto_sessions.py#L303)), so one 「東京朝日新聞社」 node can't be at two sites in two eras.

### G6. Category taxonomy is too coarse, and mixes kinds
- **Evidence:** 生家/里子/実家/養家/下宿/借家/仮寓/入院/静養/終の棲家 all collapse into 4 buckets. Societies (木曜会, 十人会, 松風会, 紫溟吟社) are forced into `employment`.
- **Root cause:** `CATEGORIES` has 4 keys ([auto_sessions.py:19](../scripts/auto_sessions.py#L19)), and items outside them are silently dropped ([auto_sessions.py:335](../scripts/auto_sessions.py#L335)).

### G7. Travel in transit can't be represented
- **Evidence:** both voyages (1900-09 → 10-28 outbound, 1902-12 → 1903-01 return) match unrelated sessions (パリ万国博覧会, ロンドン).
- **Root cause:** `canonical_path` needs a continent and country ([auto_sessions.py:269](../scripts/auto_sessions.py#L269), [:274](../scripts/auto_sessions.py#L274)). An at-sea leg with an origin and a destination has no path.

### G8. Provenance is free text, one URL per person
- **Root cause:** `dateNote` concatenates category, name, quote and the article URL ([auto_sessions.py:353](../scripts/auto_sessions.py#L353)). There are no per-field sources, no source type (日記・書簡・官報・年譜) and no confidence. `locationEvidence` (regex path only) has confidence but isn't linked to sessions.

### G9. Concurrency is allowed but unconstrained
- **Evidence:** three `residence` sessions all start at birth (1867.107) and overlap each other.
- **Root cause:** overlap is allowed across categories, which is correct, but nothing checks that same-category residences don't overlap. The views then resolve overlaps heuristically: the shortest residence wins ([build_bungo_granularity.py:199](../scripts/build_bungo_granularity.py#L199)).

### G10. No coordinates
Locations have no lat/lon, so modern-address ↔ point ↔ historical-district mapping isn't checkable, and same-named places can only be told apart by tree position.

## 4. The benchmark itself needs a pass (verify before using as a strict gate)
A few rows conflict with standard chronologies. Check them against primary sources before treating them as ground truth:

| Row | Benchmark says | Commonly given |
|---|---|---|
| 1910-06-18, 1910-10-11 | 長善館医院 | 長与胃腸病院 (内幸町); the pipeline has this name |
| 1900-09-08 | 客船「若狭丸」 to London | Sailed on the NDL steamer プロイセン号 to Genoa, then overland via Paris |
| 1902-12-05 | 「プロビデンス号」 | Usually given as 博多丸 |
| 1883-09-11 | 大学予備門 at 向ヶ岡弥生町 | Was at 神田一ツ橋 until the 1889 move to 本郷 |
| 1907-04-01 | 東京朝日 at 有楽町 | 京橋区滝山町 (moved to 有楽町 in 1927) |
| 1896-04-09 | 第五高等学校 ends 1900-07-19 | Stayed on the 五高 staff while abroad (until 1903) |

The last row is a modelling question, not an error: *formal affiliation* and *physical presence* are different facts, and the schema should hold both (see `role` below).

## 5. Redesign

Principle: **the LLM extracts text; deterministic code normalises.** The LLM returns what the source *says* (original date string, original address, quote). Calendar conversion, gazetteer lookup and validation run as code with tests, so they are reproducible and auditable.

### 5.1 Data model (additive: `startYear`/`endYear` stay so the views don't change)

```jsonc
// session (one per stay / affiliation)
{
  "id": 412, "members": [21], "location": 88,
  "category": "residence", "subtype": "借家",          // G6: open subtype vocabulary
  "role": "physical",                                  // physical | formal (五高 1900–03 = formal)
  "start": {"text": "明治元年11月1日", "calendar": "tenpo",   // G2: original kept
            "date": "1868-12-14", "precision": "day",           // G3
            "earliest": "1868-12-14", "latest": "1868-12-14", "approx": false},
  "end":   {"text": "1871年中頃", "calendar": "gregorian", "date": "1871-07-01",
            "precision": "season", "earliest": "1871-04-01", "latest": "1871-09-30", "approx": true},
  "startYear": 1868.95, "endYear": 1871.5,             // derived from start.date / end.date
  "historicalAddress": {"text": "東京府第四十一番組浅草三間町",  // G4: on the session, as of that date
            "path": ["大日本帝国", "東京府", "第四十一番組", "浅草三間町"]},
  "sources": [{"ref": "src_wiki_soseki", "quote": "…", "fields": ["start", "location"]}],  // G8
  "confidence": 0.8
}
// location: modern tree node, plus coordinates and name history
{ "id": 88, "name": "雷門", "modernPath": [...], "geo": {"lat": 35.711, "lon": 139.796, "radius_m": 300},  // G10
  "names": [{"name": "浅草三間町", "from": "1869-04", "to": "1934"}] }
// source registry
{ "id": "src_wiki_soseki", "type": "encyclopedia|chronology|diary|letter|gazette", "title": "...", "url": "..." }
// transit leg (G7): a session with category "travel", subtype "航路", location = route node under a "海上" continent root,
// plus "from"/"to" location ids
```

### 5.2 Pipeline stages

1. **Collect sources** (G1): Wikipedia, plus any number of chronology texts (記念館, 全集年譜, pasted text). Each gets a `sources[]` id.
2. **Extract** (LLM, one call per source): `start.text` / `end.text` are copied **verbatim**, and so is `historicalAddress.text`. The model may *also* propose `date` and `modernPath`, but code will re-derive or validate them. Each item cites a quote.
3. **Normalise dates** (code, G2/G3): parse era + 旧暦 with a 天保暦 month-start table for 1844–1872 (the NAOJ 暦 tables are the reference). From 明治6年 (1873) on, era months are Gregorian. Map 頃/中頃/上旬/下旬/春 to `earliest`/`latest` bounds.
4. **Resolve places** (code + table, G4/G5/G10): historical address → modern path through a small gazetteer CSV (旧町名 → 現町名 + lat/lon; start with the places in the benchmark). Organisation sites are looked up **by date** (`organisation, from, to, location`). The name-uniqueness rule becomes "unique per (name, modernPath)".
5. **Reconcile** across sources (G8): same category + overlapping time + same location → one session, sources merged; conflicts are kept, with the higher-ranked source type winning (diary/letter/gazette > chronology > encyclopedia).
6. **Validate** (G9): physical residences of one person don't overlap except for an explicit `subtype` pair (e.g. 実家 + 寄宿舎). No gaps between birth and death in `residence`. Bounds are consistent (`earliest ≤ date ≤ latest`). `start ≤ end`.
7. **Project** to the existing `startYear`/`endYear` sessions, so the granularity build and HTML views keep working unchanged.

### 5.3 Order of work (each step re-runs `benchmark_soseki.py`)

| Step | Change | Expected effect on scorecard |
|---|---|---|
| 1 | Keep `estimated` + add `start`/`end` objects with precision; stop guessing precision from floats | day-precision count 5 → ~LLM limit; no regressions |
| 2 | 旧暦 table + era parser in code; prompt returns original text | pre-1873 rows: −43-day class errors → 0 |
| 3 | Session-level `historicalAddress`; drop set-once `historicalName` | G4 closed |
| 4 | Multi-source extraction + reconcile | 町字・施設 19 → ~40 (Kumamoto / London / Matsuyama lodgings) |
| 5 | Date-aware organisation sites + gazetteer with lat/lon | G5, G10 closed |
| 6 | Subtype, role, transit legs, residence-overlap validator | G6, G7, G9 closed |

Steps 1–3 are local changes to `auto_sessions.py` and the session schema. Step 4 is the one that moves recall, and it's mostly a source-collection problem, not a modelling one.

## 6. Status after phase 1 (steps 1–3 + one-click deep ingestion)

`python3 scripts/auto_sessions_cli.py 夏目漱石 --deep --output out.json`, scored with `benchmark_soseki.py out.json`:

| Metric | Before | After |
|---|---|---|
| Place agrees to 町字 / 施設 | 19 | **28** |
| Median start error | 61 days | **26 days** |
| Start and end within 31 days | 15 | 13 (of 44 matched) |
| Sessions stored at day precision | 5 | 9 |
| Kumamoto rented houses as separate sessions | 0 of 7 | **7 of 7** (most within a month) |

What changed:
- `wareki.py` + `dataset/tenpo_calendar.csv` (generated by `gen_tenpo_calendar.py`): 天保暦 conversion for 1844–1872, validated against 15 dated events and the published leap months.
- `deep_ingest.py`: whole article + linked home/family articles + extra sources → verbatim pass → deterministic dates → place-resolution pass → GSI / Nominatim geocoding → residence chaining.
- Sessions carry `startDate`/`startPrecision`, `endDate`/`endPrecision`, `estimated`, `dateText`, `dateBounds`, `calendar`, `subtype`, `placeText`, `historicalAddress`, `modernAddress`, `geo`, `placeConfidence` and `sources`.

Still open:
- **Source coverage**: Wikipedia gives months, not days, for most moves, and doesn't list the 4 London lodgings. Use the editor's 追加資料 box (年譜 pages) to go further.
- **Pass-2 mistakes**: the historical administrative name can be off for the date (e.g. 武蔵国 instead of 東京府 in 1868-12). `placeConfidence` records the model's own doubt.
- **Not represented yet**: voyages at sea (G7); residence gaps are reported but not filled.
