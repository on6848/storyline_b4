from benchmark_soseki import parse_gt_date, place_level, precision

assert parse_gt_date("1867-02-09") == (1867.10685, "day", False)
assert parse_gt_date("1867-02-15頃")[1:] == ("day", True)
assert parse_gt_date("1871年中頃") == (1871.5, "year", True)
assert parse_gt_date("1876-04")[1] == "month"
assert [precision(v) for v in (1903.0, 1903.16667, 1903.16712)] == ["year", "month", "day"]
row = {"現在の地名_番地": "東京都新宿区喜久井町1番地", "施設_名称": "夏目家生家", "当時の地名表記(大日本帝国〜)": ""}
assert place_level(row, ["アジア", "日本", "東京都", "新宿区", "喜久井町"]) == 3
assert place_level(row, ["アジア", "日本", "東京都", "文京区"]) == 1
london = {"現在の地名_番地": "6 Gower Street, Bloomsbury, London", "施設_名称": "", "当時の地名表記(大日本帝国〜)": ""}
assert place_level(london, ["ヨーロッパ", "イギリス", "イングランド", "大ロンドン"]) == 2
print("ok")
