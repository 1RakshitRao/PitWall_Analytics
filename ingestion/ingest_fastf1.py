import fastf1
import pandas as pd
import numpy as np
from bq_client import write_to_bq, row_exists
from config import TABLE_LAPS, TABLE_PIT_STOPS
import os

CACHE_DIR = os.path.expanduser("~/.fastf1_cache")
os.makedirs(CACHE_DIR, exist_ok=True)
fastf1.Cache.enable_cache(CACHE_DIR)


def ingest_race_session(season: int, round_num: int) -> None:
    print(f"\n[FastF1] Season {season} Round {round_num}")

    laps_done = row_exists(TABLE_LAPS, season, round_num)
    pits_done = row_exists(TABLE_PIT_STOPS, season, round_num)

    if laps_done and pits_done:
        print(f"  [skip] already fully loaded for {season} R{round_num}")
        return

    _ingest_session(season, round_num)


def _ingest_session(season: int, round_num: int) -> None:
    try:
        session = fastf1.get_session(season, round_num, 'R')
        session.load(laps=True, telemetry=False, weather=True, messages=False)

        laps = session.laps.copy()

        if laps.empty:
            print(f"  [warn] no lap data for {season} R{round_num}")
            return

        circuit_key = session.event['EventName']

        # ── Laps ──────────────────────────────────────────────────────────
        laps_df = pd.DataFrame({
            "season":           season,
            "round_number":     round_num,
            "circuit_key":      circuit_key,
            "driver":           laps["Driver"],
            "driver_number":    laps["DriverNumber"].astype(str),
            "team":             laps["Team"],
            "lap_number":       laps["LapNumber"].astype(int),
            "lap_time_s":       laps["LapTime"].dt.total_seconds(),
            "sector1_time_s":   laps["Sector1Time"].dt.total_seconds(),
            "sector2_time_s":   laps["Sector2Time"].dt.total_seconds(),
            "sector3_time_s":   laps["Sector3Time"].dt.total_seconds(),
            "compound":         laps["Compound"],
            "tyre_life":        laps["TyreLife"].astype("Int64"),
            "stint":            laps["Stint"].astype("Int64"),
            "track_status":     laps["TrackStatus"].astype(str),
            "position":         laps["Position"].astype("Int64"),
            "is_personal_best": laps["IsPersonalBest"],
            "air_temp":         laps["AirTemp"] if "AirTemp" in laps.columns else np.nan,
            "track_temp":       laps["TrackTemp"] if "TrackTemp" in laps.columns else np.nan,
            "rainfall":         laps["Rainfall"] if "Rainfall" in laps.columns else False,
            "ingested_at":      pd.Timestamp.utcnow(),
        })
        laps_df = laps_df.dropna(subset=["lap_time_s"])

        if not row_exists(TABLE_LAPS, season, round_num):
            write_to_bq(laps_df, TABLE_LAPS)
        else:
            print(f"  [skip] laps already loaded for {season} R{round_num}")

        # ── Pit stops: detect via stint change per driver ──────────────────
        # PitInTime/PitOutTime are unreliable as pit detectors across sessions.
        # Stint number increasing from one lap to the next is the correct signal.
        pit_rows = []

        for driver in laps["Driver"].unique():
            drv = laps[laps["Driver"] == driver].sort_values("LapNumber").copy()
            drv["next_stint"] = drv["Stint"].shift(-1)

            pit_laps = drv[
                drv["next_stint"].notna() &
                (drv["next_stint"] > drv["Stint"])
            ]

            for _, row in pit_laps.iterrows():
                stop_dur = None
                if pd.notna(row.get("PitInTime")) and pd.notna(row.get("PitOutTime")):
                    stop_dur = (row["PitOutTime"] - row["PitInTime"]).total_seconds()

                pit_rows.append({
                    "season":           season,
                    "round_number":     round_num,
                    "circuit_key":      circuit_key,
                    "driver":           row["Driver"],
                    "driver_number":    str(row["DriverNumber"]),
                    "team":             row["Team"],
                    "lap_number":       int(row["LapNumber"]),
                    "stint_in":         int(row["Stint"]),
                    "stint_out":        int(row["next_stint"]),
                    "compound_in":      row["Compound"],
                    "tyre_life_in":     row["TyreLife"],
                    "position_at_stop": row["Position"],
                    "stop_duration_s":  stop_dur,
                    "ingested_at":      pd.Timestamp.utcnow(),
                })

        if not pit_rows:
            print(f"  [warn] no pit stops detected for {season} R{round_num}")
        else:
            pit_df = pd.DataFrame(pit_rows)
            pit_df["tyre_life_in"]     = pit_df["tyre_life_in"].astype("Int64")
            pit_df["position_at_stop"] = pit_df["position_at_stop"].astype("Int64")

            # Filter implausible durations only when the value is present
            pit_df = pit_df[
                pit_df["stop_duration_s"].isna() |
                pit_df["stop_duration_s"].between(1.5, 120)
            ]

            if not row_exists(TABLE_PIT_STOPS, season, round_num):
                write_to_bq(pit_df, TABLE_PIT_STOPS)
            else:
                print(f"  [skip] pit stops already loaded for {season} R{round_num}")

    except Exception as e:
        print(f"  [error] session {season} R{round_num}: {e}")