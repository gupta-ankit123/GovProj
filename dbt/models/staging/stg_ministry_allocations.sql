-- Silver: clean & type the ministry allocation data.
-- Standardises the financial year, derives a ministry join key, parses the
-- Indian-comma amounts to integers, and de-duplicates exact repeats.

with raw as (
    select * from {{ source('bronze', 'ministry_allocations') }}
),

cleaned as (
    select
        {{ canonical_fy('financial_year') }}       as financial_year,
        {{ ministry_key('ministry') }}             as ministry_key,
        {{ parse_cr('budget_estimate_cr') }}       as budget_estimate_cr,
        {{ parse_cr('revised_estimate_cr') }}      as revised_estimate_cr,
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
