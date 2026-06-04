with source as (
    select * from {{ source('f1_raw', 'raw_pit_stops') }}
),

renamed as (
    select
        -- keys
        cast(season as int64)               as season,
        cast(round_number as int64)         as round_number,
        cast(lap_number as int64)           as pit_lap,

        -- identifiers
        upper(trim(driver))                 as driver_code,
        cast(driver_number as string)       as driver_number,
        trim(team)                          as constructor_name,
        trim(circuit_key)                   as circuit_name,

        -- stint info
        cast(stint_in as int64)             as stint_in,
        cast(stint_out as int64)            as stint_out,
        upper(trim(compound_in))            as compound_in,
        cast(tyre_life_in as int64)         as tyre_life_at_stop,

        -- stop timing (null when PitInTime/PitOutTime unavailable)
        cast(stop_duration_s as float64)    as stop_duration_s,

        -- race context
        cast(position_at_stop as int64)     as position_at_stop,

        -- metadata
        cast(ingested_at as timestamp)      as ingested_at

    from source
    where
        -- remove any rows where stint didn't actually change
        stint_out > stint_in
),

with_stop_number as (
    select
        *,
        row_number() over (
            partition by season, round_number, driver_code
            order by pit_lap
        ) as stop_number
    from renamed
)

select * from with_stop_number