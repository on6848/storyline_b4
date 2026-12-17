"""小説のテキスト（青空文庫など）から Storyline可視化メーカーのプロジェクトを作る。

    python3 scripts/novel_sessions.py 羅生門.txt -o 羅生門.json   # メーカーの「JSONを読み込む」で開く
    python3 scripts/novel_sessions.py 羅生門.txt --prompt-only    # 1区間目のプロンプトだけ出力

本文を段落の境界で区間に分け、1区間ずつ LLM（auto_sessions.extract = codex exec → claude -p）に読ませ、
場面（場所・時刻・居合わせる人物の組が安定している区間）と各人物の所在地を取り出す。
人物名と場所の表記の揺れは、既知の名前の一覧を次の区間のプロンプトに渡して同じ表記を使わせることで抑える。
# ponytail: 既知の名前を渡す1パス方式。呼称の統合が崩れるなら、全区間の候補を集めてから割り当てる2パスにする
"""

import argparse
import json
import re
import sys
from pathlib import Path

import auto_sessions

PALETTE = ["#1F2328", "#3B7DD8", "#C9A800", "#9C5A2A", "#C8641E", "#2A9D8F", "#7A5CC2", "#9AA0A6", "#1F4E79", "#B3261E"]
LEVELS = ["大きい場所", "場所", "細かい場所"]
CHUNK = 6000  # 1回のLLM呼び出しに渡す本文の字数
RULE = re.compile(r"^[-－―—]{10,}$", re.M)  # 青空文庫の凡例を囲む罫線
SYSTEM = (
    "あなたは小説を読んで登場人物の所在を整理する熟練の注釈者です。"
    "人物・場所・場面は与えられた本文を唯一の根拠とし、本文に無いものを創作してはいけません。"
    "出力は有効なJSONのみとし、前置き・説明文・コードフェンスは一切含めないでください。"
)


def decode(data):
    """青空文庫のテキストは Shift_JIS、GitHub などで配られた写しは UTF-8。"""
    for encoding in ("utf-8", "cp932"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def clean(text):
    """青空文庫の凡例・奥付・ルビ・注記を落として本文だけにする。"""
    text = text.replace("\r\n", "\n")
    rules = [m.span() for m in RULE.finditer(text[:4000])]
    if len(rules) >= 2:
        text = text[:rules[0][0]] + "\n" + text[rules[1][1]:]
    text = re.split(r"\n底本[：:]", text)[0]
    text = re.sub(r"《[^》]*》|［＃[^］]*］|[｜|]", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def chunks(text, limit=CHUNK):
    """段落の境界で区間に分ける。1段落が limit を超えるときだけ字数で切る。"""
    out, cur = [], ""
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        if cur and len(cur) + len(para) > limit:
            out.append(cur)
            cur = ""
        cur = (cur + "\n\n" + para) if cur else para
        while len(cur) > limit:
            out.append(cur[:limit])
            cur = cur[limit:]
    if cur:
        out.append(cur)
    return out


def build_prompt(part, index, total, title, chars, paths, last):
    known = ""
    if chars:
        known += "既知の人物（この表記をそのまま使う）: " + "、".join(chars) + "\n"
    if paths:
        known += "既知の場所: " + " / ".join(">".join(p) for p in paths) + "\n"
    if last:
        known += "直前の場面: " + last + "\n"
    return (
        f"小説: {title}（本文を{total}区間に分けたうちの第{index}区間）\n\n"
        "下の本文だけを根拠に、場面ごとの登場人物の所在を1つのJSONにまとめてください。\n"
        "1. 場面: 場所・時刻・居合わせる人物の組が安定している区間を1場面にする。"
        "人物の入退場、場所の移動、時間の飛躍で場面を分ける。話題が変わるだけ、人物の名が出てくるだけでは分けない。\n"
        "2. place: その場面の場所を大きい順の配列で書く（最大3要素）。"
        "同じ場所に居合わせたかどうかを判断できる粒度（部屋・楼の上・船室など）まで入れる。"
        "例: [\"京都\", \"羅生門\", \"楼の上\"]、[\"東京\", \"下宿\", \"私の部屋\"]。本文に無い地名・建物を創作しない。\n"
        "3. members: その場面に実際に居る人物の名前だけを並べる。"
        "本文で言及されただけの人物、手紙・電話・伝聞の相手は入れない。"
        "居るかどうか本文から判断できない人物は入れない（不明のまま空けておく）。\n"
        "4. 人物名: 既知の人物は下の一覧の表記を一字一句そのまま使う。"
        "姓だけの呼び方・敬称・あだ名は同じ人物にまとめる。"
        "一人称の語り手は、固有名が本文にあればその名、無ければ「語り手（私）」とする。\n"
        "5. 場面は本文に出てくる順に並べ、label にその場面の内容を15字以内で書く。\n\n"
        '出力形式: {"scenes": [{"label": "下人が門の下で雨やみを待つ", "place": ["京都", "羅生門", "門の下"], "members": ["下人"]}]}\n\n'
        + known + "\n本文:\n" + part
    )


def scenes_of(extracted):
    """LLMの応答から場面の列を取り出す。place は最大3要素の文字列の配列、members は人物名の配列。"""
    out = []
    for scene in extracted.get("scenes") or []:
        if not isinstance(scene, dict):
            continue
        place = scene.get("place")
        place = [place] if isinstance(place, str) else place
        path = tuple(str(x).strip() for x in (place or []) if isinstance(x, (str, int)) and str(x).strip() and str(x).strip().lower() != "null")[:3]
        members = [str(m).strip() for m in (scene.get("members") or []) if str(m).strip()]
        if not path or not members:
            continue
        out.append({"label": str(scene.get("label") or "").strip()[:30] or ">".join(path), "path": path, "members": members})
    return out


def project(title, scenes, chars, paths):
    """メーカーのプロジェクト（places の木・chars・scenes・cells）に組み立てる。"""
    place_id, places = {}, []
    for path in paths:
        parent = None
        for depth in range(len(path)):
            key = path[:depth + 1]
            if key not in place_id:
                place_id[key] = 1000 + len(place_id)
                places.append({"id": place_id[key], "name": key[-1], "parent": parent})
            parent = place_id[key]
    char_id = {name: i for i, name in enumerate(chars)}
    state = {
        "title": title,
        "levels": LEVELS[:max((len(p) for p in paths), default=1)],
        "view": {"level": max((len(p) for p in paths), default=1) - 1, "axis": "narr"},
        "places": places,
        "scenes": [{"id": 2000 + i, "label": s["label"], "time": str(i + 1)} for i, s in enumerate(scenes)],
        "chars": [{"id": char_id[name], "name": name, "color": PALETTE[i % len(PALETTE)]} for i, name in enumerate(chars)],
        "cells": {},
        "next": 9000,
    }
    for i, scene in enumerate(scenes):
        for name in scene["members"]:
            state["cells"].setdefault(str(char_id[name]), {})[str(2000 + i)] = place_id[scene["path"]]
    return state


def run(text, title):
    """進捗のイベントを順に返す。最後のイベントがメーカーのプロジェクト（result）。"""
    parts = chunks(clean(text))
    if not parts:
        yield {"error": "本文を読み取れませんでした。"}
        return
    yield {"step": "split", "status": "done", "detail": f"本文 {sum(len(p) for p in parts)}字 を {len(parts)}区間に分割"}
    scenes, chars, paths, warnings = [], [], [], []
    for index, part in enumerate(parts, 1):
        yield {"step": f"part{index}", "status": "active", "detail": f"{index}/{len(parts)} 区間を読み取り中"}
        last = ""
        if scenes:
            last = scenes[-1]["label"] + "（" + ">".join(scenes[-1]["path"]) + "：" + "、".join(scenes[-1]["members"]) + "）"
        prompt = build_prompt(part, index, len(parts), title, chars, paths, last)
        try:
            extracted, provider = auto_sessions.extract(prompt, SYSTEM)
        except Exception as error:  # 1区間だけ失敗しても残りは読み取る
            warnings.append(f"{index}/{len(parts)} 区間を読み取れませんでした: {error}")
            yield {"step": f"part{index}", "status": "done", "detail": warnings[-1]}
            continue
        got = scenes_of(extracted)
        for scene in got:
            for name in scene["members"]:
                if name not in chars:
                    chars.append(name)
            if scene["path"] not in paths:
                paths.append(scene["path"])
            prev = scenes[-1] if scenes else None
            if prev and prev["path"] == scene["path"] and set(prev["members"]) == set(scene["members"]):
                continue  # 場所も居合わせる人物も変わらない場面は前の場面に含める
            scenes.append(scene)
        yield {"step": f"part{index}", "status": "done", "detail": f"{provider}: 場面{len(got)}件・人物{len(chars)}人"}
    if not scenes:
        yield {"error": "場面を取り出せませんでした。" + ("\n" + "\n".join(warnings) if warnings else "")}
        return
    yield {"result": {"maker": project(title, scenes, chars, paths)}, "warnings": warnings,
           "detail": f"場面{len(scenes)}件・人物{len(chars)}人・場所{len(paths)}件"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", help="小説のテキストファイル（青空文庫のテキスト、UTF-8 または Shift_JIS）")
    parser.add_argument("-o", "--output", help="書き出すJSON（既定: 入力と同じ名前の .json）")
    parser.add_argument("--title", help="プロジェクト名（既定: ファイル名）")
    parser.add_argument("--prompt-only", action="store_true", help="1区間目のプロンプトを出力して終了")
    args = parser.parse_args()

    path = Path(args.file)
    text = clean(decode(path.read_bytes()))
    title = args.title or path.stem
    if args.prompt_only:
        print(auto_sessions.handoff_prompt(build_prompt(chunks(text)[0], 1, len(chunks(text)), title, [], [], "")))
        return 0
    result = None
    for event in run(text, title):
        if "error" in event:
            print(event["error"], file=sys.stderr)
            return 2
        if "result" in event:
            result = event["result"]
            print(event["detail"])
            for warning in event["warnings"]:
                print(f"  確認: {warning}")
        else:
            print(f"[{event['step']}] {event['detail']}", flush=True)
    out = Path(args.output or path.with_suffix(".json").name)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"書き出しました: {out}（メーカーの「JSONを読み込む」で開く）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
