"""Generate a person's sessions and works from Wikipedia and save them to the storyline dataset.

    python scripts/auto_sessions_cli.py 尾崎紅葉                  # Codex CLI -> Claude Code CLI, then save
    python scripts/auto_sessions_cli.py 尾崎紅葉 --prompt-only    # print the prompt (to answer in Claude Code)
    python scripts/auto_sessions_cli.py 尾崎紅葉 --from-json out.json   # save JSON written by hand ("-" = stdin)

Add --dry-run to print the result without saving. Saving rebuilds every storyline_*.html,
like the editor's 保存 button; reload the editor afterwards so it does not save stale data over it.
"""

import argparse
import json
import sys
from pathlib import Path

import auto_sessions
from storyline_editor_server import BASE, StaleData, data_version, load_env, save_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("query", help="人物名 または Wikipedia の URL")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prompt-only", action="store_true", help="LLMに渡すプロンプトを出力して終了")
    mode.add_argument("--from-json", metavar="FILE", help="手で生成したJSONを取り込む（- で標準入力）")
    parser.add_argument("--dry-run", action="store_true", help="保存せずに結果を表示")
    args = parser.parse_args()

    load_env()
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

    raw = BASE.read_bytes()
    data, version = json.loads(raw), data_version(raw)
    person_id, summary = auto_sessions.apply_extraction(data, extracted, name, url)
    auto_sessions.prepare_time_indices(data)
    print(f"{title} ({provider}): {summary}")
    for session in sorted((s for s in data["sessions"] if person_id in s["members"]), key=lambda s: s["startYear"]):
        place = next(l for l in data["locations"] if l["id"] == session["location"])
        print(f"  {session.get('category', ''):14} {session['startYear']:9.3f}-{session['endYear']:9.3f} {place['name']}")
    if args.dry_run:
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
