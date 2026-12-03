"""Génère le DAG Airflow d'un job Kraken à partir de son kraken.yml."""

import argparse
import re
import sys
from pathlib import Path

import yaml

from manifest import read_manifest, validate

TEMPLATE = """from datetime import datetime, timedelta

from airflow.providers.docker.operators.docker import DockerOperator
from airflow.sdk import DAG
from airflow.sdk.definitions.template import literal

with DAG(
    dag_id={dag_id},
    schedule={schedule},
    start_date=datetime(2026, 11, 1),
    catchup=False,
    default_args={{"retries": {retries}, "retry_delay": timedelta(minutes={retry_delay})}},
    tags=["kraken", {commit_tag}],
):
    DockerOperator(
        task_id="run_job",
        image={image},
        execution_timeout=timedelta(minutes={timeout}),
        mount_tmp_dir=False,
        auto_remove="success",
        environment=literal({env}),
    )
"""

DAG_ID = re.compile(r"^[A-Za-z0-9_.-]+$")
IMAGE = re.compile(
    r"^[a-z0-9.-]+(/[a-z0-9._-]+)+(?::[0-9a-f]{40})?@sha256:[0-9a-f]{64}$"
)
COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
ENVIRONMENTS = ("dev", "prod")


def render(manifest: object, dag_id: str, image: str, commit: str, env: str) -> str:
    manifest = validate(manifest)
    if not DAG_ID.fullmatch(dag_id):
        raise ValueError(f"dag_id invalide : {dag_id!r}")
    if env not in ENVIRONMENTS:
        raise ValueError(f"env invalide : {env!r} (attendu : {', '.join(ENVIRONMENTS)})")
    if not IMAGE.fullmatch(image):
        raise ValueError(f"image invalide : {image!r} (un digest SHA-256 est obligatoire)")
    if not COMMIT.fullmatch(commit):
        raise ValueError(f"commit invalide : {commit!r}")
    return TEMPLATE.format(
        dag_id=repr(f"{dag_id}-{env}"),
        schedule=repr(manifest["schedule"]),
        retries=manifest["retries"],
        retry_delay=manifest["retry_delay_minutes"],
        timeout=manifest["timeout_minutes"],
        env=repr(manifest["env"]),
        image=repr(image),
        commit_tag=repr(f"commit:{commit}"),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--dag-id", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--env", required=True, choices=ENVIRONMENTS)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    try:
        manifest = read_manifest(Path(args.manifest))
        code = render(manifest, args.dag_id, args.image, args.commit, args.env)
    except (OSError, yaml.YAMLError, ValueError) as err:
        print(f"ERREUR : {err}", file=sys.stderr)
        sys.exit(1)
    out_file = Path(args.out_dir) / args.env / f"{args.dag_id}-{args.env}.py"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(code, encoding="utf-8")
    print(f"DAG écrit : {out_file}")


if __name__ == "__main__":
    main()
