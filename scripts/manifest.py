"""Charge et valide un manifeste en CI et lors de la génération d'un DAG."""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml
from croniter import croniter
from jsonschema import Draft202012Validator
from yaml.constructor import ConstructorError
from yaml.nodes import MappingNode

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schema" / "kraken.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
PRESETS = {"@once", "@hourly", "@daily", "@weekly", "@monthly", "@quarterly", "@yearly"}


class ManifestLoader(yaml.SafeLoader):
    """Refuse les clés dupliquées et applique les booléens YAML 1.2."""

    def construct_mapping(self, node: MappingNode, deep: bool = False) -> dict:
        self.flatten_mapping(node)
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ConstructorError(None, None, "clés de type chaîne attendues", key_node.start_mark)
            if key in result:
                raise ConstructorError(None, None, f"clé dupliquée : {key!r}", key_node.start_mark)
            result[key] = self.construct_object(value_node, deep=deep)
        return result


ManifestLoader.yaml_implicit_resolvers = {
    first: [
        (tag, pattern) for tag, pattern in resolvers
        if tag != "tag:yaml.org,2002:bool" and tag != "tag:yaml.org,2002:timestamp"
    ]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
ManifestLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
    list("tTfF"),
)


def validate(manifest: object) -> dict:
    error = next(Draft202012Validator(SCHEMA).iter_errors(manifest), None)
    if error is not None:
        field = ".".join(map(str, error.absolute_path)) or "manifeste"
        raise ValueError(f"{field} : {error.message}")
    schedule = manifest["schedule"].strip()
    if schedule not in PRESETS and (len(schedule.split()) != 5 or not croniter.is_valid(schedule)):
        raise ValueError("schedule doit être une expression cron valide à 5 champs ou un preset Airflow")
    values = {
        name: constraints["default"]
        for name, constraints in SCHEMA["properties"].items()
        if "default" in constraints
    }
    return {**values, **manifest, "schedule": schedule}


def read_manifest(path: Path) -> object:
    if not path.resolve().is_relative_to(path.parent.resolve()) or not path.is_file():
        raise ValueError("kraken.yml doit être un fichier situé dans le dépôt du job")
    return yaml.load(path.read_text(encoding="utf-8-sig"), Loader=ManifestLoader)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        validate(read_manifest(args.manifest))
    except (OSError, ValueError, yaml.YAMLError) as err:
        sys.exit(f"Manifeste Kraken invalide : {err}")


if __name__ == "__main__":
    main()
