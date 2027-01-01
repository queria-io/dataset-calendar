"""祝日 CSV 取得 + 旧暦の計算 + dbt ビルド + メタデータ生成パイプライン。"""

import csv
import os
import urllib.request
from datetime import date
from pathlib import Path

import kyureki

CSV_URL = "https://www8.cao.go.jp/chosei/shukujitsu/syukujitsu.csv"
WORK_DIR = Path(".queria")
CSV_PATH = WORK_DIR / "holidays.csv"
KYUREKI_PATH = WORK_DIR / "kyureki.csv"
KYUREKI_START = date(1955, 1, 1)
KYUREKI_END = date(2027, 12, 31)


def prepare_inputs():
    _download_holidays()
    _write_kyureki()


def inputs():
    return {"raw_holidays": CSV_PATH, "raw_kyureki": KYUREKI_PATH}


def main() -> None:
    from dbt.cli.main import dbtRunner

    if os.getenv("FDL_DBT_PREPARED") != "1":
        prepare_inputs()
    dbt = dbtRunner()

    result = dbt.invoke(["deps"])
    if not result.success:
        raise SystemExit("dbt deps failed")

    selected = None
    if Path("shared/scripts/dbt_select.py").exists():
        from shared.scripts.dbt_select import selection

        selected = selection(inputs())
    print("dbt selection:", selected if selected is not None else "all")
    if selected != []:
        args = ["--select", *selected] if selected else []
        if not dbt.invoke(["run", *args]).success:
            raise SystemExit("dbt run failed")

    result = dbt.invoke(["test"])
    if not result.success:
        raise SystemExit("dbt test failed")

    result = dbt.invoke(["docs", "generate"])
    if not result.success:
        raise SystemExit("dbt docs generate failed")


def _download_holidays() -> None:
    """内閣府の祝日 CSV をダウンロードし UTF-8 に変換して保存する。"""
    WORK_DIR.mkdir(exist_ok=True)
    with urllib.request.urlopen(CSV_URL) as resp:
        data = resp.read()
    text = data.decode("cp932")
    CSV_PATH.write_text(text, encoding="utf-8")
    lines = text.strip().splitlines()
    print(f"  holidays.csv: {len(lines) - 1} holidays downloaded")


def _write_kyureki() -> None:
    """カレンダーの全期間の旧暦（月・日・閏月）を計算して保存する。"""
    lunar, notes = kyureki.build(KYUREKI_START, KYUREKI_END)
    days = (KYUREKI_END - KYUREKI_START).days + 1
    if len(lunar) != days:
        raise SystemExit(f"旧暦が {len(lunar)} 日分しか無い（期待 {days} 日）")
    WORK_DIR.mkdir(exist_ok=True)
    with KYUREKI_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "lunar_month", "lunar_day", "is_lunar_leap_month"])
        for d in sorted(lunar):
            v = lunar[d]
            writer.writerow([d.isoformat(), v.month, v.day, str(v.is_leap_month).lower()])
    print(f"  kyureki.csv: {len(lunar)} days calculated")
    for note in notes:
        print(f"  note: {note}")


if __name__ == "__main__":
    main()
