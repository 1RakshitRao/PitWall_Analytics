with source as (
    select * from {{ source('f1_raw', 'raw_laps') }}
),

renamed as (
    select
        -- keys
        cast(season as int64)           as season,
        cast(round_number as int64)     as round_number,
        cast(lap_number as int64)       as lap_number,

        -- identifiers
        upper(trim(driver))             as driver_code,
        cast(driver_number as string)   as driver_number,
        trim(team)                      as constructor_name,
        trim(circuit_key)               as circuit_name,

        -- timing (seconds, nulls preserved)
        cast(lap_time_s as float64)     as lap_time_s,
        cast(sector1_time_s as float64) as sector1_time_s,
        cast(sector2_time_s as float64) as sector2_time_s,
        cast(sector3_time_s as float64) as sector3_time_s,

        -- tyre
        upper(trim(compound))           as compound,
        cast(tyre_life as int64)        as tyre_life_laps,
        cast(stint as int64)            as stint_number,

        -- race state
        cast(position as int64)         as track_position,
        cast(track_status as string)    as track_status,
        cast(is_personal_best as bool)  as is_personal_best,

        -- weather (may be null for some sessions)
        cast(air_temp as float64)       as air_temp_c,
        cast(track_temp as float64)     as track_temp_c,
        cast(rainfall as bool)          as is_wet,

        -- metadata
        cast(ingested_at as timestamp)  as ingested_at

    from source
    where
        lap_time_s is not null
        and lap_time_s > 0
        -- exclude obvious outliers (> 10 min lap = red flag or formation lap)
        and lap_time_s < 600
)

select * from renamed