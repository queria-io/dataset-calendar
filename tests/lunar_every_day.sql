-- 旧暦の月と日と六曜が全日に付いているか。付いていない行を返す
select date
from {{ ref('day') }}
where lunar_month is null or lunar_day is null or rokuyo is null
