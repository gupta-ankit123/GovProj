-- The core fact must be unique per ministry-year. Passes when none returned.
select financial_year, ministry_key, count(*) as n
from {{ ref('fct_ministry_year') }}
group by 1, 2
having count(*) > 1
