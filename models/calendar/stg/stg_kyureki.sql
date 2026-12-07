{{ config(materialized='ephemeral') }}

-- 六曜は旧暦の月と日の和を6で割った余りで決める。閏月は前の月と同じ数で数える
SELECT
    date,
    lunar_month,
    lunar_day,
    is_lunar_leap_month,
    (list_value('大安', '赤口', '先勝', '友引', '先負', '仏滅'))[(lunar_month + lunar_day) % 6 + 1] AS rokuyo
FROM {{ ref('raw_kyureki') }}
