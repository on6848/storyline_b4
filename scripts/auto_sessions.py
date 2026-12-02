"""One-click pipeline: Wikipedia biography -> one LLM call -> location tree, concurrent sessions and work events.

The LLM call goes straight to the local Codex CLI (`codex exec`), then the Claude Code CLI (`claude -p`); when both fail
the prompt is handed off so it can be run by hand and the resulting JSON imported.
"""

import os
import re
import shutil
import subprocess
import tempfile
from urllib.parse import quote, unquote

import article_import
from article_import import decimal_year, fetch_article, parse_json_text
from migrate_continents import CONTINENT_OF, CONTINENTS, NO_DISTRICT, REGION_OF_CITY, formatted_link, tree_paths


CATEGORIES = {"residence": "居住", "education": "就学", "employment": "所属", "travel_retreat": "旅行・療養"}
EVENT_TYPES = {"work", "publication", "milestone"}
REGIONS = {
    "北海道地方": ["北海道"],
    "東北地方": ["青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県"],
    "関東地方": ["茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県"],
    "中部地方": ["新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県", "静岡県", "愛知県"],
    "近畿地方": ["三重県", "滋賀県", "京都府", "大阪府", "兵庫県", "奈良県", "和歌山県"],
    "中国地方": ["鳥取県", "島根県", "岡山県", "広島県", "山口県"],
    "四国地方": ["徳島県", "香川県", "愛媛県", "高知県"],
    "九州地方": ["福岡県", "佐賀県", "長崎県", "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県"],
}
PREF_REGION = {pref: region for region, prefs in REGIONS.items() for pref in prefs}
# The 7 slots of a domestic modernPath; the granularity views read slot 3 (都道府県), 4 (市区町村) and 6 (施設).
# 地方 (関東地方) is not a slot: the 地方 view derives it from the prefecture (PREF_REGION).
SLOTS = ["大州", "国", "都道府県", "市区町村", "町字", "施設", "部局"]
SLOT_KEYS = ["continent", "country", "prefecture", "municipality", "district", "facility", "subfacility"]
MUNICIPALITY = re.compile(r"(?:区|市|町|村|郡|地域)$")
# ponytail: suffix heuristic (修善寺 is a town); a gazetteer lookup if it misfires more.
FACILITY = re.compile(r"(?:大学|学校|学院|学問所|製鉄所|研究所|塾|社|堂|館|病院|(?<!修善)寺|教会|院|省|銀行|会|新聞|師団|場|楼)$")
WARD = re.compile(r"^(.+?区)(?:（[^）]*）)?(.*)$")
SYSTEM = (
    "あなたは歴史上の人物の年譜を作成する熟練データアナリストです。"
    "日付・居住地・旅行先は与えられた本文を唯一の根拠とし、本文に無い年や場所を創作してはいけません。"
    "例外として、学校・会社・新聞社・出版社・結社など組織の所在地だけは、本文に無ければ一般知識で補ってよい。"
    "出力は有効なJSONのみとし、前置き・説明文・コードフェンスは一切含めないでください。"
)


class HandOff(Exception):
    """No LLM could run the prompt; carries the reasons so the caller can offer a manual hand-off."""


def wiki_url(query):
    query = query.strip()
    if query.startswith("https://"):
        return query
    name = query.split("/")[0].strip()
    if not name:
        raise ValueError("人物名またはWikipediaのURLを入力してください。")
    return "https://ja.wikipedia.org/wiki/" + quote(name.replace(" ", "_"))


def parse_date(value):
    match = re.fullmatch(r"(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?", str(value or "").strip())
    if not match:
        return None
    year, month, day = (int(x) if x else None for x in match.groups())
    if month is not None and not 1 <= month <= 12:
        return None
    return decimal_year(year, month, day)


def build_prompt(paragraphs, name):
    """The whole extraction as one prompt: periods, dates, places and works, grounded in the article text."""
    return (
        f"人物: {name}\n\n"
        "下の本文だけを根拠に、この人物の年譜を次の手順で1つのJSONにまとめてください。\n"
        "1. sessions: 生涯の期間を次の category に分けて漏れなく抽出する（期間は重なってよい）。\n"
        "   - residence: 居住地（出生地・転居先。転居ごとに別の期間にし、出生から死去まで途切れないように）\n"
        "   - education: 就学・入塾・入学・卒業・中退\n"
        "   - employment: 所属組織・勤務・結社・新聞社\n"
        "   - travel_retreat: 旅行・療養・湯治・入院・一時滞在\n"
        "2. 日付: 本文の年譜・経歴の記述から可能な限り正確に（旅行・療養の月、入学・卒業・中退の月など）。"
        "元号は西暦に変換し、\"YYYY\"・\"YYYY-MM\"・\"YYYY-MM-DD\" のいずれかで書く。"
        "startDate は null にせず、本文に日付が無ければ前後の出来事から推定し \"estimated\": true を付ける。endDate が不明なら null。\n"
        "3. 場所: modernPath は現在の地理階層を大きい順に並べた最大7要素の配列: "
        "[0 大州, 1 国, 2 都道府県・州, 3 市区町村, 4 町丁・地区, 5 施設, 6 部局(任意: 医学部・予科・編集部など)]。"
        "地方（関東地方など）は入れない。スロット3(市区町村)は必ず 区・市・町・村・郡 で終わる自治体名にし、施設名を絶対に入れない。"
        "政令指定都市の区は「大阪市中央区」「静岡市葵区」のように市名と区名を1要素にまとめる。"
        "施設しか分からない場合も、その施設の（当時の）所在地の市区町村と町名を必ず一般知識で補う"
        "（例: 東京大学 → [\"アジア\", \"日本\", \"東京都\", \"文京区\", \"本郷\", \"東京大学\"]）。"
        "市までしか分からない場合は市区町村で止め、施設や町名を創作しない（例: [\"アジア\", \"日本\", \"島根県\", \"松江市\"]）。"
        "大州は アジア・ヨーロッパ・北アメリカ・南アメリカ・アフリカ・オセアニア のいずれか、国は 日本・中国・イギリス・ドイツ・フランス・アメリカ などの通称。"
        "例: [\"アジア\", \"日本\", \"東京都\", \"港区\", \"芝大門\", \"梅泉堂\"]、"
        "[\"アジア\", \"日本\", \"栃木県\", \"那須塩原市\", \"塩原\", \"清琴楼\"]、"
        "[\"ヨーロッパ\", \"ドイツ\", \"バイエルン州\", \"ミュンヘン\", \"シュヴァービング\", \"ミュンヘン大学 衛生学研究所\"]。"
        "必ず大州・国から始め、分かる限り都道府県・州と市区町村を省略しない。要素は文字列のみで null は入れず、分からない下位の階層だけ省略する。"
        "residence と travel_retreat の場所は本文の記述だけから決める。"
        "education と employment の学校・会社・新聞社・出版社・結社などは、本文に所在地が無くても当時の所在地を一般知識で補い、"
        "市区町村と町名まで入れて組織名で終える。都道府県や市区町村だけで止めない"
        "（例: [\"アジア\", \"日本\", \"東京都\", \"中央区\", \"銀座\", \"読売新聞社\"]、"
        "[\"アジア\", \"日本\", \"東京都\", \"千代田区\", \"神田美土代町\", \"二六新報社\"]）。"
        "本文に「（現・東京都港区芝大門）」「（現在の新宿区横寺町）」のような現在地の注記があれば最優先で使う。"
        "historicalName は本文での当時の表記（現在と同じなら null）。\n"
        "4. events: 主要な作品の発表・連載開始・刊行などの時点の出来事。"
        "type は work（作品の発表・連載）・publication（単行本・全集の刊行）・milestone（その他の節目）のいずれか。"
        "work と publication の title は作品名そのものだけ（例: 金色夜叉、渋江抽斎、興津弥五右衛門の遺書）。"
        "『』「」などの括弧、小説・史伝・戯曲・翻訳などのジャンル、発表・連載開始・刊行・出版などの動作、他の出来事（〜死去など）は title に入れない。"
        "ジャンル・動作・掲載誌や出版社は description に書く（例: \"史伝。東京日日新聞・大阪朝日新聞にて連載開始。\"）。\n"
        "5. description には根拠となった本文の短い引用を含める。\n\n"
        '出力形式: {"entity": {"name": "尾崎紅葉", "birth": "1868-01-10", "death": "1903-10-30"}, '
        '"sessions": [{"category": "residence", "name": "出生", "startDate": "1868-01-10", "endDate": "1872", '
        '"modernPath": ["アジア", "日本", "東京都", "港区", "芝大門"], "historicalName": "江戸芝中門前町", "description": "本文の短い引用"}], '
        '"events": [{"id": "event_work_konjiki_yasha", "type": "work", "title": "金色夜叉", "date": "1897-01", '
        '"description": "小説。読売新聞にて連載開始。"}]}\n\n'
        "本文:\n" + "\n".join(paragraphs[:article_import.LLM_MAX_PARAGRAPHS])
    )


CODEX_MODEL = "gpt-5.6-sol"  # one a ChatGPT-account login can use (the user config's default may not be)


def call_codex_cli(prompt, system=SYSTEM):
    """Run the prompt through the local Codex CLI non-interactively (read-only sandbox, no saved session);
    the final message is captured from -o. AUTO_SESSIONS_CODEX_MODEL overrides the model."""
    exe = shutil.which("codex")
    if not exe:
        raise ValueError("codex コマンドが見つかりません。")
    with tempfile.TemporaryDirectory() as tmp:  # run outside the project so it does not pick up this repo's context
        out = os.path.join(tmp, "last_message.txt")
        command = [exe, "exec", "--skip-git-repo-check", "--ephemeral", "--sandbox", "read-only", "--color", "never", "-o", out]
        command += ["--model", os.environ.get("AUTO_SESSIONS_CODEX_MODEL") or CODEX_MODEL]
        result = subprocess.run(command + ["-"], input=system + "\n\n" + prompt, capture_output=True, text=True, timeout=900, cwd=tmp)
        if result.returncode != 0 or not os.path.exists(out):
            raise ValueError((result.stderr or result.stdout).strip()[-300:] or f"exit {result.returncode}")
        with open(out, encoding="utf-8") as reply:
            return parse_json_text(reply.read())


def call_claude_cli(prompt, system=SYSTEM):
    """Run the prompt through the local Claude Code CLI (no tools, answer only)."""
    exe = shutil.which("claude")
    if not exe:
        raise ValueError("claude コマンドが見つかりません。")
    command = [exe, "-p", "--output-format", "text", "--tools", "", "--no-session-persistence", "--system-prompt", system]
    if os.environ.get("AUTO_SESSIONS_CLAUDE_MODEL"):
        command += ["--model", os.environ["AUTO_SESSIONS_CLAUDE_MODEL"]]
    # Run outside the project so the CLI does not pick up this repo's context.
    result = subprocess.run(command, input=prompt, capture_output=True, text=True, timeout=900, cwd=tempfile.gettempdir())
    if result.returncode != 0:
        raise ValueError((result.stderr or result.stdout).strip()[:300] or f"exit {result.returncode}")
    return parse_json_text(result.stdout)


def extract(prompt, system=SYSTEM):
    """Run the prompt on the first LLM that works: Codex CLI, then Claude Code CLI. AUTO_SESSIONS_LLM=codex|claude limits the choice.

    Returns (result, provider name); raises HandOff with every failure reason when none works.
    """
    mode = os.environ.get("AUTO_SESSIONS_LLM", "auto")
    providers = [("Codex CLI", lambda: call_codex_cli(prompt, system)), ("Claude Code CLI", lambda: call_claude_cli(prompt, system))]
    reasons = []
    for name, call in providers:
        if mode != "auto" and not name.lower().startswith(mode):
            continue
        try:
            result = call()
            if isinstance(result, dict):
                return result, name
            else:
                reasons.append(f"{name}: 応答がJSONオブジェクトではありません")
        except Exception as error:  # quota, login, overload, CLI missing, unparseable reply: try the next one
            reasons.append(f"{name}: {error}")
    raise HandOff(" / ".join(reasons) or f"AUTO_SESSIONS_LLM={mode} に該当するLLMがありません")


def handoff_prompt(prompt):
    """The prompt as one block to paste into Claude Code by hand."""
    return SYSTEM + "\n\n" + prompt


def strip_note(name):
    """中央区（大阪市） -> 中央区: the disambiguation suffix is not part of the name."""
    return re.sub(r"（[^）]*）$", "", name)


def merge_city_ward(path):
    """大阪市 > 中央区（大阪市） > 北浜 -> 大阪市中央区 > 北浜: a designated city's ward is one 市区町村 (like 静岡市葵区),
    and a ward glued to its town (左京区吉田本町) is split off into the 町名 slot."""
    if path[:2] == ["アジア", "日本"] and len(path) > 4 and path[3].endswith("市"):
        ward = WARD.match(path[4])
        if ward:
            return path[:3] + [path[3] + ward.group(1)] + ([ward.group(2)] if ward.group(2) else []) + path[5:]
    return path


def slot_problems(path):
    """Slot violations of a canonical domestic path: no 都道府県 in slot 2, a non-municipality (e.g. a facility)
    in slot 3, more than 7 levels. Foreign paths follow each country's own divisions and are not checked."""
    if path[:2] != ["アジア", "日本"]:
        return []
    problems = []
    if len(path) > 2 and path[2] not in PREF_REGION:
        problems.append(f"都道府県の位置に「{path[2]}」")
    if len(path) > 3 and not MUNICIPALITY.search(strip_note(path[3])):
        problems.append(f"市区町村の位置に「{path[3]}」")
    if len(path) > len(SLOTS):
        problems.append(f"{len(SLOTS)}階層を超えています")
    return problems


def missing_town(path):
    """A facility filed straight under its 市区町村 (the 町名 slot skipped)."""
    return len(path) == 5 and bool(FACILITY.search(strip_note(path[4])))


def bridge_district(data, path):
    """Keep a facility at slot 5 when its 町字 is skipped: take the facility's known branch in the same
    市区町村, else bridge slot 4 with 港区（町字不明） (港区 > 大阪慶應義塾 -> 港区 > 港区（町字不明） > 大阪慶應義塾)."""
    if not missing_town(path):
        return path
    leaf = strip_note(path[4])
    known = next((p for p in tree_paths(data).values() if len(p) == 6 and p[:4] == path[:4] and strip_note(p[5]) == leaf), None)
    return known or path[:4] + [strip_note(path[3]) + NO_DISTRICT] + path[4:]


def slot_keys(path):
    """A canonical path as the 7 named slots (absent or bridged slots are None):
    アジア > 日本 > 石川県 > 金沢市 -> {..., "municipality": "金沢市", "district": None, "facility": None}."""
    keys = dict.fromkeys(SLOT_KEYS)
    keys.update((key, name) for key, name in zip(SLOT_KEYS, path) if not name.endswith(NO_DISTRICT))
    return keys


def known_path(data, path):
    """Gap-filling from the tree: the clean branch of an existing place with the path's leaf name,
    preferring one in the same prefecture (東京都 > 東京大学 -> 東京都 > 文京区 > 本郷 > 東京大学)."""
    leaf, pref = strip_note(path[-1]), path[2] if len(path) > 2 else None
    hits = [p for p in tree_paths(data).values() if strip_note(p[-1]) == leaf and not slot_problems(p)]
    return next((p for p in hits if len(p) > 2 and p[2] == pref), hits[0] if hits else None)


def canonical_path(data, modern_path):
    """Normalize a modernPath to the 7 slots 大州 > 国 > 都道府県・州 > 市区町村 > 町字 > 施設 > 部局.

    Accepts the shorter forms older prompts or pasted JSON may use: a domestic path may start at the
    prefecture (アジア > 日本 are filled in, a 地方 is dropped), a foreign one at the country (its continent is looked up)."""
    path = [t.strip()[:40] for t in modern_path if isinstance(t, str) and t.strip() and t.strip().lower() not in {"null", "none"}]
    continent = path.pop(0) if path and path[0] in CONTINENTS else None
    if path and path[0] == "日本":
        path.pop(0)
        domestic = True
    else:
        domestic = bool(path) and (path[0] in REGIONS or path[0] in PREF_REGION
                                   or any(path[0] + suffix in PREF_REGION for suffix in ("都", "府", "県")))
    if domestic:
        if path and path[0] in REGIONS:
            path.pop(0)
        if path and path[0] not in PREF_REGION:  # 東京 -> 東京都
            path[0] = next((path[0] + suffix for suffix in ("都", "府", "県") if path[0] + suffix in PREF_REGION), path[0])
        path = merge_city_ward(["アジア", "日本"] + path)
        if slot_problems(path):  # a skipped tier: take the place's known branch, else refuse to file it wrongly
            path = known_path(data, path) or path
            if slot_problems(path):
                raise ValueError(f"{' > '.join(path)}: " + "・".join(slot_problems(path)))
        return bridge_district(data, path)
    if not path:
        if continent:
            return [continent]
        raise ValueError("modernPath が空です。")
    paths = tree_paths(data)
    known = next((p[0] for p in paths.values() if len(p) > 1 and p[1] == path[0]), None)
    continent = continent or CONTINENT_OF.get(path[0]) or known
    if continent is None:
        raise ValueError(f"国「{path[0]}」の大州が分かりません。modernPath を大州から始めてください。")
    if len(path) > 1 and path[1] in REGION_OF_CITY:  # ドイツ > ベルリン -> ドイツ > ベルリン州 > ベルリン
        path.insert(1, REGION_OF_CITY[path[1]])
    return bridge_district(data, [continent] + path)


def attach_place(data, modern_path, historical_name=None):
    """Find or create the tree branch for modern_path; return the leaf location id."""
    path = canonical_path(data, modern_path)
    names = {loc["id"]: loc["name"] for loc in data["locations"]}
    by_name = {name: loc_id for loc_id, name in names.items()}

    def nodes(node):
        yield node
        for child in node.get("children", []):
            yield from nodes(child)

    def find(root, name):
        return next((n for n in nodes(root) if n is not root and names.get(n["id"]) == name), None)

    def create(parent, name):
        loc_id = max(names, default=-1) + 1
        names[loc_id] = name
        by_name[name] = loc_id
        data["locations"].append({"id": loc_id, "name": name})
        node = {"id": loc_id, "children": []}
        parent.setdefault("children", []).append(node)
        return node

    def descend(cur, token):
        # Reuse a same-named node anywhere under cur (so a path that skips a level still finds it);
        # disambiguate when the name is taken elsewhere (names are unique).
        for name in (token, f"{token}（{names.get(cur['id'], '')}）"):
            hit = find(cur, name)
            if hit:
                return hit
            if name not in by_name:
                return create(cur, name)
        raise ValueError(f"場所名が重複しています: {token}")

    cur = data["locationTree"]
    for token in path:
        cur = descend(cur, token)
    loc = next(loc for loc in data["locations"] if loc["id"] == cur["id"])
    loc.setdefault("modernPath", tree_paths(data)[cur["id"]])
    if historical_name and "historicalName" not in loc:
        loc["historicalName"] = historical_name
        loc["formattedLink"] = formatted_link(historical_name, loc["modernPath"])
    return cur["id"]


PRECISION = {0: "year", 1: "month", 2: "day"}


def session_metadata(item, source):
    """What startYear/endYear cannot say: the dates as given (ISO at their precision), whether they are estimates,
    and where they came from. Deep extraction (deep_ingest) adds verbatim text, bounds, addresses and coordinates in item["meta"]."""
    meta = {}
    for edge in ("start", "end"):
        value = str(item.get(edge + "Date") or "").strip()
        if parse_date(value) is not None:
            meta[edge + "Date"], meta[edge + "Precision"] = value, PRECISION[value.count("-")]
    meta["estimated"] = bool(item.get("estimated"))
    quote = str(item.get("description") or "").strip()
    meta["sources"] = [{"url": source, **({"quote": quote[:200]} if quote else {})}] if source else []
    meta.update(item.get("meta") or {})
    return meta


def build_sessions(data, person_id, items, source):
    """Replace the person's sessions with one session per extracted period (categories may overlap)."""
    person = next(p for p in data["characters"] if p["id"] == person_id)
    birth, death = person["birthYear"], person["deathYear"]
    kept = []
    for session in data["sessions"]:
        session["members"] = [m for m in session["members"] if m != person_id]
        if session["members"]:
            kept.append(session)
    next_id = max([s["id"] for s in data["sessions"]], default=-1) + 1
    items = [i for i in items if isinstance(i, dict) and i.get("category") in CATEGORIES
             and isinstance(i.get("modernPath"), list) and parse_date(i.get("startDate")) is not None]
    starts = [parse_date(i["startDate"]) for i in items]
    new, skipped = [], []
    for item, start in zip(items, starts):
        end = parse_date(item.get("endDate"))
        if end is None:  # open-ended: until the next period in the same category, else death
            end = min([s for j, s in enumerate(starts) if s > start and items[j]["category"] == item["category"]], default=death)
        if end <= start:  # "1899-06" to "1899-06" means the whole month: extend by one unit of the end's precision
            end = start + {0: 1, 1: 1 / 12, 2: 1 / 365}[str(item.get("endDate") or "").count("-")]
        start, end = max(start, birth), min(end, death)
        if start >= end:
            continue
        try:
            loc_id = attach_place(data, item["modernPath"], item.get("historicalName") or None)
        except ValueError as error:
            skipped.append(str(error))
            continue
        note = "\n".join(filter(None, [f"[{CATEGORIES[item['category']]}] {item.get('name', '')}", item.get("description"), source]))
        new.append({"id": next_id, "location": loc_id, "members": [person_id], "start": 0, "end": 1,
                    "startYear": round(start, 5), "endYear": round(end, 5), "category": item["category"], "dateNote": note,
                    **session_metadata(item, source)})
        next_id += 1
    if not new:
        raise ValueError("セッションを生成できませんでした。")
    data["sessions"] = kept + new
    return len(new), skipped


BRACKETED = re.compile(r"[『「【《〈“\"]([^』」】》〉”\"]+)[』」】》〉”\"]")
# Only a separated genre word is a prefix: in 小説神髄 or 小説総論 it is part of the title.
GENRE_PREFIX = re.compile(r"^(?:長編|短編|中編|連載)?(?:小説|史伝|戯曲|翻訳|随筆|評論|詩集|歌集|句集|童話|紀行|新聞小説)(?:\s+|[・：:]\s*)")
ACTION_SUFFIX = re.compile(r"\s*(?:の)?(?:連載開始|連載終了|連載|発表|刊行|出版|発売禁止|発禁|発刊|創刊|上演|初演|完結|脱稿|執筆開始|執筆)$")


def clean_title(title):
    """Plain work title: the first bracketed name if any, else the text minus genre prefix, action suffix and appended events."""
    bracketed = BRACKETED.search(title)
    if bracketed:
        return bracketed.group(1).strip()
    title = re.split(r"\s+[-–—/／]\s+|[、。]", title)[0].strip()
    for pattern in (GENRE_PREFIX, ACTION_SUFFIX):
        stripped = pattern.sub("", title).strip()
        title = stripped or title
    return title.strip("『』「」\"'【】《》〈〉“” ")


def build_events(data, person_id, items):
    """Replace the person's point events (works, publications, milestones) with the extracted ones."""
    person = next(p for p in data["characters"] if p["id"] == person_id)
    data["events"] = [e for e in data["events"] if e["character"] != person_id]
    taken = {e.get("id") for e in data["events"]}
    count = 0
    for item in items:
        year = parse_date(item.get("date")) if isinstance(item, dict) else None
        title = str(item.get("title") or "").strip()[:80] if year is not None else ""
        if not title or not person["birthYear"] <= year <= person["deathYear"]:
            continue
        base = re.sub(r"[^0-9A-Za-z_]", "", str(item.get("id") or "")) or f"event_{person_id}_{count}"
        event_id, n = base, 2
        while event_id in taken:
            event_id, n = f"{base}_{n}", n + 1
        taken.add(event_id)
        event_type = item.get("type") if item.get("type") in EVENT_TYPES else "work"
        description = str(item.get("description") or "").strip()
        if event_type != "milestone":  # works keep only the plain title; the rest of the label moves to description
            plain = clean_title(title)
            if plain != title.strip("『』「」\"'【】《》〈〉“” ") and title not in description:
                description = f"{title}。{description}" if description else title
            title = plain
        event = {"id": event_id, "character": person_id, "year": year, "title": title, "type": event_type}
        if description:
            event["description"] = description[:200]
        data["events"].append(event)
        count += 1
    return count


def same_url(a, b):
    norm = lambda url: unquote(str(url or "")).replace(" ", "_").rstrip("/")
    return bool(a) and bool(b) and norm(a) == norm(b)


def find_person(data, name, source, person_id=None):
    """The existing person to update: the pinned id, else the one linked to this article, else the same name."""
    if person_id is not None:
        person = next((p for p in data["characters"] if p["id"] == person_id), None)
        if person is None:
            raise ValueError(f"人物ID {person_id} が見つかりません。")
        return person
    norm = lambda s: re.sub(r"\s", "", s)
    return (next((p for p in data["characters"] if same_url(p.get("wikipediaUrl"), source)), None)
            or next((p for p in data["characters"] if norm(p["name"]) == norm(name)), None))


def prune_locations(data, candidates):
    """Remove candidate place nodes nothing refers to any more (no sessions, works, evidence or children),
    then their ancestors that became empty the same way. Continents (the top level) always stay."""
    used = ({s["location"] for s in data["sessions"]} | {e.get("location") for e in data["events"]}
            | {e.get("location") for e in data.get("locationEvidence", [])})
    names = {loc["id"]: loc["name"] for loc in data["locations"]}
    parent_of = {}

    def walk(node):
        for child in node.get("children", []):
            parent_of[child["id"]] = node
            walk(child)
    walk(data["locationTree"])
    removed, stack = [], list(candidates)
    while stack:
        loc_id = stack.pop()
        parent = parent_of.get(loc_id)
        node = next((n for n in parent.get("children", []) if n["id"] == loc_id), None) if parent else None
        if node is None or node.get("children") or loc_id in used or parent.get("id") == "root":  # continents stay
            continue
        parent["children"].remove(node)
        data["locations"] = [loc for loc in data["locations"] if loc["id"] != loc_id]
        removed.append(names[loc_id])
        if parent.get("id") != "root":
            stack.append(parent["id"])
    return removed


def apply_extraction(data, extracted, name, source, person_id=None):
    """Write one extraction result (Codex CLI, Claude CLI or pasted JSON) into data; returns (person id, summary).

    An existing person keeps their id, name, life dates and color; their sessions and works are replaced
    and places only their old timeline used are removed."""
    if not isinstance(extracted, dict):
        raise ValueError("JSONはオブジェクト（{\"entity\", \"sessions\", \"events\"}）にしてください。")
    sessions = extracted.get("sessions") if isinstance(extracted.get("sessions"), list) else []
    events = extracted.get("events") if isinstance(extracted.get("events"), list) else []
    if not sessions:
        raise ValueError("JSONに sessions がありません。")
    person = find_person(data, name, source, person_id)
    updating = person is not None
    if person is None:
        entity = extracted.get("entity") if isinstance(extracted.get("entity"), dict) else {}
        birth, death = parse_date(entity.get("birth")), parse_date(entity.get("death"))
        if birth is None or death is None or birth >= death:
            raise ValueError("生没年を特定できませんでした。")
        person = {"id": max([p["id"] for p in data["characters"]], default=-1) + 1, "name": name, "birthYear": birth, "deathYear": death}
        data["characters"].append(person)
    old_places = {s["location"] for s in data["sessions"] if person["id"] in s["members"]} | {
        e["location"] for e in data["events"] if e["character"] == person["id"] and "location" in e}
    known = {loc["id"] for loc in data["locations"]}
    count, skipped = build_sessions(data, person["id"], sessions, source)
    works = build_events(data, person["id"], events)
    added = len({loc["id"] for loc in data["locations"]} - known)
    removed = prune_locations(data, old_places)
    person["wikipediaUrl"] = source
    if source not in data.setdefault("sources", []):
        data["sources"].append(source)
    summary = (f"場所 {added}件追加" + (f"・{len(removed)}件削除" if removed else "") + f"・セッション {count}件・作品 {works}件"
               + (f"（階層が不正な場所の期間 {len(skipped)}件を除外: {' / '.join(skipped)}）" if skipped else ""))
    return person["id"], ("既存の人物を更新: " if updating else "") + summary


def article(query):
    """Fetch the article; returns (title, canonical url, person name, paragraphs)."""
    title, canonical, paragraphs = fetch_article(wiki_url(query))
    return title, canonical, re.sub(r"\s*[(（].*[)）]$", "", title), paragraphs


def run(query, data, person_id=None):
    """Yield progress events; the last one carries the updated (unsaved) data, or a hand-off when no LLM worked."""
    yield {"step": "fetch", "status": "active"}
    title, canonical, name, paragraphs = article(query)
    yield {"step": "fetch", "status": "done", "detail": f"{title}: {len(paragraphs)}段落"}

    yield {"step": "extract", "status": "active"}
    prompt = build_prompt(paragraphs, name)
    try:
        extracted, provider = extract(prompt)
    except HandOff as error:
        yield {"handoff": {"reason": str(error), "prompt": handoff_prompt(prompt), "name": name, "url": canonical, "title": title, "personId": person_id}}
        return
    yield {"step": "extract", "status": "done", "detail": f"{provider}: 期間 {len(extracted.get('sessions') or [])}件・作品 {len(extracted.get('events') or [])}件"}

    yield {"step": "tree", "status": "active"}
    result_id, summary = apply_extraction(data, extracted, name, canonical, person_id)
    yield {"step": "tree", "status": "done", "detail": summary}
    yield {"result": {"data": data, "personId": result_id}}


def prepare_time_indices(data):
    """Python twin of the editor's prepareTimeIndices(): widen timeLabels and set each session's start/end index."""
    spans = [(float(s.get("startYear", data["timeLabels"][s["start"]])), float(s.get("endYear", data["timeLabels"][s["end"]]))) for s in data["sessions"]]
    values = [v for p in data["characters"] for v in (p["birthYear"], p["deathYear"])] + [v for span in spans for v in span]
    years = [int(float(x)) for x in data["timeLabels"]]
    while min(values) < years[0]:
        years.insert(0, years[0] - 5)
    while max(values) >= years[-1]:
        years.append(years[-1] + 5)
    data["timeLabels"] = [str(y) for y in years]
    for session, (start, end) in zip(data["sessions"], spans):
        session["start"] = max(0, next((i for i in range(len(years) - 1) if years[i] <= start < years[i + 1]), -1))
        session["end"] = max(session["start"] + 1, next((i for i, y in enumerate(years) if y >= end), -1))
