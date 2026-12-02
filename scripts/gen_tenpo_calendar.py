"""Generate dataset/tenpo_calendar.csv: the first Gregorian day of every 天保暦 month, 1844-1872.

天保暦 (in force 天保15年/1844 until 明治5年12月2日/1872-12-31) is 定朔定気: a month starts on the
day of the true new moon, and is numbered by the 中気 (principal solar term) it contains; a month without
one is a leap month (閏) named after the month before it. Days are reckoned in Kyoto local mean time.

New moons follow Meeus, Astronomical Algorithms ch. 49; solar longitude ch. 25 (≈0.01°, about 15 min).
ponytail: a month whose new moon or 中気 falls within minutes of Kyoto midnight could be off by one day;
check flagged rows against the NAOJ 暦象年表 and edit the CSV by hand if one is wrong.
Run once: python3 scripts/gen_tenpo_calendar.py
"""

import csv
import math
from datetime import date, timedelta
from pathlib import Path

KYOTO = (135 + 46 / 60) / 360  # local mean time offset from UT, in days
DELTA_T = 7 / 86400  # TT - UT around 1860, in days
OUT = Path(__file__).resolve().parents[1] / "dataset" / "tenpo_calendar.csv"


def new_moon(k):
    """JDE (TT) of new moon number k (k=0 near 2000-01-06), Meeus 49."""
    T = k / 1236.85
    jde = 2451550.09766 + 29.530588861 * k + 0.00015437 * T**2 - 0.00000015 * T**3 + 0.00000000073 * T**4
    E = 1 - 0.002516 * T - 0.0000074 * T**2
    M = math.radians(2.5534 + 29.10535670 * k - 0.0000014 * T**2 - 0.00000011 * T**3)
    Mp = math.radians(201.5643 + 385.81693528 * k + 0.0107582 * T**2 + 0.00001238 * T**3 - 0.000000058 * T**4)
    F = math.radians(160.7108 + 390.67050284 * k - 0.0016118 * T**2 - 0.00000227 * T**3 + 0.000000011 * T**4)
    O = math.radians(124.7746 - 1.56375588 * k + 0.0020672 * T**2 + 0.00000215 * T**3)
    jde += (-0.40720 * math.sin(Mp) + 0.17241 * E * math.sin(M) + 0.01608 * math.sin(2 * Mp) + 0.01039 * math.sin(2 * F)
            + 0.00739 * E * math.sin(Mp - M) - 0.00514 * E * math.sin(Mp + M) + 0.00208 * E * E * math.sin(2 * M)
            - 0.00111 * math.sin(Mp - 2 * F) - 0.00057 * math.sin(Mp + 2 * F) + 0.00056 * E * math.sin(2 * Mp + M)
            - 0.00042 * math.sin(3 * Mp) + 0.00042 * E * math.sin(M + 2 * F) + 0.00038 * E * math.sin(M - 2 * F)
            - 0.00024 * E * math.sin(2 * Mp - M) - 0.00017 * math.sin(O) - 0.00007 * math.sin(Mp + 2 * M)
            + 0.00004 * math.sin(2 * Mp - 2 * F) + 0.00004 * math.sin(3 * M) + 0.00003 * math.sin(Mp + M - 2 * F)
            + 0.00003 * math.sin(2 * Mp + 2 * F) - 0.00003 * math.sin(Mp + M + 2 * F) + 0.00003 * math.sin(Mp - M + 2 * F)
            - 0.00002 * math.sin(Mp - M - 2 * F) - 0.00002 * math.sin(3 * Mp + M) + 0.00002 * math.sin(4 * Mp))
    A = [299.77 + 0.107408 * k - 0.009173 * T**2, 251.88 + 0.016321 * k, 251.83 + 26.651886 * k, 349.42 + 36.412478 * k,
         84.66 + 18.206239 * k, 141.74 + 53.303771 * k, 207.14 + 2.453732 * k, 154.84 + 7.306860 * k, 34.52 + 27.261239 * k,
         207.19 + 0.121824 * k, 291.34 + 1.844379 * k, 161.72 + 24.198154 * k, 239.56 + 25.513099 * k, 331.55 + 3.592518 * k]
    C = [0.000325, 0.000165, 0.000164, 0.000126, 0.000110, 0.000062, 0.000060, 0.000056, 0.000047, 0.000042, 0.000040, 0.000037, 0.000035, 0.000023]
    return jde + sum(c * math.sin(math.radians(a)) for c, a in zip(C, A))


def sun_longitude(jde):
    """Apparent solar longitude in degrees, Meeus 25 (low accuracy)."""
    T = (jde - 2451545.0) / 36525
    L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T**2
    M = math.radians(357.52911 + 35999.05029 * T - 0.0001537 * T**2)
    C = (1.914602 - 0.004817 * T - 0.000014 * T**2) * math.sin(M) + (0.019993 - 0.000101 * T) * math.sin(2 * M) + 0.000289 * math.sin(3 * M)
    omega = math.radians(125.04 - 1934.136 * T)
    return (L0 + C - 0.00569 - 0.00478 * math.sin(omega)) % 360


def local_day(jde):
    """The Kyoto civil date containing the instant (JDE in TT)."""
    jd = jde - DELTA_T + KYOTO + 0.5
    return date(2000, 1, 1) + timedelta(days=math.floor(jd) - 2451545)


def term_day(longitude, near_jde):
    """Kyoto date when the sun reaches the longitude (Newton steps from a nearby time)."""
    jde = near_jde
    for _ in range(50):
        diff = (longitude - sun_longitude(jde) + 180) % 360 - 180
        jde += diff / 360 * 365.2422
        if abs(diff) < 1e-7:
            break
    return local_day(jde)


def months(first_year=1843, last_year=1873):
    """(start date, month number, leap) for every lunation from first_year to last_year."""
    k0 = math.floor((first_year - 2000) * 12.3685) - 1
    starts = []
    k = k0
    while True:
        day = local_day(new_moon(k))
        if day.year > last_year:
            break
        starts.append(day)
        k += 1
    # 中気 at 30° steps: 雨水 330° -> month 1, 春分 0° -> 2, ..., 冬至 270° -> 11, 大寒 300° -> 12.
    terms = []
    for year in range(first_year - 1, last_year + 2):
        for i in range(12):
            lon = (330 + 30 * i) % 360
            near = 2451545.0 + (year - 2000) * 365.2422 + ((lon - 280) % 360) / 360 * 365.2422
            terms.append((term_day(lon, near), i + 1))
    terms.sort()
    contains = [[m for d, m in terms if start <= d < end] for start, end in zip(starts, starts[1:])]
    # 二至二分 pin the numbering: 春分 is in month 2, 夏至 5, 秋分 8, 冬至 11. A quarter with 4 lunations
    # gets one leap month, the first one in it without a 中気 (this settles the 定気 cases where one
    # month holds two 中気 and its neighbour none, e.g. 嘉永4-5年 and 明治3年).
    anchors = [i for i, inside in enumerate(contains) if any(m in (2, 5, 8, 11) for m in inside)]
    numbering = {}
    for a, b in zip(anchors, anchors[1:]):
        month = next(m for m in contains[a] if m in (2, 5, 8, 11))
        numbering[a] = (month, False)
        leap_at = next((i for i in range(a + 1, b) if not contains[i]), a + 1) if b - a == 4 else None
        for i in range(a + 1, b):
            if i == leap_at:
                numbering[i] = (month, True)
            else:
                month = month % 12 + 1
                numbering[i] = (month, False)
    return [(starts[i], m, leap, len(contains[i]) > 1) for i, (m, leap) in sorted(numbering.items())]


def main():
    rows, lunar_year = [], None
    for start, month, leap, two_terms in months():
        if month == 1 and not leap:
            lunar_year = start.year
        if lunar_year is None or not 1844 <= lunar_year <= 1872:
            continue
        rows.append({"lunar_year": lunar_year, "month": month, "leap": int(leap), "first_day": start.isoformat(),
                     "note": "two 中気" if two_terms else ""})
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["lunar_year", "month", "leap", "first_day", "note"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} months -> {OUT}")
    print("leap months:", [(r["lunar_year"], r["month"]) for r in rows if r["leap"]])


if __name__ == "__main__":
    main()
