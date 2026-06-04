from ingest_fastf1 import ingest_race_session
from ingest_ergast import ingest_race_results, ingest_standings
from ingest_openf1 import ingest_weather
from config import (
    BACKFILL_SEASON,
    CURRENT_SEASON,
    SEASON_2025_ROUNDS,
    SEASON_2026_ROUNDS_COMPLETED,
)


def run_backfill(season: int, rounds: list[int]) -> None:
    print(f"\n{'='*50}")
    print(f"  BACKFILL — Season {season} ({len(rounds)} rounds)")
    print(f"{'='*50}")

    for round_num in rounds:
        print(f"\n--- Round {round_num} ---")
        try:
            ingest_race_session(season, round_num)   # FastF1: laps + pit stops
            ingest_race_results(season, round_num)   # Ergast: race results
            ingest_standings(season, round_num)       # Ergast: driver + constructor standings
            ingest_weather(season, round_num)         # OpenF1: weather
        except Exception as e:
            print(f"  [error] Round {round_num} failed: {e} — continuing")
            continue


if __name__ == "__main__":
    # 2025 full season
    run_backfill(BACKFILL_SEASON, SEASON_2025_ROUNDS)

    # 2026 rounds completed so far
    run_backfill(CURRENT_SEASON, SEASON_2026_ROUNDS_COMPLETED)

    print("\n\nBackfill complete.")