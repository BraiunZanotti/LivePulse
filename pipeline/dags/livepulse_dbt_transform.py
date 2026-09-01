"""
LivePulse — Transformação: dbt (Silver + Gold)

Essa DAG não tem agendamento fixo — ela dispara automaticamente sempre que
a DAG de extração (livepulse_oracle_to_bigquery) atualiza a camada raw,
usando o recurso de Assets do Airflow. Isso desacopla extração de
transformação: se o dbt falhar, só ele precisa ser re-executado, sem
precisar extrair tudo do Oracle de novo.
"""
from __future__ import annotations

from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import Asset, dag

LIVEPULSE_RAW_ASSET = Asset("livepulse://raw-layer-updated")


@dag(
    dag_id="livepulse_dbt_transform",
    description="Roda os models dbt (Silver + Gold) sempre que a raw é atualizada",
    schedule=[LIVEPULSE_RAW_ASSET],
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["livepulse", "dbt", "silver", "gold"],
)
def livepulse_dbt_transform():
    run_dbt = BashOperator(
        task_id="run_dbt",
        bash_command=(
            "dbt run "
            "--project-dir /opt/airflow/dbt_project "
            "--profiles-dir /opt/airflow/dbt_profiles "
            "--no-partial-parse"
        ),
    )


livepulse_dbt_transform()