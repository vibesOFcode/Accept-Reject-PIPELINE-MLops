"""Créer l'archive finale d'une remise TP2 après validation du contrat."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_NAME = re.compile(r"^MLOps_TP2_[^/\\]+\.zip$")
EXCLUDED_DIRECTORIES = {
    ".dvc",
    ".git",
    ".pytest_cache",
    ".venv",
    "__pycache__",
    "artifacts",
    "build",
    "dist",
    "mlartifacts",
    "mlruns",
}
EXCLUDED_FILES = {"mlflow.db"}


def files_for_archive(output: Path):
    for directory, child_directories, filenames in os.walk(ROOT):
        child_directories[:] = sorted(
            name
            for name in child_directories
            if name not in EXCLUDED_DIRECTORIES and not name.startswith(".venv")
        )
        for filename in sorted(filenames):
            path = Path(directory) / filename
            if path.name in EXCLUDED_FILES or path.suffix.lower() == ".zip":
                continue
            if path.resolve() == output:
                continue
            yield path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="MLOps_TP2_Nom_Prenom.zip")
    args = parser.parse_args()

    output = (ROOT / args.output).resolve()
    if not ARCHIVE_NAME.fullmatch(output.name):
        parser.error("le nom doit respecter MLOps_TP2_Nom_Prenom.zip")
    if ROOT not in output.parents:
        parser.error("l'archive doit être créée dans la racine du projet")

    output.parent.mkdir(parents=True, exist_ok=True)
    entries = list(files_for_archive(output))
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in entries:
            archive.write(path, path.relative_to(ROOT).as_posix())

    print(f"Archive créée : {output}")
    print(f"Fichiers archivés : {len(entries)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
