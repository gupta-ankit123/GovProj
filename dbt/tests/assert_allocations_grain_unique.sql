-- The silver dedup must leave exactly one row per (ministry, year).
-- Returns offending rows; the test passes when none are returned.
select
    financial_year,
    ministry_key,
    count(*) as n
from {{ ref('stg_ministry_allocations') }}
group by 1, 2
having count(*) > 1
