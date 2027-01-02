-- 各年の内閣府一覧と日別の区分を照合する。第3項は前後とも祝日で、
-- 旧法で振替休日が優先された月曜日（例 1987-05-04）を除く。
with daily as (
    select *,
        lag(is_holiday) over (order by date) as previous_holiday,
        lead(is_holiday) over (order by date) as next_holiday
    from {{ ref('day') }}
),
expected as (
    select d.*, h.holiday_name as source_name,
        coalesce(h.holiday_name = '休日' and previous_holiday and next_holiday
            and (d.year >= 2007 or d.weekday_code <> 1), false) as bridge
    from daily d
    left join {{ ref('raw_holidays') }} h using (date)
)
select date
from expected
where year is distinct from year(date)
   or holiday_name is distinct from nullif(source_name, '休日')
   or is_holiday is distinct from (nullif(source_name, '休日') is not null)
   or is_citizens_holiday is distinct from bridge
   or is_substitute_holiday is distinct from (source_name = '休日' and not bridge)
   or is_weekday is distinct from (isodow(date) < 6 and source_name is null)
   or is_sat_sun_holiday is distinct from (isodow(date) >= 6 or source_name is not null)
union all
-- 年ごとに全日を収録し、内閣府の祝休日を取りこぼしていないこと。
select make_date(y, 1, 1)
from range(1955, 2028) as years(y)
left join daily on daily.year = y
group by y
having count(distinct date) <> dayofyear(make_date(y, 12, 31))
    or count(date) <> count(distinct date)
    or count(*) filter (where is_holiday or is_substitute_holiday or is_citizens_holiday)
        <> (select count(*) from {{ ref('raw_holidays') }} h where year(h.date) = y)
