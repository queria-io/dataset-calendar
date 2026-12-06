{# 旧暦の月・日・閏月
   main.py が kyureki.py で朔と中気を計算して .queria/kyureki.csv に保存する #}

{{
    config(
        materialized='table'
    )
}}

select *
from read_csv(
    '.queria/kyureki.csv',
    header=true,
    columns={
        'date': 'DATE',
        'lunar_month': 'INTEGER',
        'lunar_day': 'INTEGER',
        'is_lunar_leap_month': 'BOOLEAN'
    }
)
