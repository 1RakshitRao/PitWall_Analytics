with source as (
    select * from {{ source('f1_raw', 'raw_results') }}
),

renamed as (
    select
        -- keys
        cast(season as int64)               as season,
        cast(round_number as int64)         as round_number,

        -- race info
        trim(circuit_id)                    as circuit_id,
        trim(circuit_name)                  as circuit_name,
        trim(race_name)                     as race_name,
        cast(race_date as date)             as race_date,

        -- driver
        trim(driver_id)                     as driver_id,
        upper(trim(driver_code))            as driver_code,
        trim(driver_name)                   as driver_name,

        -- constructor
        trim(constructor_id)                as constructor_id,
        trim(constructor_name)              as constructor_name,

        -- race result
        cast(grid_position as int64)        as grid_position,
        cast(finish_position as int64)      as finish_position,
        cast(points as float64)             as points,
        cast(laps_completed as int64)       as laps_completed,
        trim(status)                        as finish_status,

        -- derived: did the driver finish classified?
        case
            when trim(status) = 'Finished'  then true
            when trim(status) like '+%'     then true   -- '+1 Lap' etc.
            else false
        end                                 as is_classified,

        -- derived: did the driver finish on lead lap?
        case
            when trim(status) = 'Finished'  then true
            else false
        end                                 as is_lead_lap_finish,

        -- position delta (qualifying to race)
        cast(finish_position as int64)
            - cast(grid_position as int64)  as grid_to_finish_delta,

        -- fastest lap
        cast(fastest_lap_rank as int64)     as fastest_lap_rank,
        trim(fastest_lap_time)              as fastest_lap_time,

        -- metadata
        cast(ingested_at as timestamp)      as ingested_at

    from source
    where
        season is not null
        and round_number is not null
        and driver_id is not null
)

select * from renamed