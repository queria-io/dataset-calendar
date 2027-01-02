# 日本の暦

1955 年から 2027 年までの日本の暦を 1 日 1 行にまとめ、祝日・振替休日・国民の休日・曜日・会計年度・和暦・旧暦・六曜を付けたデータセットです。営業日数の計算や、日付の列を持つテーブルとの結合に使えます。

## 出典と利用条件

- [内閣府「国民の祝日について」](https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html)の祝日データを加工して作成しています（CC BY、出典: 内閣府）
- 日付は DuckDB の generate_series で生成しています
- 旧暦と六曜は、天体暦ライブラリ [PyEphem](https://rhodesmill.org/pyephem/) で求めた朔と中気から天保暦の規則で計算しています。2004〜2027 年の朔 297 件と中気 288 件は、[国立天文台の暦要項](https://eco.mtk.nao.ac.jp/koyomi/yoko/)の時刻と 1 分以内で一致することを確かめています

## テーブル

`calendar.day` は 1955-01-01 から 2027-12-31 までの 26,663 日を 1 日 1 行で持ちます。

| 列 | 内容 |
| --- | --- |
| `date` | 日付（主キー） |
| `year` / `month` / `day` | 年 / 月 / 日 |
| `weekday_code` / `weekday` | 曜日コード（ISO 8601、月曜=1〜日曜=7） / 曜日名 |
| `is_holiday` / `holiday_name` | 国民の祝日か / 祝日名（祝日でなければ NULL） |
| `is_substitute_holiday` | 振替休日か（祝日法第 3 条第 2 項。内閣府の一覧にない日は NULL） |
| `is_citizens_holiday` | 国民の休日か（同条第 3 項） |
| `is_sat` / `is_sun` / `is_sat_sun` | 土曜 / 日曜 / 土日か |
| `is_sat_sun_holiday` | 土曜・日曜・祝日・振替休日・国民の休日のいずれか |
| `is_weekday` | 土日祝でない日か |
| `fiscal_year` / `fiscal_quarter` | 会計年度（4 月始まり） / 四半期（Q1=4〜6 月） |
| `wareki_era` / `wareki_year` / `wareki_label` | 元号 / 和暦年 / 表記（例: 令和2年） |
| `lunar_month` / `lunar_day` | 旧暦の月（1〜12） / 日（1〜30）。閏月は前の月と同じ数 |
| `is_lunar_leap_month` | 旧暦の閏月か |
| `rokuyo` | 六曜（大安・赤口・先勝・友引・先負・仏滅） |

## 使い方

2025 年度の平日の日数を数える:

```sql
SELECT count(*) AS weekdays
FROM calendar.calendar.day
WHERE fiscal_year = 2025 AND is_weekday;
```

大安の日の件数を月別に数える:

```sql
SELECT month, count(*) AS taian_days
FROM calendar.calendar.day
WHERE year = 2026 AND rokuyo = '大安'
GROUP BY month
ORDER BY month;
```

営業日の数え方は [営業日・祝日を SQL で扱う](docs/business-days.md) にあります。

## 注意

- `is_holiday` は国民の祝日だけで、振替休日・国民の休日を含みません。休日かどうかは `is_sat_sun_holiday` で判定してください
- 年末年始などの企業の休業日は含みません
- 旧暦は月の数を冬至の月から数える天保暦の規則で決めています。六曜は旧暦の月と日の和を 6 で割った余りで決め、閏月は前の月と同じ数で数えます
- 2027 年より後の日付はありません

## 修正履歴

2027-01-02 に `is_substitute_holiday` の判定を修正しました。内閣府 CSV の「休日」をすべて振替休日としていたため、1955〜2027 年のうち 20 日が誤って true でした。この 20 日は `is_citizens_holiday` が true になります。`is_weekday` と `is_sat_sun_holiday` の値は変わりません。

## ライセンス

このリポジトリのコードのライセンスは [MIT](LICENSE.md) です。データには適用されません。データの利用条件は、出典の説明を確認してください。
