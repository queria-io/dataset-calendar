"""旧暦（天保暦の規則）の日付と六曜を計算する。

朔（新月）と中気（太陽黄経が 30 度の倍数になる時刻）を天体暦ライブラリ ephem で求め、
日本標準時（JST）の日付に直して旧暦の月と閏月を決める。

月の数え方は天保暦の規則に従う。
- 冬至を含む月を11月、春分を含む月を2月、夏至を含む月を5月、秋分を含む月を8月とする
- 冬至の月から次の冬至の月までが13か月ある年は、その間で最初に中気を含まない月を閏月とし、
  月の数は前の月と同じにする
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta

import ephem

_JD_OF_EPHEM_ZERO = 2415020.0  # ephem の日付 0 に当たるユリウス日（1899-12-31 12:00 UT）
_JD_UNIX_EPOCH = 2440587.5  # 1970-01-01T00:00:00Z のユリウス日
_JST = 9 / 24


def _to_jst_days(ephem_date: float) -> float:
    """ephem の日付（世界時）を、JST の 1970-01-01 0:00 からの経過日数にする。"""
    return float(ephem_date) + _JD_OF_EPHEM_ZERO - _JD_UNIX_EPOCH + _JST


def _from_jst_days(jst_days: float) -> float:
    return jst_days - _JST + _JD_UNIX_EPOCH - _JD_OF_EPHEM_ZERO


def jst_date(jst_days: float) -> date:
    return date(1970, 1, 1) + timedelta(days=math.floor(jst_days))


def jst_clock(jst_days: float) -> str:
    minutes = round((jst_days - math.floor(jst_days)) * 1440)
    d = jst_date(jst_days) + timedelta(days=minutes // 1440)
    minutes %= 1440
    return f"{d.isoformat()} {minutes // 60:02d}:{minutes % 60:02d}"


def new_moons_jst_days(start: date, end: date) -> list[float]:
    """start から end までの朔を JST の経過日数で返す。"""
    x = ephem.Date(start.isoformat().replace("-", "/"))
    last = ephem.Date(end.isoformat().replace("-", "/"))
    result = []
    while True:
        x = ephem.next_new_moon(x)
        if x > last:
            return result
        result.append(_to_jst_days(x))


def _sun_longitude(ephem_date: float) -> float:
    """太陽の見かけの黄経（度）。"""
    sun = ephem.Sun(ephem_date)
    ecliptic = ephem.Ecliptic(ephem.Equatorial(sun.g_ra, sun.g_dec, epoch=ephem_date), epoch=ephem_date)
    return math.degrees(float(ecliptic.lon)) % 360


def solar_longitude_jst_days(target_deg: float, near_jst_days: float) -> float:
    """太陽の見かけの黄経が target_deg になる時刻を、near_jst_days の近くで求める。"""
    x = _from_jst_days(near_jst_days)
    for _ in range(30):
        diff = (target_deg - _sun_longitude(x) + 180) % 360 - 180
        x += diff / 360 * 365.2422
        if abs(diff) < 1e-9:
            break
    return _to_jst_days(x)


# --- 旧暦 ---


@dataclass(frozen=True)
class Lunar:
    month: int
    day: int
    is_leap_month: bool


def _first_jst_days(year: int) -> float:
    return (date(year, 1, 1) - date(1970, 1, 1)).days


def build(start: date, end: date) -> tuple[dict[date, Lunar], list[str]]:
    """start〜end の各日の旧暦を返す。2つ目の戻り値は日付境界に近い天文イベントの注意書き。"""
    # 範囲の前後に余裕を持たせる。月の数は冬至（11月）から数えるので前年の冬至より前から始める
    new_moons = new_moons_jst_days(date(start.year - 1, 11, 1), date(end.year + 2, 3, 1))
    month_starts = [jst_date(x) for x in new_moons]

    # 中気は黄経 0, 30, ..., 330 度。各朔の間にいつ起こるかを日付で持つ
    notes: list[str] = []
    cho_ki: list[tuple[date, int]] = []  # (日付, 黄経 / 30)
    x = _first_jst_days(start.year - 1)
    last = _first_jst_days(end.year + 2)
    while x < last:
        lon = _sun_longitude(_from_jst_days(x))
        step = int(lon // 30)
        target = ((step + 1) * 30) % 360
        t = solar_longitude_jst_days(target, x + 1)
        cho_ki.append((jst_date(t), target // 30))
        _note_if_near_midnight(notes, "中気", t)
        x = t + 1

    for x in new_moons:
        _note_if_near_midnight(notes, "朔", x)

    # 冬至（黄経 270 度）を含む月を11月とし、次の冬至の月までを順に数える。
    # 冬至の月から次の冬至の月までが13か月ある年だけ、その間で最初に中気を含まない月を閏月にする。
    # 1つの月に中気が2つある年（1965年など）は12か月で、閏月は無い。
    n = len(month_starts) - 1
    has_cho_ki = [False] * n
    winter = []
    for i in range(n):
        s_, nxt = month_starts[i], month_starts[i + 1]
        inside = [lng for d, lng in cho_ki if s_ <= d < nxt]
        has_cho_ki[i] = bool(inside)
        if 9 in inside:
            winter.append(i)

    months: list[tuple[date, date, int, bool]] = []  # (朔日, 次の朔日, 月, 閏か)
    for w, w_next in zip(winter, winter[1:]):
        span = w_next - w
        if span not in (12, 13):
            raise ValueError(f"冬至の月の間隔が想定外: {month_starts[w]} から {span} か月")
        leap_index = None
        if span == 13:
            leap_index = next((i for i in range(w + 1, w_next) if not has_cho_ki[i]), None)
            if leap_index is None:
                raise ValueError(f"13か月の間に中気を含まない月が無い: {month_starts[w]}")
        number = 11
        for i in range(w, w_next):
            if i == leap_index:
                months.append((month_starts[i], month_starts[i + 1], number, True))
                continue
            if i != w:
                number = number % 12 + 1
            months.append((month_starts[i], month_starts[i + 1], number, False))

    result: dict[date, Lunar] = {}
    for s, nxt, number, leap in months:
        d = s
        while d < nxt:
            if start <= d <= end:
                result[d] = Lunar(number, (d - s).days + 1, leap)
            d += timedelta(days=1)
    return result, notes


def _note_if_near_midnight(notes: list[str], kind: str, jst_days: float) -> None:
    frac = jst_days - math.floor(jst_days)
    margin_min = min(frac, 1 - frac) * 1440
    if margin_min < 2:
        notes.append(f"{kind} {jst_clock(jst_days)} は日付の境界から {margin_min:.1f} 分")
