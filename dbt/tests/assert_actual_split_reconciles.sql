-- Reconciliation: actual expenditure must equal capital + revenue at the
-- ministry-year grain. Passes when no rows are returned.
select
    financial_year,
    ministry_key,
    actual_expenditure_cr,
    capital_cr,
    revenue_cr
from {{ ref('fct_ministry_year') }}
where actual_expenditure_cr is not null
  and actual_expenditure_cr <> (capital_cr + revenue_cr)
