# ingestion/ingest_ergast.py

import requests
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bq_client import write_to_bq, row_exists
from config import TABLE_RESULTS, TABLE_STANDINGS

BASE_URL = "https://api.jolpi.ca/ergast/f1"
HEADERS  = {"Accept": "application/json"}

def _safe_position(val) -> int:
    """Jolpica sometimes returns '-' for unclassified drivers. Default to 0."""
    try:
        return int(val)
    except (TypeError, ValueError):
        return 0


def _get_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(total=3, backoff_factor=2, status_forcelist=[500, 502, 503, 520, 522])
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


def ingest_race_results(season: int, round_num: int) -> None:
    print(f"\n[Ergast] Results — Season {season} Round {round_num}")

    if row_exists(TABLE_RESULTS, season, round_num):
        print(f"  [skip] results already loaded for {season} R{round_num}")
        return

    url = f"{BASE_URL}/{season}/{round_num}/results.json?limit=30"
    resp = _get_session().get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    races = resp.json()["MRData"]["RaceTable"]["Races"]
    if not races:
        print(f"  [warn] no results returned for {season} R{round_num}")
        return

    race = races[0]
    rows = []

    for result in race["Results"]:
        rows.append({
            "season":           season,
            "round_number":     round_num,
            "circuit_id":       race["Circuit"]["circuitId"],
            "circuit_name":     race["Circuit"]["circuitName"],
            "race_name":        race["raceName"],
            "race_date":        race["date"],
            "driver_id":        result["Driver"]["driverId"],
            "driver_code":      result["Driver"].get("code", ""),
            "driver_name":      f"{result['Driver']['givenName']} {result['Driver']['familyName']}",
            "constructor_id":   result["Constructor"]["constructorId"],
            "constructor_name": result["Constructor"]["name"],
            "grid_position":    int(result.get("grid", 0)),
            "finish_position":  int(result["position"]),
            "points":           float(result["points"]),
            "laps_completed":   int(result["laps"]),
            "status":           result["status"],
            "finish_time_ms":   int(result["Time"]["millis"]) if "Time" in result else None,
            "fastest_lap_rank": int(result["FastestLap"]["rank"]) if "FastestLap" in result else None,
            "fastest_lap_time": result["FastestLap"]["Time"]["time"] if "FastestLap" in result else None,
            "ingested_at":      pd.Timestamp.utcnow(),
        })

    write_to_bq(pd.DataFrame(rows), TABLE_RESULTS)


def ingest_standings(season: int, round_num: int) -> None:
    print(f"\n[Ergast] Standings — Season {season} Round {round_num}")

    if row_exists(TABLE_STANDINGS, season, round_num):
        print(f"  [skip] standings already loaded for {season} R{round_num}")
        return

    _ingest_driver_standings(season, round_num)
    _ingest_constructor_standings(season, round_num)


def _ingest_driver_standings(season: int, round_num: int) -> None:
    url = f"{BASE_URL}/{season}/{round_num}/driverStandings.json"
    resp = _get_session().get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    lists = resp.json()["MRData"]["StandingsTable"]["StandingsLists"]
    if not lists:
        print(f"  [warn] no driver standings for {season} R{round_num}")
        return

    rows = []
    for s in lists[0]["DriverStandings"]:
        rows.append({
            "season":         season,
            "round_number":   round_num,
            "standing_type":  "driver",
            "entity_id":      s["Driver"]["driverId"],
            "entity_name":    f"{s['Driver']['givenName']} {s['Driver']['familyName']}",
            "constructor_id": s["Constructors"][0]["constructorId"] if s["Constructors"] else None,
            "points":         float(s["points"]),
            "position":       _safe_position(s.get("position") or s.get("positionText")),
            "wins":           int(s["wins"]),
            "ingested_at":    pd.Timestamp.utcnow(),
        })

    write_to_bq(pd.DataFrame(rows), TABLE_STANDINGS)


def _ingest_constructor_standings(season: int, round_num: int) -> None:
    url = f"{BASE_URL}/{season}/{round_num}/constructorStandings.json"
    resp = _get_session().get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    lists = resp.json()["MRData"]["StandingsTable"]["StandingsLists"]
    if not lists:
        print(f"  [warn] no constructor standings for {season} R{round_num}")
        return

    rows = []
    for s in lists[0]["ConstructorStandings"]:
        rows.append({
            "season":         season,
            "round_number":   round_num,
            "standing_type":  "constructor",
            "entity_id":      s["Constructor"]["constructorId"],
            "entity_name":    s["Constructor"]["name"],
            "constructor_id": s["Constructor"]["constructorId"],
            "points":         float(s["points"]),
            "position":       _safe_position(s.get("position") or s.get("positionText")),
            "wins":           int(s["wins"]),
            "ingested_at":    pd.Timestamp.utcnow(),
        })

    write_to_bq(pd.DataFrame(rows), TABLE_STANDINGS)