-- Silver: clean & type the scheme outlay data.

with raw as (
    select * from {{ source('bronze', 'scheme_outlays') }}
),

cleaned as (
    select
        {{ canonical_fy('financial_year') }}   as financial_year,
        trim(scheme_name)                      as scheme_name,
        {{ ministry_key('ministry') }}         as ministry_key,
        trim(scheme_type)                      as scheme_type,
        {{ parse_cr('allocation_cr') }}        as allocation_cr,
        _source_url,
        _source_file,
        _ingested_at
    from raw
)

select *
from cleaned
qualify row_number() over (
    partition by financial_year, scheme_name
    order by _ingested_at desc
) = 1
