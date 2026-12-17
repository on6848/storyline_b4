import json

import auto_sessions
import novel_sessions
from novel_sessions import chunks, clean, decode, project, run, scenes_of

AOZORA = """羅生門
芥川龍之介

-------------------------------------------------------
【テキスト中に現れる記号について】

《》：ルビ
-------------------------------------------------------

或日《あるひ》の暮方の事である。一人の下人《げにん》が、羅生門の下で雨やみを待っていた。

［＃５字下げ］二［＃「二」は中見出し］

下人は梯子《はしご》を上って、楼の上を覗《のぞ》いた。

底本：「羅生門・鼻・芋粥」角川文庫
入力：もぐら
"""

text = clean(decode(AOZORA.encode("cp932")))
assert "【テキスト中に現れる記号について》" not in text and "ルビ" not in text  # 凡例は落ちる
assert "底本" not in text and "入力：" not in text                            # 奥付は落ちる
assert "《" not in text and "［＃" not in text and "或日の暮方" in text        # ルビ・注記は落ちる
assert decode("あ".encode("utf-8")) == "あ"

# 段落の境界で切り、1段落が長すぎるときだけ字数で切る
parts = chunks("あ" * 30 + "\n\nい" * 1 + "\n\n" + "う" * 70, limit=50)
assert all(len(p) <= 50 for p in parts) and "".join(parts).count("う") == 70

# place は文字列1つでも配列でもよく、null・空・場所なし・人物なしの場面は捨てる
got = scenes_of({"scenes": [
    {"label": "門の下で雨やみを待つ", "place": ["京都", "羅生門", "門の下", "余り"], "members": ["下人"]},
    {"label": "", "place": "楼の上", "members": ["下人", "老婆"]},
    {"label": "言及だけ", "place": ["null", ""], "members": ["死人"]},
    {"label": "人物なし", "place": ["京都"], "members": []},
]})
assert [s["path"] for s in got] == [("京都", "羅生門", "門の下"), ("楼の上",)]
assert got[1]["label"] == "楼の上" and got[0]["members"] == ["下人"]

# 連続して場所も居合わせる人物も同じ場面は 1 場面にまとめ、人物・場所は出た順に並ぶ
replies = [
    {"scenes": [{"label": "雨やみを待つ", "place": ["京都", "羅生門", "門の下"], "members": ["下人"]},
                {"label": "まだ待つ", "place": ["京都", "羅生門", "門の下"], "members": ["下人"]}]},
    {"scenes": [{"label": "老婆と争う", "place": ["京都", "羅生門", "楼の上"], "members": ["下人", "老婆"]}]},
]
prompts = []
auto_sessions.extract = lambda prompt, system=None: (prompts.append(prompt), (replies[len(prompts) - 1], "stub"))[1]
events = list(run("あ" * 5950 + "\n\n" + "い" * 100, "羅生門"))
assert len(prompts) == 2 and "既知の人物（この表記をそのまま使う）: 下人" in prompts[1] and "直前の場面: 雨やみを待つ" in prompts[1]
state = events[-1]["result"]["maker"]
assert [s["label"] for s in state["scenes"]] == ["雨やみを待つ", "老婆と争う"]
assert [c["name"] for c in state["chars"]] == ["下人", "老婆"]
assert [(p["name"], p["parent"]) for p in state["places"]] == [("京都", None), ("羅生門", 1000), ("門の下", 1001), ("楼の上", 1001)]
assert state["cells"] == {"0": {"2000": 1002, "2001": 1003}, "1": {"2001": 1003}}
assert state["view"] == {"level": 2, "axis": "narr"} and state["levels"] == novel_sessions.LEVELS
assert json.loads(json.dumps(state))  # メーカーへそのまま渡せる

# 1区間が読み取れなくても残りは読み取り、全滅したときだけエラーにする
calls = {"n": 0}


def flaky(prompt, system=None):
    calls["n"] += 1
    if calls["n"] == 1:
        raise auto_sessions.HandOff("stub: 呼べなかった")
    return replies[1], "stub"


auto_sessions.extract = flaky
events = list(run("あ" * 5950 + "\n\n" + "い" * 100, "羅生門"))
assert events[-1]["warnings"] == ["1/2 区間を読み取れませんでした: stub: 呼べなかった"]
assert [c["name"] for c in events[-1]["result"]["maker"]["chars"]] == ["下人", "老婆"]

auto_sessions.extract = lambda prompt, system=None: (_ for _ in ()).throw(auto_sessions.HandOff("stub"))
assert "error" in list(run("あ" * 100, "羅生門"))[-1]
assert list(run("   ", "羅生門"))[-1]["error"] == "本文を読み取れませんでした。"

# 場所を1つも返さない応答でもプロジェクトは組み立てられる（levels は最低1段）
empty = project("無題", [], [], [])
assert empty["levels"] == ["大きい場所"] and empty["view"]["level"] == 0

print("ok")
