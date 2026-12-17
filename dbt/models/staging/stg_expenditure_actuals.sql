-- Silver: clean & type the actual expenditure data, and derive total actual
-- expenditure as capital + revenue.

with raw as (
    select * from {{ source('bronze', 'expenditure_actuals') }}
),

cleaned as (
    select
        {{ canonical_fy('financial_year') }}    as financial_year,
        {{ ministry_key('ministry') }}          as ministry_key,
        {{ parse_cr('capital_cr') }}            as capital_cr,
        {{ parse_cr('revenue_cr') }}            as revenue_cr,
        {{ parse_cr('capital_cr') }} + {{ parse_cr('revenue_cr') }} as actual_expenditure_cr,
        _source_url,
        _source_file,
        _ingested_at
    from raw
)

select *
from cleaned
qualify row_number() over (
    partition by financial_year, ministry_key
    order by _ingested_at desc
) = 1
