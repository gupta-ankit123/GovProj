-- Gold: one row per scheme per financial year, with the year-on-year change in
-- allocation and the owning ministry's display name and sector.

with scheme as (
    select * from {{ ref('stg_scheme_outlays') }}
),

ministry as (
    select * from {{ ref('dim_ministry') }}
)

select
    scheme.financial_year,
    scheme.scheme_name,
    scheme.scheme_type,
    scheme.ministry_key,
    ministry.ministry_name,
    ministry.sector,
    scheme.allocation_cr,
    round(
        100.0 * (
            scheme.allocation_cr
            - lag(scheme.allocation_cr) over (
                partition by scheme.scheme_name order by scheme.financial_year
            )
        ) / nullif(
            lag(scheme.allocation_cr) over (
                partition by scheme.scheme_name order by scheme.financial_year
            ), 0
        ), 1
    ) as yoy_change_pct
from scheme
left join ministry
    on scheme.ministry_key = ministry.ministry_key
