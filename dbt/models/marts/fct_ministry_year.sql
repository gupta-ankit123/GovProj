-- Gold: the core fact. One row per ministry per financial year, combining
-- budget estimates, actual expenditure (capital + revenue), and a budget
-- utilisation ratio, enriched with the ministry display name and sector.

with alloc as (
    select * from {{ ref('stg_ministry_allocations') }}
),

actuals as (
    select * from {{ ref('stg_expenditure_actuals') }}
),

ministry as (
    select * from {{ ref('dim_ministry') }}
)

select
    alloc.financial_year,
    alloc.ministry_key,
    ministry.ministry_name,
    ministry.sector,
    alloc.budget_estimate_cr,
    alloc.revised_estimate_cr,
    actuals.actual_expenditure_cr,
    actuals.capital_cr,
    actuals.revenue_cr,
    round(100.0 * actuals.actual_expenditure_cr / nullif(alloc.budget_estimate_cr, 0), 1)
        as utilisation_pct
from alloc
left join actuals
    on alloc.financial_year = actuals.financial_year
    and alloc.ministry_key = actuals.ministry_key
left join ministry
    on alloc.ministry_key = ministry.ministry_key
