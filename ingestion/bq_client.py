# ingestion/bq_client.py

from google.cloud import bigquery
from config import PROJECT_ID, DATASET_RAW
import pandas as pd


client = bigquery.Client(project=PROJECT_ID)


def get_table_ref(table_name: str) -> str:
    return f"{PROJECT_ID}.{DATASET_RAW}.{table_name}"


def write_to_bq(df: pd.DataFrame, table_name: str, write_mode: str = "WRITE_APPEND") -> None:
    """
    Writes a dataframe to BigQuery.
    write_mode: WRITE_APPEND (default) or WRITE_TRUNCATE
    """
    if df.empty:
        print(f"  [skip] {table_name} — dataframe is empty")
        return

    table_ref = get_table_ref(table_name)

    job_config = bigquery.LoadJobConfig(
        write_disposition=write_mode,
        autodetect=True,          # infers schema from dataframe
        create_disposition="CREATE_IF_NEEDED",
    )

    job = client.load_table_from_dataframe(df, table_ref, job_config=job_config)
    job.result()  # blocks until complete

    print(f"  [ok] {table_name} — {len(df)} rows written")


def table_exists(table_name: str) -> bool:
    try:
        client.get_table(get_table_ref(table_name))
        return True
    except Exception:
        return False



def row_exists(table_name: str, season: int, round_num: int) -> bool:
    """
    Idempotency check. Returns False (not exists) if the table
    doesn't exist yet — lets the first write proceed normally.
    """
    if not table_exists(table_name):
        return False

    query = f"""
        SELECT COUNT(*) as cnt
        FROM `{get_table_ref(table_name)}`
        WHERE season = {season} AND round_number = {round_num}
    """
    try:
        result = client.query(query).result()
        for row in result:
            return row.cnt > 0
    except Exception:
        return False

    return False