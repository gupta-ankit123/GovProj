-- Reconciliation: the national aggregate per year must equal the sum of the
-- per-ministry fact for that year (the aggregate drops no money on the floor).
with from_fact as (
    select financial_year, sum(actual_expenditure_cr) as total_actual
    from {{ ref('fct_ministry_year') }}
    group by financial_year
),
from_agg as (
    select financial_year, total_actual_cr
    from {{ ref('agg_national_year') }}
)
select
    f.financial_year,
    f.total_actual,
    a.total_actual_cr
from from_fact f
join from_agg a using (financial_year)
where coalesce(f.total_actual, 0) <> coalesce(a.total_actual_cr, 0)
