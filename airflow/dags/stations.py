"""Exécute le job Kraken stations avec une image épinglée à un commit."""

import os
import re
from datetime import datetime, timedelta, timezone

from airflow.providers.docker.operators.docker import DockerOperator
from airflow.sdk import DAG, Param

image = os.environ.get(
    "KRAKEN_JOB_IMAGE",
    "ghcr.io/jgbry/kraken-bootstrap:05e1d2c3411b7c4a8f8cebc05fabe6380d3fe86b",
)
if not re.fullmatch(r"[^\s]+:[0-9a-f]{40}", image):
    raise ValueError("KRAKEN_JOB_IMAGE doit porter un tag SHA Git de 40 caractères.")

with DAG(
    dag_id="kraken_stations",
    schedule="0 6 * * *",
    start_date=datetime(2026, 12, 1, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
    tags=["kraken", "python"],
    params={
        "scenario": Param("normal", enum=["normal", "retry", "timeout"]),
    },
) as dag:
    DockerOperator(
        task_id="stations",
        image=image,
        command=[
            "python",
            "-c",
            """
import sys
import time

from app.main import main

scenario = sys.argv[1]
if scenario == "retry":
    sys.exit("Échec volontaire")
if scenario == "timeout":
    time.sleep(90)
main()
""",
            "{{ params.scenario }}",
        ],
        docker_url="unix:///var/run/docker.sock",
        mount_tmp_dir=False,
        auto_remove="force",
        retries=2,
        retry_delay=timedelta(seconds=30),
        execution_timeout=timedelta(minutes=1),
        do_xcom_push=False,
    )
