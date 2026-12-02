"""Deep-ingest every person in the dataset: LLM replies are fetched once per person (in parallel) and saved,
then replayed into the dataset in a single, version-checked save.

    python3 scripts/deep_ingest_batch.py fetch [名前 ...] [--jobs 3]   # passes 1+2 -> dataset/deep_raw/<id>_<name>.raw.json
    python3 scripts/deep_ingest_batch.py apply [名前 ...]               # replay all saved replies, save once, rebuild views

fetch skips people whose reply is already saved (delete the file to redo one) and never touches the dataset.
apply works person by person on a copy: a person whose replay fails keeps their old timeline. The report of
sessions, dropped stays and unresolved places goes to report/deep_ingest_batch.md.
AUTO_SESSIONS_LLM=codex|claude picks the LLM as for a single run.
"""

import argparse
import copy
import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import auto_sessions
import deep_ingest
from storyline_editor_server import BASE, ROOT, StaleData, data_version, load_env, save_dataset

RAW_DIR = ROOT / "dataset" / "deep_raw"
REPORT = ROOT / "report" / "deep_ingest_batch.md"


def raw_path(person):
    return RAW_DIR / f"{person['id']}_{person['name']}.raw.json"


def query_of(person):
    return person.get("wikipediaUrl") or person["name"]


def people(data, names):
    chosen = [p for p in data["characters"] if p.get("branchOf") is None and (not names or p["name"] in names)]
    missing = set(names) - {p["name"] for p in chosen}
    if missing:
        raise SystemExit(f"データセットにいない人物: {'・'.join(sorted(missing))}")
    return chosen


def fetch_one(person, data):
    """Both LLM passes for one person on a throwaway copy; only the raw replies are kept."""
    path = raw_path(person)
    if path.exists():
        return person["name"], "saved already"
    started, raw = datetime.now(), {}

    def llm(prompt, system):
        """The LLM call, with each reply saved as soon as it arrives: a later post-processing error
        must not throw the (slow) LLM work away; apply / --replay can redo the rest."""
        reply, provider = auto_sessions.extract(prompt, system)
        raw["pass1" if system == deep_ingest.PASS1_SYSTEM else "pass2"] = reply
        if len(raw) == 2:
            path.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return reply, provider

    try:
        for event in deep_ingest.run(query_of(person), copy.deepcopy(data), person["id"], llm=llm):
            if "step" in event and event["status"] == "done":
                print(f"  {person['name']} [{event['step']}] {event['detail'][:120]}", flush=True)
        return person["name"], f"ok ({(datetime.now() - started).seconds // 60} min)"
    except Exception as error:  # timeout, quota, unparseable reply: report and go on with the others
        kept = "（AI応答は保存済み — apply で再処理できます）" if path.exists() else ""
        return person["name"], f"FAILED: {error}"[:300] + kept


def stats(data, person_id, detail, warnings):
    sessions = [s for s in data["sessions"] if person_id in s["members"]]
    homes = [s for s in sessions if s.get("category") == "residence"]
    return {"sessions": len(sessions), "residence": len(homes), "other": len(sessions) - len(homes),
            "day": sum(s.get("startPrecision") == "day" for s in sessions),
            "tenpo": sum(s.get("calendar") == "tenpo" for s in sessions),
            "noGeo": [s.get("placeText") or "?" for s in sessions if not s.get("geo")],
            "dropped": detail.split("（階層が不正な場所の期間", 1)[1].split("）", 1)[0] if "階層が不正" in detail else "",
            "warnings": warnings}


def apply_all(names):
    raw = BASE.read_bytes()
    data, version = json.loads(raw), data_version(raw)
    rows = []
    for person in people(data, names):
        path = raw_path(person)
        if not path.exists():
            rows.append((person["name"], None, "LLMの応答が未取得（fetch が失敗または未実行）— 従来の年譜のまま"))
            continue
        trial = copy.deepcopy(data)
        try:
            detail, result = "", None
            for event in deep_ingest.run(query_of(person), trial, person["id"], llm=deep_ingest.replay(json.loads(path.read_text(encoding="utf-8")))):
                if "result" in event:
                    result = event["result"]
                elif event["step"] == "tree" and event["status"] == "done":
                    detail = event["detail"]
            data = trial
            rows.append((person["name"], stats(data, person["id"], detail, result["warnings"]), ""))
            print(f"  {person['name']}: {detail[:140]}", flush=True)
        except Exception as error:
            traceback.print_exc()
            rows.append((person["name"], None, f"再生に失敗 — 従来の年譜のまま: {error}"[:300]))
    auto_sessions.prepare_time_indices(data)
    backup = ROOT / "dataset" / "backups" / f"bungo_relationships.before_deep_{datetime.now():%Y%m%d_%H%M%S}.json"
    backup.write_bytes(raw)
    errors = save_dataset(data, version)  # validates, writes, rebuilds every view (rolled back if the rebuild fails)
    if errors:
        raise SystemExit("保存できませんでした:\n  " + "\n  ".join(errors))
    write_report(rows, backup)
    return rows


def write_report(rows, backup):
    lines = ["# Deep ingestion batch", "", f"{datetime.now():%Y-%m-%d %H:%M}. Previous dataset: `{backup.relative_to(ROOT)}`.", "",
             "| 人物 | セッション | 居住 | 通学・勤務・旅行 | 日精度 | 旧暦変換 | 座標なし | 除外された期間 | 確認事項 |", "|---|---|---|---|---|---|---|---|---|"]
    for name, st, note in rows:
        if st is None:
            lines.append(f"| {name} | – | – | – | – | – | – | – | {note} |")
            continue
        no_geo = f"{len(st['noGeo'])}（{'、'.join(st['noGeo'][:4])}{'…' if len(st['noGeo']) > 4 else ''}）" if st["noGeo"] else "0"
        lines.append(f"| {name} | {st['sessions']} | {st['residence']} | {st['other']} | {st['day']} | {st['tenpo']} | {no_geo} | "
                     f"{st['dropped'] or '–'} | {' / '.join(st['warnings'][:4]) or '–'} |")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["fetch", "apply"])
    parser.add_argument("names", nargs="*", help="対象の人物名（省略時は全員）")
    parser.add_argument("--jobs", type=int, default=3, help="fetch で同時に実行する人数")
    args = parser.parse_args()
    load_env()
    if args.command == "fetch":
        RAW_DIR.mkdir(exist_ok=True)
        data = json.loads(BASE.read_text(encoding="utf-8"))
        with ThreadPoolExecutor(args.jobs) as pool:
            for name, outcome in pool.map(lambda p: fetch_one(p, data), people(data, args.names)):
                print(f"{name}: {outcome}", flush=True)
        return 0
    try:
        rows = apply_all(args.names)
    except StaleData as error:
        print(f"{error}（apply をもう一度実行してください。AIは呼びません）", file=sys.stderr)
        return 1
    print(f"保存して全粒度を再構築しました。報告: {REPORT}")
    for name, st, note in rows:
        print(f"  {name}: " + (f"{st['sessions']} セッション（居住 {st['residence']}）" if st else note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
