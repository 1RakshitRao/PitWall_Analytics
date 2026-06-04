from ingest_fastf1 import ingest_race_session
from ingest_ergast import ingest_race_results, ingest_standings
from ingest_openf1 import ingest_weather

# raw_pit_stops never got written successfully so there's nothing to clear.
# The updated _ingest_session will create it on first write.

# 2025 full season
for round_num in range(1, 25):
    print(f"\n--- 2025 Round {round_num} ---")
    ingest_race_session(2025, round_num)
    ingest_race_results(2025, round_num)
    ingest_standings(2025, round_num)
    ingest_weather(2025, round_num)

# 2026 completed rounds only (R1–R5 as of May 29)
for round_num in range(1, 6):
    print(f"\n--- 2026 Round {round_num} ---")
    ingest_race_session(2026, round_num)
    ingest_race_results(2026, round_num)
    ingest_standings(2026, round_num)
    ingest_weather(2026, round_num)

print("\nDone.")