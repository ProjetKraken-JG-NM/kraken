"""Vérifie l'image de base déclarée par un Dockerfile de job."""

import argparse
import re
import sys
from pathlib import Path

FROM = re.compile(
    r"(?i:FROM)\s+(?:--platform=\S+\s+)?(?P<image>\S+)(?:\s+(?i:AS)\s+[\w.-]+)?"
)


def validate_dockerfile(path: Path, owner: str, kind: str) -> None:
    if not path.resolve().is_relative_to(path.parent.resolve()) or not path.is_file():
        raise ValueError("Dockerfile doit être un fichier situé dans le dépôt du job")
    expected = f"ghcr.io/{owner.lower()}/kraken-{kind}"
    first = ""
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith(("\\", "`")):
            first += line[:-1]
            continue
        first += line
        break
    match = FROM.fullmatch(first)
    reference = re.escape(expected) + r"(?::[\w][\w.-]{0,127})?(?:@sha256:[0-9a-f]{64})?"
    if match is None or re.fullmatch(reference, match["image"]) is None:
        raise ValueError(f"Dockerfile : la première instruction doit utiliser FROM {expected}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dockerfile", type=Path)
    parser.add_argument("owner")
    parser.add_argument("kind")
    args = parser.parse_args()
    try:
        validate_dockerfile(args.dockerfile, args.owner, args.kind)
    except (OSError, ValueError) as err:
        sys.exit(str(err))


if __name__ == "__main__":
    main()
