"""
LivePulse — Pipeline de extração: Oracle (raw/sujo) -> GCS -> BigQuery (raw)

A camada raw preserva os dados EXATAMENTE como saem do Oracle, inclusive os
defeitos propositais (nulos, duplicatas, timestamps fora de ordem, etc).
Todas as colunas são carregadas como STRING no BigQuery — nenhum tratamento
ou tipagem acontece aqui. O tratamento de qualidade fica 100% a cargo da
DAG separada de dbt (livepulse_dbt_transform), disparada automaticamente
via Asset assim que essa DAG termina.
"""
from __future__ import annotations

import os
import pendulum
from datetime import datetime

import oracledb
import pandas as pd
from airflow.sdk import Asset, dag, task
from google.cloud import bigquery, storage

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
ORACLE_DSN = "host.docker.internal:1521/xepdb1"
ORACLE_USER = "system"
ORACLE_PASSWORD = "Livepulse2026"

GCP_PROJECT = "livepulse-506816"
GCS_BUCKET = "livepulse_raw"
BQ_DATASET = "livepulse_raw"
GOOGLE_CREDENTIALS = "/opt/airflow/keys/dbt-service-account.json"

TABLES = [
    "dim_unidades",
    "dim_especialidades",
    "dim_classificacao_manchester",
    "dim_calendario",
    "dim_profissionais",
    "dim_pacientes",
    "fato_escalas",
    "fato_atendimentos",
    "fato_avaliacoes",
    "fato_agendamentos",
    "fato_lista_espera_agendamento",
]

os.environ.setdefault("GOOGLE_APPLICATION_CREDENTIALS", GOOGLE_CREDENTIALS)

# Asset que representa "a camada raw no BigQuery foi atualizada" —
# a DAG de dbt (livepulse_dbt_transform) escuta esse mesmo Asset.
LIVEPULSE_RAW_ASSET = Asset("livepulse://raw-layer-updated")


@dag(
    dag_id="livepulse_oracle_to_bigquery",
    description="Extrai as 8 tabelas do Oracle, sobe para o GCS e carrega no BigQuery (raw)",
    schedule="0 1 * * *",
    start_date= pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    tags=["livepulse", "oracle", "bigquery", "raw"],
)
def livepulse_oracle_to_bigquery():

    @task
    def extract_and_upload(table_name: str) -> dict:
        """Extrai uma tabela do Oracle e sobe como CSV no GCS, sem nenhum tratamento."""
        conn = oracledb.connect(user=ORACLE_USER, password=ORACLE_PASSWORD, dsn=ORACLE_DSN)
        df = pd.read_sql(f"SELECT * FROM {table_name}", conn)
        conn.close()

        df.columns = [c.lower() for c in df.columns]
        df = df.astype(str)
        df = df.replace({"None": "", "nan": "", "<NA>": "", "NaT": ""})

        local_path = f"/tmp/{table_name}.csv"
        df.to_csv(local_path, index=False)

        client = storage.Client(project=GCP_PROJECT)
        bucket = client.bucket(GCS_BUCKET)
        blob = bucket.blob(f"raw/{table_name}.csv")
        blob.upload_from_filename(local_path)

        return {"table_name": table_name, "gcs_path": f"raw/{table_name}.csv", "columns": list(df.columns)}

    @task
    def load_to_bigquery(extract_result: dict):
        """Carrega o CSV do GCS para o BigQuery — todas as colunas como STRING."""
        table_name = extract_result["table_name"]
        gcs_path = extract_result["gcs_path"]
        columns = extract_result["columns"]

        client = bigquery.Client(project=GCP_PROJECT)
        uri = f"gs://{GCS_BUCKET}/{gcs_path}"
        table_id = f"{GCP_PROJECT}.{BQ_DATASET}.{table_name}"

        schema = [bigquery.SchemaField(col, "STRING") for col in columns]

        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            schema=schema,
        )

        load_job = client.load_table_from_uri(uri, table_id, job_config=job_config)
        load_job.result()

        table = client.get_table(table_id)
        print(f"{table_name}: {table.num_rows} linhas carregadas em {table_id}")

    @task(outlets=[LIVEPULSE_RAW_ASSET])
    def mark_raw_updated():
        """Sinaliza que a camada raw foi atualizada — dispara a DAG de dbt automaticamente."""
        print("Raw layer atualizada. A DAG livepulse_dbt_transform será disparada via Asset.")

    extracted = extract_and_upload.expand(table_name=TABLES)
    loaded = load_to_bigquery.expand(extract_result=extracted)
    loaded >> mark_raw_updated()


livepulse_oracle_to_bigquery()