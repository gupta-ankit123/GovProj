-- Gold: national headline totals per financial year (the homepage KPIs).

select
    financial_year,
    sum(budget_estimate_cr)     as total_be_cr,
    sum(revised_estimate_cr)    as total_re_cr,
    sum(actual_expenditure_cr)  as total_actual_cr,
    sum(capital_cr)             as total_capital_cr,
    sum(revenue_cr)             as total_revenue_cr,
    round(100.0 * sum(capital_cr) / nullif(sum(actual_expenditure_cr), 0), 1)
        as capital_share_pct
from {{ ref('fct_ministry_year') }}
group by financial_year
