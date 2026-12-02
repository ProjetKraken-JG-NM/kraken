"""Identifie le type d'un dépôt de job à partir de sa racine."""

import argparse
import sys
from pathlib import Path

MARKERS = {
    "dbt": ("dbt_project.yml",),
    "notebook": ("main.ipynb",),
    "python": ("requirements.txt", "app/main.py"),
}


def detect(root: Path) -> str:
    types = [
        kind for kind, markers in MARKERS.items()
        if all((root / marker).is_file() for marker in markers)
    ]
    if len(types) != 1:
        found = ", ".join(types) or "aucun"
        raise ValueError(
            f"{len(types)} type(s) détecté(s) ({found}). "
            "Un dépôt doit correspondre à exactement un type : "
            "dbt_project.yml, main.ipynb, ou requirements.txt et app/main.py."
        )
    return types[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path("."))
    args = parser.parse_args()
    try:
        print(detect(args.root))
    except ValueError as err:
        sys.exit(f"Kraken : {err}")


if __name__ == "__main__":
    main()
