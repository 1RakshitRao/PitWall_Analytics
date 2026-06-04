PROJECT_ID = "pitwall-497803"
DATASET_RAW = "f1_raw"

# Seasons to support
BACKFILL_SEASON = 2025
CURRENT_SEASON = 2026

# 2025 — all 24 rounds ran
SEASON_2025_ROUNDS = list(range(1, 25))

# 2026 completed rounds as of May 29, 2026
# R1 Australia, R2 China, R3 Japan, R4 Bahrain, R5 Saudi Arabia
# Monaco (R6) is June 5–7 — not yet run
SEASON_2026_ROUNDS_COMPLETED = list(range(1, 6))

# BigQuery table names
TABLE_LAPS       = "raw_laps"
TABLE_PIT_STOPS  = "raw_pit_stops"
TABLE_RESULTS    = "raw_results"
TABLE_TELEMETRY  = "raw_telemetry"
TABLE_STANDINGS  = "raw_standings"
TABLE_WEATHER    = "raw_weather"