with pit_stops as (
    select * from {{ ref('stg_pit_stops') }}
),

laps as (
    select * from {{ ref('stg_laps') }}
),

-- Position 3 laps BEFORE the stop (pre-stop baseline)
pre_stop as (
    select
        p.season,
        p.round_number,
        p.driver_code,
        p.pit_lap,
        p.stop_number,
        l.track_position as position_before_stop
    from pit_stops p
    left join laps l
        on  p.season       = l.season
        and p.round_number = l.round_number
        and p.driver_code  = l.driver_code
        and l.lap_number   = p.pit_lap - 1
),

-- Position 3 laps AFTER the stop (post-stop outcome)
post_stop as (
    select
        p.season,
        p.round_number,
        p.driver_code,
        p.pit_lap,
        p.stop_number,
        l.track_position as position_3_laps_after
    from pit_stops p
    left join laps l
        on  p.season       = l.season
        and p.round_number = l.round_number
        and p.driver_code  = l.driver_code
        and l.lap_number   = p.pit_lap + 3
),

-- Constructor median position change per circuit
-- This is the new baseline: how much does a stop at this circuit
-- typically cost in track position?
constructor_median_delta as (
    select distinct
        p.season,
        p.circuit_name,
        p.constructor_name,
        percentile_cont(
            pre.position_before_stop - post.position_3_laps_after, 0.5
        ) over (
            partition by p.season, p.circuit_name, p.constructor_name
        ) as constructor_median_pos_delta,

        percentile_cont(
            pre.position_before_stop - post.position_3_laps_after, 0.5
        ) over (
            partition by p.season, p.circuit_name
        ) as field_median_pos_delta

    from pit_stops p
    left join pre_stop pre
        on  p.season       = pre.season
        and p.round_number = pre.round_number
        and p.driver_code  = pre.driver_code
        and p.pit_lap      = pre.pit_lap
    left join post_stop post
        on  p.season       = post.season
        and p.round_number = post.round_number
        and p.driver_code  = post.driver_code
        and p.pit_lap      = post.pit_lap

    where
        pre.position_before_stop is not null
        and post.position_3_laps_after is not null
),

final as (
    select
        p.season,
        p.round_number,
        p.circuit_name,
        p.driver_code,
        p.constructor_name,
        p.pit_lap,
        p.stop_number,
        p.stint_in,
        p.stint_out,
        p.compound_in,
        p.tyre_life_at_stop,
        p.position_at_stop,

        pre.position_before_stop,
        post.position_3_laps_after,

        -- Net positions gained after stop (positive = gained, negative = lost)
        pre.position_before_stop - post.position_3_laps_after
            as net_positions_gained,

        -- How did this stop compare to constructor average at this circuit?
        (pre.position_before_stop - post.position_3_laps_after)
            - m.constructor_median_pos_delta
            as delta_vs_constructor_median,

        -- How did this stop compare to the full field at this circuit?
        (pre.position_before_stop - post.position_3_laps_after)
            - m.field_median_pos_delta
            as delta_vs_field_median,

        -- Stop effectiveness bucket
        case
            when (pre.position_before_stop - post.position_3_laps_after)
                 - m.constructor_median_pos_delta > 1  then 'GAINED'
            when (pre.position_before_stop - post.position_3_laps_after)
                 - m.constructor_median_pos_delta >= -1 then 'NEUTRAL'
            else 'LOST'
        end as stop_outcome,

        -- Undercut flag: gained at least 1 net position vs constructor median
        case
            when (pre.position_before_stop - post.position_3_laps_after) >= 1
            then true
            else false
        end as is_undercut_successful

    from pit_stops p
    left join pre_stop pre
        on  p.season       = pre.season
        and p.round_number = pre.round_number
        and p.driver_code  = pre.driver_code
        and p.pit_lap      = pre.pit_lap
    left join post_stop post
        on  p.season       = post.season
        and p.round_number = post.round_number
        and p.driver_code  = post.driver_code
        and p.pit_lap      = post.pit_lap
    left join constructor_median_delta m
        on  p.season           = m.season
        and p.circuit_name     = m.circuit_name
        and p.constructor_name = m.constructor_name
)

select * from final
order by season, round_number, driver_code, stop_number