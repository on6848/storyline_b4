"""Score a person's sessions in the dataset against a hand-verified chronology CSV (default: 夏目漱石).

Each benchmark row is matched to the overlapping session whose place agrees best, and graded on
place depth (施設/町字 > 市区町村 > 都道府県・国 > miss) and start/end error in days.
Run: python3 scripts/benchmark_soseki.py [dataset.json] [benchmark.csv] [person name]
"""

import csv
import re
import sys
from pathlib import Path

import json

from article_import import decimal_year

ROOT = Path(__file__).resolve().parents[1]
CATEGORY = {"居住地": "residence", "通学先": "education", "勤務先": "employment", "学術・聴講先": "education", "滞在先": "travel_retreat"}
ALIASES = {"ロンドン": "London", "大ロンドン": "London", "ブルームズベリー": "Bloomsbury"}
LEVELS = ["miss", "国・都道府県", "市区町村", "町字・施設"]
DAY = 1 / 365.25


def parse_gt_date(text):
    """'1867-02-15頃' / '1871年中頃' / '1873年頃' / '1876-04' -> (decimal year, precision, approximate)."""
    approx = "頃" in text
    m = re.match(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", text)
    year, month, day = (int(x) if x else None for x in m.groups())
    if "中頃" in text:
        return year + 0.5, "year", True
    return decimal_year(year, month, day), "day" if day else "month" if month else "year", approx


def precision(value):
    """The precision a decimal year was stored at (the dataset keeps no precision field)."""
    frac = value - int(value)
    if abs(frac) < 1e-5:
        return "year"
    return "month" if abs(frac * 12 - round(frac * 12)) < 1e-3 else "day"


def place_level(row, path):
    """How deep the session's modernPath agrees with the benchmark address (slots: 2 都道府県, 3 市区町村, 4 町字, 5 施設)."""
    text = " ".join([row["現在の地名_番地"], row["施設_名称"], row["当時の地名表記(大日本帝国〜)"]])
    hit = lambda name: (re.sub(r"（.*）$", "", name) in text or ALIASES.get(name, "\0") in text)
    domestic = path[1:2] == ["日本"]
    level = 0
    for depth, name in enumerate(path[2:], start=2):
        if not hit(name) and not (not domestic and depth == 2):  # foreign slot 2 (イングランド) is not in the CSV
            break
        level = 1 if depth == 2 else 2 if depth == 3 else 3
    return level


def score(data, rows, person_name):
    person = next(p for p in data["characters"] if p["name"] == person_name)
    paths = {loc["id"]: loc.get("modernPath", [loc["name"]]) for loc in data["locations"]}
    history = {loc["id"]: loc.get("historicalName") for loc in data["locations"]}
    sessions = [s for s in data["sessions"] if person["id"] in s["members"]]
    results = []
    for row in rows:
        start, start_prec, start_approx = parse_gt_date(row["期間_開始(新暦)"])
        end, end_prec, _ = parse_gt_date(row["期間_終了(新暦)"])
        kind = CATEGORY[re.sub(r"[（(].*", "", row["区分"])]
        best = None
        for s in sessions:
            overlap = min(end, s["endYear"]) - max(start, s["startYear"])
            if overlap <= 0:
                continue
            iou = overlap / (max(end, s["endYear"]) - min(start, s["startYear"]))
            key = (s.get("category") == kind, place_level(row, paths[s["location"]]), iou)
            best = max(best, (key, s), key=lambda b: b[0]) if best else (key, s)
        same_kind, level, iou = best[0] if best else (False, 0, 0)
        s = best[1] if best else None
        results.append({
            "row": row, "kind": kind, "level": level, "sameKind": same_kind, "iou": iou,
            "path": " > ".join(paths[s["location"]][2:]) if s else "",
            "historicalName": history[s["location"]] if s else None,
            "startDays": (s["startYear"] - start) / DAY if s else None,
            "endDays": (s["endYear"] - end) / DAY if s else None,
            "gtPrecision": start_prec, "precision": (s.get("startPrecision") or precision(s["startYear"])) if s else None,
        })
    return results


def report(results):
    n = len(results)
    print(f"{'GT開始':<12}{'区分':<14}{'GT施設':<24}{'抽出 modernPath':<36}{'深さ':<8}{'Δ開始(日)':>9}{'Δ終了(日)':>9}")
    for r in results:
        fmt = lambda d: "" if d is None else f"{d:+.0f}"
        print(f"{r['row']['期間_開始(新暦)']:<12}{r['row']['区分']:<14}{r['row']['施設_名称'][:12]:<24}{r['path'][:24]:<36}"
              f"{LEVELS[r['level']]:<8}{fmt(r['startDays']):>9}{fmt(r['endDays']):>9}")
    matched = [r for r in results if r["level"]]
    errors = sorted(abs(r["startDays"]) for r in matched)
    within = lambda days: sum(1 for r in matched if abs(r["startDays"]) <= days and abs(r["endDays"]) <= days)
    print(f"\nrows {n}")
    for level in (3, 2, 1, 0):
        print(f"  place {LEVELS[level]:<10} {sum(1 for r in results if r['level'] == level):>3}")
    print(f"  category agrees           {sum(1 for r in matched if r['sameKind']):>3} / {len(matched)}")
    print(f"  start+end within 7 / 31 / 365 days: {within(7)} / {within(31)} / {within(365)} of {len(matched)}")
    print(f"  median |start error| {errors[len(errors) // 2]:.0f} days" if errors else "")
    print(f"  GT day-precision starts {sum(1 for r in results if r['gtPrecision'] == 'day')}, "
          f"matched sessions stored at day precision {sum(1 for r in matched if r['precision'] == 'day')}")
    return {"rows": n, "facility": sum(1 for r in results if r["level"] == 3), "miss": sum(1 for r in results if r["level"] == 0)}


if __name__ == "__main__":
    dataset = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dataset" / "bungo_relationships.json"
    bench = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "dataset" / "benchmark" / "natsume_soseki_locations.csv"
    name = sys.argv[3] if len(sys.argv) > 3 else "夏目漱石"
    with open(bench, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    report(score(json.loads(dataset.read_text(encoding="utf-8")), rows, name))
