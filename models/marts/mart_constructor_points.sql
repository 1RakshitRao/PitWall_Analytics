with standings as (
    select * from {{ ref('stg_standings') }}
    where standing_type = 'constructor'
),

results as (
    select
        season,
        round_number,
        constructor_id,
        constructor_name,
        sum(points) as points_this_round
    from {{ ref('stg_results') }}
    group by 1, 2, 3, 4
),

-- Points scored in each individual round (not cumulative)
round_points as (
    select
        s.season,
        s.round_number,
        s.entity_id                     as constructor_id,
        s.entity_name                   as constructor_name,
        s.points                        as cumulative_points,
        s.championship_position,
        s.gap_to_leader,
        s.wins,

        -- Points scored THIS round = cumulative minus previous round cumulative
        s.points - coalesce(
            lag(s.points) over (
                partition by s.season, s.entity_id
                order by s.round_number
            ), 0
        ) as points_this_round

    from standings s
),

-- Rolling 5-round trajectory
-- We approximate slope using the difference between last 5 rounds avg
-- and previous 5 rounds avg — interview-defensible and BigQuery-friendly
with_trajectory as (
    select
        *,

        -- Average points per round over last 5 rounds
        avg(points_this_round) over (
            partition by season, constructor_id
            order by round_number
            rows between 4 preceding and current row
        ) as avg_pts_last_5_rounds,

        -- Average points per round over season to date
        avg(points_this_round) over (
            partition by season, constructor_id
            order by round_number
            rows between unbounded preceding and current row
        ) as avg_pts_season_to_date,

        -- Cumulative wins
        sum(case when points_this_round > 0 then 1 else 0 end) over (
            partition by season, constructor_id
            order by round_number
            rows between unbounded preceding and current row
        ) as rounds_scored,

        -- Round-over-round points change
        points_this_round - lag(points_this_round) over (
            partition by season, constructor_id
            order by round_number
        ) as points_delta_vs_last_round

    from round_points
),

final as (
    select
        season,
        round_number,
        constructor_id,
        constructor_name,
        cumulative_points,
        points_this_round,
        points_delta_vs_last_round,
        championship_position,
        gap_to_leader,
        wins,
        rounds_scored,
        avg_pts_last_5_rounds,
        avg_pts_season_to_date,

        -- Momentum: are last 5 rounds trending above season average?
        round(avg_pts_last_5_rounds - avg_pts_season_to_date, 2)
            as momentum_vs_season_avg,

        -- Momentum label
        case
            when avg_pts_last_5_rounds - avg_pts_season_to_date > 5  then 'ACCELERATING'
            when avg_pts_last_5_rounds - avg_pts_season_to_date < -5 then 'DECELERATING'
            else 'STABLE'
        end as momentum_label

    from with_trajectory
)

select * from final
order by season, round_number, championship_position