with source as (
    select * from {{ source('f1_raw', 'raw_standings') }}
),

renamed as (
    select
        cast(season as int64)           as season,
        cast(round_number as int64)     as round_number,
        trim(standing_type)             as standing_type,
        trim(entity_id)                 as entity_id,
        trim(entity_name)               as entity_name,
        trim(constructor_id)            as constructor_id,
        cast(points as float64)         as points,
        cast(position as int64)         as championship_position,
        cast(wins as int64)             as wins,
        cast(ingested_at as timestamp)  as ingested_at

    from source
    where
        standing_type in ('driver', 'constructor')
        and entity_id is not null
        -- exclude unclassified entries where position came back as 0
        and cast(position as int64) > 0
),

with_gap as (
    select
        *,
        max(points) over (
            partition by season, round_number, standing_type
            rows between unbounded preceding and unbounded following
        ) as leader_points,

        max(points) over (
            partition by season, round_number, standing_type
            rows between unbounded preceding and unbounded following
        ) - points as gap_to_leader

    from renamed
)

select * from with_gap