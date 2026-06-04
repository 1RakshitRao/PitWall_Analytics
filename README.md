# F1 Analytics Dashboard

This repository contains an end-to-end Formula 1 analytics project built around a dbt transformation layer and Python-based ingestion pipeline. It lands raw race data into BigQuery, cleans and curates it with dbt, and exposes analytics-ready marts for driver form, constructor points momentum, and pit stop efficiency.

## Project structure

- `f1_dashboard/`
  - `dbt_project.yml` — dbt project configuration
  - `models/` — staging, intermediate, and mart models
  - `models/staging/` — source and staging schemas for raw tables
  - `models/marts/` — curated analytics models and schema tests
  - `ingestion/` — Python ingestion scripts for FastF1, Ergast, and OpenF1
  - `ingestion/config.py` — BigQuery dataset and season configuration
  - `ingestion/bq_client.py` — BigQuery write helpers and idempotency checks
- `f1_env/` — Python virtual environment for local development
- `logs/` — local logs directory

## Data sources

The ingestion layer loads raw append-only telemetry and racing data from:

- `FastF1` — lap timing, stint, and pit stop session data
- `Ergast` — official race results, driver standings, constructor standings
- `OpenF1` — race weather observations

Raw data is landed into BigQuery tables under the configured raw dataset, including:

- `raw_laps`
- `raw_pit_stops`
- `raw_results`
- `raw_standings`
- `raw_weather`

## dbt architecture

The dbt project transforms raw tables into analytics-ready outputs:

- `staging` models normalize and validate the raw sources
- `intermediate` models are built as ephemeral transformations
- `marts` models materialize curated tables for business analytics

Key mart models include:

- `mart_driver_form` — driver consistency and form metrics by round
- `mart_constructor_points` — constructor championship trajectory by round
- `mart_pit_efficiency` — pit stop effectiveness and position delta analysis

## Setup

1. Activate the Python environment:

```bash
source f1_env/bin/activate
```

2. Install Python dependencies into the venv if needed.
   The project uses dbt and BigQuery ingestion libraries such as `fastf1`, `pandas`, `requests`, and `google-cloud-bigquery`.

3. Ensure your `profiles.yml` is configured for the `f1_dashboard` dbt profile and has access to Google BigQuery.

4. Verify the ingestion config in `f1_dashboard/ingestion/config.py`:
   - `PROJECT_ID`
   - `DATASET_RAW`
   - `BACKFILL_SEASON`
   - `CURRENT_SEASON`

## Usage

### Ingest data

Run the backfill pipeline for supported seasons and rounds:

```bash
source f1_env/bin/activate
python f1_dashboard/ingestion/backfill.py
```

For a full re-ingest of the configured seasons, use:

```bash
source f1_env/bin/activate
python f1_dashboard/ingestion/rerun_fixes.py
```

### Run dbt

From the `f1_dashboard` directory:

```bash
cd f1_dashboard
dbt run
dbt test
```

### Common commands

```bash
cd f1_dashboard
dbt ls
dbt docs generate
```

## Notes

- The ingestion layer is idempotent and skips rows already present for a given `season` and `round_number`.
- Pit stops are derived from FastF1 stint transitions rather than relying on pit timing fields.
- The current config supports a full 2025 season backfill and the completed 2026 rounds as of May 29, 2026.

## Recommended workflow

1. Load raw race data using the ingestion scripts.
2. Run dbt to build staging and mart tables.
3. Validate the models with `dbt test`.
4. Explore analytics outputs from the `f1_marts` schema.

## Contact

If you want to extend this project, add new dbt marts, or plug in more F1 data sources, start by updating the ingestion workflow in `f1_dashboard/ingestion/` and the transform logic in `f1_dashboard/models/`.
