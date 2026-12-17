-- Gold: total budget estimate and actual expenditure by sector and year.

select
    financial_year,
    sector,
    sum(budget_estimate_cr)      as total_be_cr,
    sum(actual_expenditure_cr)   as total_actual_cr,
    count(*)                     as n_ministries
from {{ ref('fct_ministry_year') }}
where sector is not null
group by financial_year, sector
