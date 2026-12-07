-- 旧暦の月初と閏月の既知の日付（朔の時刻は国立天文台の暦要項と照合済み）。値が違う行を返す
with expected(date, lunar_month, lunar_day, is_lunar_leap_month, rokuyo) as (
    values
        (DATE '2020-01-25', 1, 1, false, '先勝'),
        (DATE '2023-01-22', 1, 1, false, '先勝'),
        (DATE '2023-03-22', 2, 1, true, '友引'),
        (DATE '2024-02-10', 1, 1, false, '先勝'),
        (DATE '2025-07-25', 6, 1, true, '赤口'),
        (DATE '2026-02-17', 1, 1, false, '先勝'),
        (DATE '2027-02-07', 1, 1, false, '先勝')
)
select e.date
from expected e
left join {{ ref('day') }} d on d.date = e.date
where d.lunar_month is distinct from e.lunar_month
   or d.lunar_day is distinct from e.lunar_day
   or d.is_lunar_leap_month is distinct from e.is_lunar_leap_month
   or d.rokuyo is distinct from e.rokuyo
