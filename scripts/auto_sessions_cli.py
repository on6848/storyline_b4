"""Generate a person's sessions and works from Wikipedia and save them to the storyline dataset.

    python scripts/auto_sessions_cli.py 尾崎紅葉                  # Codex CLI -> Claude Code CLI, then save
    python scripts/auto_sessions_cli.py 尾崎紅葉 --prompt-only    # print the prompt (to answer in Claude Code)
    python scripts/auto_sessions_cli.py 尾崎紅葉 --from-json out.json   # save JSON written by hand ("-" = stdin)
    python scripts/auto_sessions_cli.py 夏目漱石 --deep [--source URL ...]  # 高精度: linked articles + extra sources,
                                                   # verbatim dates/places, 旧暦 conversion, place resolution, geocoding

Add --dry-run to print the result without saving, or --output FILE to write the whole dataset there instead. Saving rebuilds every storyline_*.html,
like the editor's 保存 button; reload the editor afterwards so it does not save stale data over it.
"""

import argparse
import json
import sys
from pathlib import Path

import auto_sessions
import deep_ingest
from storyline_editor_server import BASE, StaleData, data_version, load_env, save_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("query", help="人物名 または Wikipedia の URL")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prompt-only", action="store_true", help="LLMに渡すプロンプトを出力して終了")
    mode.add_argument("--from-json", metavar="FILE", help="手で生成したJSONを取り込む（- で標準入力）")
    mode.add_argument("--deep", action="store_true", help="高精度モード（複数資料・原文抽出・旧暦変換・場所比定・座標）")
    parser.add_argument("--source", action="append", default=[], help="--deep の追加資料（URL またはテキストファイル、複数可）")
    parser.add_argument("--dry-run", action="store_true", help="保存せずに結果を表示")
    parser.add_argument("--output", metavar="FILE", help="保存せずにデータセット全体をこのファイルに書き出す（--deep ではAIの生の応答も FILE.raw.json に）")
    parser.add_argument("--replay", metavar="RAW", help="--deep で保存済みのAI応答（*.raw.json）を使い、AIを呼ばずに後処理だけやり直す")
    args = parser.parse_args()

    load_env()
    raw = BASE.read_bytes()
    data, version = json.loads(raw), data_version(raw)
    if args.deep:
        result = None
        try:
            llm = deep_ingest.replay(json.loads(Path(args.replay).read_text(encoding="utf-8"))) if args.replay else deep_ingest.auto_sessions.extract
            for event in deep_ingest.run(args.query, data, None, args.source, llm=llm):
                if "result" in event:
                    result = event["result"]
                elif event["status"] == "done":
                    print(f"[{event['step']}] {event['detail']}", flush=True)
        except ValueError as error:
            print(f"高精度取り込みに失敗しました: {error}", file=sys.stderr)
            return 2
        if args.output:
            Path(args.output + ".raw.json").write_text(json.dumps(result["raw"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for warning in result["warnings"]:
            print(f"  確認: {warning}")
        return finish(args, data, version, result["personId"])
    title, url, name, paragraphs = auto_sessions.article(args.query)
    prompt = auto_sessions.build_prompt(paragraphs, name)
    if args.prompt_only:
        print(auto_sessions.handoff_prompt(prompt))
        return 0
    if args.from_json:
        text = sys.stdin.read() if args.from_json == "-" else Path(args.from_json).read_text(encoding="utf-8")
        extracted, provider = auto_sessions.parse_json_text(text), "JSON"
    else:
        try:
            extracted, provider = auto_sessions.extract(prompt)
        except auto_sessions.HandOff as error:
            print(f"LLMを実行できませんでした: {error}", file=sys.stderr)
            print(f"手動で続けるには: {sys.argv[0]} {args.query} --prompt-only  →  生成したJSONを --from-json で取り込み", file=sys.stderr)
            return 2

    person_id, summary = auto_sessions.apply_extraction(data, extracted, name, url)
    print(f"{title} ({provider}): {summary}")
    return finish(args, data, version, person_id)


def finish(args, data, version, person_id):
    auto_sessions.prepare_time_indices(data)
    for session in sorted((s for s in data["sessions"] if person_id in s["members"]), key=lambda s: s["startYear"]):
        place = next(l for l in data["locations"] if l["id"] == session["location"])
        print(f"  {session.get('category', ''):14} {session['startYear']:9.3f}-{session['endYear']:9.3f} {place['name']}")
    if args.dry_run:
        return 0
    if args.output:
        Path(args.output).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"書き出しました: {args.output}")
        return 0
    try:
        errors = save_dataset(data, version)
    except StaleData as error:
        print(error, file=sys.stderr)
        return 1
    if errors:
        print("保存できませんでした:\n  " + "\n  ".join(errors), file=sys.stderr)
        return 1
    print(f"保存しました: {BASE}（エディタを開いている場合は再読込してください）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
