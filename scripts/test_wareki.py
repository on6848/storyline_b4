import csv

from wareki import TABLE, lunar_to_gregorian, parse

# Dates fixed by contemporary records (both calendars printed), and the 天保暦 leap months.
ANCHORS = {"慶応3年1月5日": "1867-02-09", "明治元年11月1日": "1868-12-14", "明治2年3月16日": "1869-04-27",
           "明治元年9月8日": "1868-10-23", "慶応4年1月3日": "1868-01-27", "慶応3年10月14日": "1867-11-09",
           "慶応3年12月9日": "1868-01-03", "安政7年3月3日": "1860-03-24", "嘉永6年6月3日": "1853-07-08",
           "元治元年6月5日": "1864-07-08", "明治5年12月2日": "1872-12-31", "弘化元年1月1日": "1844-02-18",
           "明治6年1月1日": "1873-01-01", "明治二十九年四月十三日": "1896-04-13", "大正5年12月9日": "1916-12-09"}
for text, iso in ANCHORS.items():
    assert parse(text)["date"] == iso, (text, parse(text))
with TABLE.open(encoding="utf-8") as f:
    leaps = [(int(r["lunar_year"]), int(r["month"])) for r in csv.DictReader(f) if r["leap"] == "1"]
assert leaps == [(1846, 5), (1849, 4), (1852, 2), (1854, 7), (1857, 5), (1860, 3), (1862, 8), (1865, 5), (1868, 4), (1870, 10)], leaps
assert str(lunar_to_gregorian(1868, 4, 1, leap=True)) == "1868-05-22"

# The era date wins over a printed Gregorian year; precision, estimation and bounds.
assert parse("慶応3年1月5日（1867年2月9日）")["calendar"] == "tenpo"
r = parse("1871年中頃")
assert (r["date"], r["precision"], r["estimated"], r["earliest"], r["latest"]) == ("1871-07-01", "month", True, "1871-04-01", "1871-09-30")
assert parse("1876-04")["date"] == "1876-04" and parse("1876-04")["precision"] == "month"
assert parse("1873年頃")["estimated"] and parse("1873年頃")["precision"] == "year"
assert parse("1867-02-15頃")["earliest"] == "1867-02-08"
assert parse("明治3年春")["earliest"] == parse("明治3年1月1日")["date"]  # lunar spring is months 1-3
assert parse("明治元年閏4月")["precision"] == "month" and not parse("明治元年閏4月")["estimated"]
assert parse("天保3年")["calendar"] == "lunar" and parse("天保3年")["estimated"]  # pre-1844: year only
assert parse("不明") is None and parse(None) is None
# Wikipedia puts the era between year and month: still month / day precision, and lunar before 1873.
assert parse("1896年（明治29年）4月")["date"] == "1896-04" and parse("1896年（明治29年）4月")["precision"] == "month"
assert parse("1898年（明治31年）7月25日ごろ")["date"] == "1898-07-25" and parse("1898年（明治31年）7月25日ごろ")["estimated"]
assert parse("1868年（明治元年）11月1日")["date"] == "1868-12-14"
assert parse("1899年（明治32年）元日")["date"] == "1899-01-01"
# Spans and impossible dates do not crash: a year span reads as its first year, 13月 / 2月30日 as nothing.
assert parse("1847-1901")["date"] == "1847" and parse("1847年-1901年")["date"] == "1847"
assert parse("1880年13月") is None and parse("1880年2月30日") is None and parse("明治2年3月31日") is None
print("ok")
