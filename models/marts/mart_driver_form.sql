with results as (
    select * from {{ ref('stg_results') }}
),

standings as (
    select * from {{ ref('stg_standings') }}
    where standing_type = 'driver'
),

-- Per-driver per-round base stats
driver_round as (
    select
        r.season,
        r.round_number,
        r.race_name,
        r.circuit_name,
        r.race_date,
        r.driver_id,
        r.driver_code,
        r.driver_name,
        r.constructor_id,
        r.constructor_name,
        r.grid_position,
        r.finish_position,
        r.points,
        r.is_classified,
        r.is_lead_lap_finish,
        r.grid_to_finish_delta,
        r.finish_status,
        r.fastest_lap_rank,

        -- DNF flag
        case
            when r.is_classified = false then true
            else false
        end as is_dnf,

        -- Driver error DNF vs mechanical DNF
        case
            when r.is_classified = false
             and r.finish_status in (
                 'Accident', 'Spun off', 'Collision', 'Off Course',
                 'Collision damage', 'Driver unwell'
             ) then true
            else false
        end as is_driver_error_dnf,

        -- Championship context
        s.points     as championship_points_after,
        s.championship_position,
        s.gap_to_leader

    from results r
    left join standings s
        on  r.season       = s.season
        and r.round_number = s.round_number
        and r.driver_id    = s.entity_id
),

-- Rolling consistency metrics
with_rolling as (
    select
        *,

        -- Rolling average finish position (last 5 races, classified only)
        avg(case when is_classified then finish_position end) over (
            partition by season, driver_id
            order by round_number
            rows between 4 preceding and current row
        ) as avg_finish_last_5,

        -- Season average finish position
        avg(case when is_classified then finish_position end) over (
            partition by season, driver_id
            order by round_number
            rows between unbounded preceding and current row
        ) as avg_finish_season,

        -- Rolling points per race (last 5)
        avg(points) over (
            partition by season, driver_id
            order by round_number
            rows between 4 preceding and current row
        ) as avg_pts_last_5,

        -- Cumulative points
        sum(points) over (
            partition by season, driver_id
            order by round_number
            rows between unbounded preceding and current row
        ) as cumulative_points_fastf1,

        -- Finish position standard deviation (last 5 classified races)
        -- Used as the numerator of the consistency score
        stddev(case when is_classified then cast(finish_position as float64) end) over (
            partition by season, driver_id
            order by round_number
            rows between 4 preceding and current row
        ) as finish_stddev_last_5,

        -- DNF count rolling
        sum(case when is_dnf then 1 else 0 end) over (
            partition by season, driver_id
            order by round_number
            rows between unbounded preceding and current row
        ) as cumulative_dnfs,

        -- Driver error DNF count
        sum(case when is_driver_error_dnf then 1 else 0 end) over (
            partition by season, driver_id
            order by round_number
            rows between unbounded preceding and current row
        ) as cumulative_driver_error_dnfs,

        -- Grid to finish delta rolling average
        avg(grid_to_finish_delta) over (
            partition by season, driver_id
            order by round_number
            rows between 4 preceding and current row
        ) as avg_grid_delta_last_5

    from driver_round
),

final as (
    select
        *,

        -- Consistency score: inverse coefficient of variation scaled to 0-100
        -- CV = stddev / mean. Lower CV = more consistent = higher score.
        -- We invert and scale so 100 = perfectly consistent, 0 = highly variable.
        -- DNF penalty: subtract 5 points per driver-error DNF in last 5 rounds
        case
            when avg_finish_season is null or avg_finish_season = 0 then null
            when finish_stddev_last_5 is null then 100.0
            else round(
                greatest(
                    0,
                    100.0 * (
                        1 - (finish_stddev_last_5 / nullif(avg_finish_last_5, 0))
                    ) - (
                        5 * cumulative_driver_error_dnfs
                    )
                ),
                1
            )
        end as consistency_score,

        -- Form label based on avg finish last 5
        case
            when avg_finish_last_5 <= 3  then 'ELITE'
            when avg_finish_last_5 <= 6  then 'STRONG'
            when avg_finish_last_5 <= 10 then 'SOLID'
            when avg_finish_last_5 <= 15 then 'MIDFIELD'
            else 'STRUGGLING'
        end as form_label

    from with_rolling
)

select * from final
order by season, round_number, championship_position