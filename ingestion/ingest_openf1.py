# ingestion/ingest_openf1.py

import requests
import pandas as pd
from bq_client import write_to_bq, row_exists
from config import TABLE_WEATHER

BASE_URL = "https://api.openf1.org/v1"


def _get_session_key(season: int, round_num: int) -> int | None:
    """
    Resolve OpenF1's session_key for the Race session of a given season + round.
    Fetches all meetings for the season, picks by index, then finds the Race
    session locally — avoids relying on API-side session_name filtering.
    """
    # Step 1: get all meetings for the season
    meetings_url = f"{BASE_URL}/meetings?year={season}"
    resp = requests.get(meetings_url, timeout=30)
    resp.raise_for_status()

    meetings = resp.json()
    if not meetings:
        print(f"  [warn] no meetings found for season {season}")
        return None

    # Meetings come back sorted by date — round_num is 1-indexed
    if round_num > len(meetings):
        print(f"  [warn] round {round_num} exceeds available meetings ({len(meetings)}) for {season}")
        return None

    meeting = meetings[round_num - 1]
    meeting_key = meeting["meeting_key"]

    # Step 2: get ALL sessions for this meeting, filter locally
    sessions_url = f"{BASE_URL}/sessions?meeting_key={meeting_key}"
    sresp = requests.get(sessions_url, timeout=30)
    sresp.raise_for_status()

    sessions = sresp.json()
    if not sessions:
        print(f"  [warn] no sessions found for meeting_key {meeting_key}")
        return None

    # Find the Race session — OpenF1 uses 'Race' with capital R in session_type
    race_sessions = [
        s for s in sessions
        if str(s.get("session_type", "")).lower() == "race"
        or str(s.get("session_name", "")).lower() == "race"
    ]

    if not race_sessions:
        print(f"  [warn] no race session found for meeting_key {meeting_key}")
        print(f"  [debug] available sessions: {[(s.get('session_name'), s.get('session_type')) for s in sessions]}")
        return None

    return race_sessions[0]["session_key"]


def ingest_weather(season: int, round_num: int) -> None:
    print(f"\n[OpenF1] Weather — Season {season} Round {round_num}")

    if row_exists(TABLE_WEATHER, season, round_num):
        print(f"  [skip] weather already loaded for {season} R{round_num}")
        return

    session_key = _get_session_key(season, round_num)
    if not session_key:
        print(f"  [warn] skipping weather for {season} R{round_num} — no session key")
        return

    url = f"{BASE_URL}/weather?session_key={session_key}"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()

    data = resp.json()
    if not data:
        print(f"  [warn] no weather data for session_key {session_key}")
        return

    df = pd.DataFrame(data)
    df["season"]       = season
    df["round_number"] = round_num
    df["ingested_at"]  = pd.Timestamp.utcnow()

    rename_map = {
        "date":              "recorded_at",
        "air_temperature":   "air_temp",
        "track_temperature": "track_temp",
        "humidity":          "humidity",
        "pressure":          "pressure",
        "rainfall":          "rainfall",
        "wind_direction":    "wind_direction",
        "wind_speed":        "wind_speed",
    }
    df = df.rename(columns=rename_map)

    final_cols = [
        "season", "round_number", "recorded_at",
        "air_temp", "track_temp", "humidity",
        "pressure", "rainfall", "wind_direction",
        "wind_speed", "ingested_at",
    ]
    # Only keep columns that actually exist in the response
    df = df[[c for c in final_cols if c in df.columns]]

    write_to_bq(df, TABLE_WEATHER)
    print(f"  [ok] raw_weather — {len(df)} rows written")