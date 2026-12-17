"""Local Storyline data editor and preview server."""

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError

import auto_sessions
import deep_ingest
import novel_sessions
from migrate_continents import CONTINENTS, migrate
from article_import import import_article
from build_bungo_granularity import BASE, ROOT, main as rebuild


SAVE_LOCK = threading.Lock()


def validate(data):
    errors = []
    if not isinstance(data, dict):
        return ["データはJSONオブジェクトにしてください。"]
    people = data.get("characters", [])
    places = data.get("locations", [])
    sessions = data.get("sessions", [])
    events = data.get("events", [])
    evidence_items = data.get("locationEvidence", [])
    labels = data.get("timeLabels", [])
    if not all(isinstance(x, list) for x in (people, places, sessions, events, evidence_items, labels)):
        return ["配列の形式が正しくありません。"]

    def ids(items, label):
        found = set()
        for item in items:
            value = item.get("id") if isinstance(item, dict) else None
            if not isinstance(value, int) or value < 0 or value in found:
                errors.append(f"{label}のIDが重複または不正です: {value}")
            found.add(value)
        return found

    person_ids = ids(people, "人物")
    place_ids = ids(places, "場所")
    ids(sessions, "セッション")
    if not people or not places or not sessions:
        errors.append("人物・場所・セッションをそれぞれ1件以上登録してください。")
    names = [p.get("name", "").strip() for p in places]
    if len(set(names)) != len(names) or any(not n for n in names):
        errors.append("場所名は重複せず、空欄にしないでください。")
    try:
        years = [float(x) for x in labels]
        if len(years) < 2 or years != sorted(set(years)):
            errors.append("時間目盛りは昇順で2つ以上必要です。")
    except (TypeError, ValueError):
        errors.append("時間目盛りが不正です。")
        years = []
    for person in people:
        birth = person.get("birthYear")
        death = person.get("deathYear")
        if not person.get("name", "").strip() or not isinstance(birth, (int, float)) or not isinstance(death, (int, float)) or not math.isfinite(birth) or not math.isfinite(death) or birth >= death:
            errors.append("人物の名前または生没年が不正です。")
        if not any(person.get("id") in session.get("members", []) for session in sessions):
            errors.append(f"{person.get('name', '人物')}: 所在地セッションを1件以上設定してください。")
        url = person.get("wikipediaUrl")
        if url is not None and not (isinstance(url, str) and url.startswith("https://")):
            errors.append(f"{person.get('name', '人物')}: WikipediaのURLは https:// で始めてください。")
        color = person.get("color")
        if color is not None and not re.fullmatch(r"#[0-9a-fA-F]{6}", color or ""):
            errors.append(f"{person.get('name', '人物')}: 線の色は#rrggbb形式で指定してください。")
    tree_seen = set()

    def walk(node):
        if not isinstance(node, dict):
            errors.append("場所ツリーのノードが不正です。")
            return
        value = node.get("id")
        if value != "root":
            if value in tree_seen or value not in place_ids:
                errors.append(f"場所ツリーのIDが重複または未登録です: {value}")
            tree_seen.add(value)
        for child in node.get("children", []):
            walk(child)

    walk(data.get("locationTree", {}))
    if tree_seen != place_ids:
        errors.append("すべての場所をツリーに1回ずつ配置してください。")
    root_children = {next((place.get("name") for place in places if place.get("id") == child.get("id")), None) for child in data.get("locationTree", {}).get("children", []) if isinstance(child, dict)}
    if not root_children or not root_children <= set(CONTINENTS):
        errors.append(f"所在地ツリーの最上位には大州（{'・'.join(CONTINENTS)}）だけを置いてください。")
    for session in sessions:
        sid = session.get("id")
        if session.get("location") not in place_ids:
            errors.append(f"セッション {sid}: 場所が存在しません。")
        members = session.get("members", [])
        if not members or len(members) != len(set(members)) or set(members) - person_ids:
            errors.append(f"セッション {sid}: メンバーが不正です。")
        start = session.get("startYear", years[session["start"]] if years and isinstance(session.get("start"), int) and 0 <= session["start"] < len(years) else None)
        end = session.get("endYear", years[session["end"]] if years and isinstance(session.get("end"), int) and 0 <= session["end"] < len(years) else None)
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)) or not math.isfinite(start) or not math.isfinite(end) or start >= end:
            errors.append(f"セッション {sid}: 開始・終了時刻が不正です。")
        if not isinstance(session.get("start"), int) or not isinstance(session.get("end"), int) or not years or not (0 <= session["start"] < session["end"] < len(years)):
            errors.append(f"セッション {sid}: 時間目盛りへの対応が不正です。")
    event_ids = set()
    for event in events:
        year = event.get("year")
        if event.get("character") not in person_ids or not event.get("title", "").strip() or not isinstance(year, (int, float)) or not math.isfinite(year):
            errors.append("作品の人物、年またはタイトルが不正です。")
        # Optional point-event fields (auto-generated works/publications/milestones).
        if "id" in event and (not isinstance(event["id"], str) or not event["id"] or event["id"] in event_ids):
            errors.append(f"作品のIDが重複または不正です: {event.get('id')}")
        event_ids.add(event.get("id"))
        if event.get("type", "work") not in {"work", "publication", "milestone"} or not isinstance(event.get("description", ""), str):
            errors.append(f"作品の種類または説明が不正です: {event.get('title')}")
        if "location" in event and event["location"] not in place_ids:
            errors.append(f"作品の場所が存在しません: {event.get('title')}")
    for evidence in evidence_items:
        if not isinstance(evidence, dict) or evidence.get("character") not in person_ids or evidence.get("location") not in place_ids or not isinstance(evidence.get("year"), (int, float)) or not math.isfinite(evidence["year"]) or not isinstance(evidence.get("source"), str):
            errors.append("所在地の出典データが不正です。")
    return errors


class StaleData(ValueError):
    """The dataset was saved by someone else since this copy was loaded."""


def data_version(raw=None):
    """Content hash of the saved dataset; editors send it back so a stale copy cannot overwrite newer data."""
    return hashlib.sha1(BASE.read_bytes() if raw is None else raw).hexdigest()[:16]


def save_dataset(data, expected_version=None):
    """Validate, write the base dataset and rebuild every granularity (rolled back if the rebuild fails).

    With expected_version, refuses (StaleData) when the saved file changed since that version was read."""
    errors = validate(data)
    if errors:
        return errors
    with SAVE_LOCK:
        original = BASE.read_bytes()
        if expected_version is not None and data_version(original) != expected_version:
            raise StaleData("保存済みデータが他の操作（別のタブ・CLIなど）で更新されています。再読込してから、もう一度実行・保存してください。")
        if data != json.loads(original):
            BASE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            rebuild()
        except Exception:
            BASE.write_bytes(original)
            rebuild()
            raise
    return []


def person_id_of(body):
    """Optional personId pinning a generation to an existing person (re-sync)."""
    value = body.get("personId")
    if value is not None and (not isinstance(value, int) or isinstance(value, bool)):
        raise ValueError("人物IDが不正です。")
    return value


def load_env():
    # APIキーなどはgit管理外の .env（KEY=value 形式）から読む。シェルで設定済みの値が優先。
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.strip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def json_response(self, status, payload, headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/data":
            raw = BASE.read_bytes()
            data = json.loads(raw)
            migrate(data)  # old 日本/海外 roots are nested under continents; saved on the editor's next save
            self.json_response(200, data, {"X-Data-Version": data_version(raw)})
            return
        super().do_GET()

    def end_headers(self):
        if self.path.startswith("/dataset/") or self.path.startswith("/storyline_"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def stream_autogen(self, events):
        # One NDJSON line per pipeline step; HTTP/1.0 closes the connection to end the stream.
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            for event in events:
                self.wfile.write((json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8"))
                self.wfile.flush()
        except Exception as error:
            self.wfile.write((json.dumps({"error": str(error)}, ensure_ascii=False) + "\n").encode("utf-8"))

    def do_POST(self):
        if self.path not in {"/api/data", "/api/article", "/api/autogen", "/api/autogen/import", "/api/novel"}:
            self.json_response(404, {"error": "Not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 5_000_000:
                raise ValueError("データサイズが不正です。")
            data = json.loads(self.rfile.read(size))
            if self.path == "/api/article":
                person = data.get("person", {})
                locations = data.get("locations", [])
                if not isinstance(person, dict) or not isinstance(locations, list) or not isinstance(data.get("url"), str):
                    raise ValueError("人物・場所・URLを指定してください。")
                self.json_response(200, import_article(data["url"], person, locations))
                return
            if self.path == "/api/novel":
                # 小説のテキスト（storyline_maker.html が送る）→ メーカーのプロジェクト
                if not isinstance(data.get("text"), str) or not data["text"].strip():
                    raise ValueError("小説のテキストを送ってください。")
                self.stream_autogen(novel_sessions.run(data["text"], str(data.get("title") or "読み込んだ小説")))
                return
            if self.path == "/api/autogen":
                if not isinstance(data.get("query"), str) or not isinstance(data.get("data"), dict):
                    raise ValueError("人物名と編集中のデータを指定してください。")
                sources = data.get("sources") or []
                if not isinstance(sources, list) or not all(isinstance(s, str) and s.startswith("https://") for s in sources):
                    raise ValueError("追加資料は https:// のURLを1行に1件で指定してください。")
                # 高精度: several sources, verbatim extraction, 旧暦 conversion, place resolution and geocoding (deep_ingest).
                run = deep_ingest.run(data["query"], data["data"], person_id_of(data), sources) if data.get("deep") \
                    else auto_sessions.run(data["query"], data["data"], person_id_of(data))
                self.stream_autogen(run)
                return
            if self.path == "/api/autogen/import":
                # JSON produced by hand (Claude Code) for a hand-off: apply it like an LLM reply.
                extracted = data.get("json")
                if isinstance(extracted, str):
                    extracted = auto_sessions.parse_json_text(extracted)
                if not all(isinstance(data.get(k), str) for k in ("name", "url")) or not isinstance(data.get("data"), dict):
                    raise ValueError("人物名・記事URL・編集中のデータを指定してください。")
                person_id, summary = auto_sessions.apply_extraction(data["data"], extracted, data["name"], data["url"], person_id_of(data))
                self.json_response(200, {"data": data["data"], "personId": person_id, "detail": summary})
                return
            errors = save_dataset(data, self.headers.get("X-Data-Version") or None)
            if errors:
                self.json_response(400, {"errors": errors})
                return
            self.json_response(200, {"ok": True}, {"X-Data-Version": data_version()})
        except StaleData as error:
            self.json_response(409, {"errors": [str(error)]})
        except (ValueError, json.JSONDecodeError) as error:
            self.json_response(400, {"errors": [str(error)]})
        except (HTTPError, URLError, TimeoutError) as error:
            self.json_response(502, {"errors": [f"記事を取得できませんでした: {error}"]})
        except Exception as error:
            self.json_response(500, {"errors": [f"再生成に失敗しました: {error}"]})


if __name__ == "__main__":
    load_env()
    args = [a for a in sys.argv[1:] if a != "--no-browser"]  # editor.batはWindows側で開く
    port = int(args[0]) if args else 8001
    url = f"http://127.0.0.1:{port}/editor.html"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        server = None  # 起動済みならそのサーバーを開くだけ
    print(f"Storyline editor: {url}", flush=True)
    if "--no-browser" in sys.argv:
        pass
    # WSLではWindows側の既定ブラウザで開く
    elif shutil.which("explorer.exe"):
        subprocess.run(["explorer.exe", url])
    else:
        webbrowser.open(url)
    if server:
        server.serve_forever()
